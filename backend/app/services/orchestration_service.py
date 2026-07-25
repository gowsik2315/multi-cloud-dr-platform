import asyncio
import logging
from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from app.core.config import settings
from app.db.session import SessionLocal
from app import crud, models, schemas
from app.services.monitoring_service import monitoring_service
from app.services.health_checker import HealthChecker

logger = logging.getLogger(__name__)


class OrchestrationService:
    """Service for orchestrating automated disaster recovery failover/failback"""

    def __init__(self):
        self._orchestration_tasks: Dict[str, asyncio.Task] = {}
        self._is_running = False
        self._health_checker: Optional[HealthChecker] = None
        self._evaluated_policies: Set[int] = set()  # Track policies evaluated in current cycle

    async def start(self):
        """Start the orchestration service"""
        if self._is_running:
            logger.warning("Orchestration service is already running")
            return

        self._is_running = True
        self._health_checker = HealthChecker()

        # Start the main orchestration loop
        self._orchestration_task = asyncio.create_task(self._orchestration_loop())

        logger.info("Orchestration service started")

    async def stop(self):
        """Stop the orchestration service"""
        if not self._is_running:
            logger.warning("Orchestration service is not running")
            return

        self._is_running = False

        # Cancel the orchestration task
        if self._orchestration_task:
            self._orchestration_task.cancel()
            try:
                await self._orchestration_task
            except asyncio.CancelledError:
                pass

        # Cancel any policy evaluation tasks
        for task_name, task in self._orchestration_tasks.items():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        self._orchestration_tasks.clear()

        # Close health checker
        if self._health_checker:
            await self._health_checker.__aexit__(None, None, None)
            self._health_checker = None

        logger.info("Orchestration service stopped")

    async def _orchestration_loop(self):
        """Main orchestration loop that runs in the background"""
        logger.info("Starting orchestration loop")

        while self._is_running:
            try:
                # Evaluate all active DR policies for failover/failback conditions
                await self._evaluate_dr_policies()

                # Wait before next evaluation cycle
                await asyncio.sleep(settings.EVALUATION_INTERVAL or 30)

            except asyncio.CancelledError:
                logger.info("Orchestration loop cancelled")
                break
            except Exception as e:
                logger.exception(f"Error in orchestration loop: {e}")
                # Wait a bit before retrying to avoid tight error loops
                await asyncio.sleep(min(5, settings.EVALUATION_INTERVAL or 30))

    async def _evaluate_dr_policies(self):
        """Evaluate all active DR policies to determine if failover/failback is needed"""
        db = SessionLocal()
        try:
            # Get all active policies
            policies = crud.policy.get_policies(db, active_only=True)

            for policy in policies:
                # Skip if we already evaluated this policy in the current cycle
                # (though we clear this each cycle, this is a safety check)
                if policy.id in self._evaluated_policies:
                    continue

                self._evaluated_policies.add(policy.id)

                # Evaluate this policy for failover/failback conditions
                await self._evaluate_policy_for_dr(policy, db)

        except Exception as e:
            logger.exception(f"Error evaluating DR policies: {e}")
        finally:
            db.close()
            # Clear evaluated policies for next cycle
            self._evaluated_policies.clear()

    async def _evaluate_policy_for_dr(self, policy: models.Policy, db: Session):
        """
        Evaluate a single DR policy to determine if failover or failback is needed

        Logic:
        1. Check if we should failover to secondary:
           - Primary services are unhealthy (based on policy.failure_threshold and policy.evaluation_window_minutes)
           - Secondary services are healthy
           - No active failover/failback in progress

        2. Check if we should failback to primary:
           - Previously failed over to secondary
           - Primary services are now healthy (sustained for recovery period)
           - Secondary services are still healthy
           - Data synchronization is complete (if applicable)
        """
        try:
            # Get current health status for services associated with this policy
            # For now, we'll check if there are any monitored services that match
            # the pattern of being related to this policy
            # In a real implementation, there would be explicit service-policy mappings

            # Get the latest failover/failback status for this policy
            latest_dr_event = crud.dr.get_latest_dr_failover_record(db, policy.id)

            # Check if there's an ongoing DR operation
            has_ongoing_operation = (
                latest_dr_event and
                latest_dr_event.status == "IN_PROGRESS"
            )

            if has_ongoing_operation:
                # Don't initiate new DR operation while one is in progress
                return

            # Evaluate failover conditions (primary -> secondary)
            should_failover = await self._should_failover(policy, db, latest_dr_event)

            if should_failover:
                await self._execute_failover(policy, db)
                return  # Don't check failback if we just failed over

            # Evaluate failback conditions (secondary -> primary)
            should_failback = await self._should_failback(policy, db, latest_dr_event)

            if should_failback:
                await self._execute_failback(policy, db)

        except Exception as e:
            logger.exception(f"Error evaluating policy {policy.id} for DR: {e}")

    async def _should_failover(
        self, policy: models.Policy, db: Session,
        last_dr_event: Optional[models.DRFailoverHistory]
    ) -> bool:
        """
        Determine if we should failover from primary to secondary

        Conditions:
        1. Currently running on primary (policy.active == True means primary active)
        2. Primary services are unhealthy (consecutive failures >= failure_threshold
           within evaluation_window_minutes)
        3. Secondary services are healthy
        4. Not currently failed over (last DR event was not a failed-over state)
        """
        try:
            # If policy.active is False, it means we're already in secondary mode
            # (This is a simplification - in reality we'd have a more explicit state)
            if not policy.active:
                return False  # Already failed over

            # Check if we recently failed over and haven't waited long enough
            if last_dr_event and last_dr_event.failed_over_to_secondary:
                # If we failed over recently, don't failover again immediately
                time_since_failover = datetime.utcnow() - last_dr_event.start_time
                if time_since_failover < timedelta(minutes=10):  # Cool-down period
                    return False

            # TODO: Implement actual health check evaluation
            # For now, we'll simulate by checking if there are any unhealthy services
            # In a real implementation, we would:
            # 1. Identify services associated with this policy
            # 2. Check their health status over the evaluation window
            # 3. Determine if failure threshold is met

            # Placeholder logic - in reality this would check actual service health
            # For demonstration, we'll check if any monitored service is unhealthy
            unhealthy_services = await self._get_unhealthy_services_for_policy(policy, db)
            healthy_services = await self._get_healthy_services_for_policy(policy, db)

            # Failover if:
            # - We have unhealthy services exceeding threshold
            # - We have healthy secondary services available
            # - Evaluation window conditions are met

            # This is simplified - real implementation would check timing windows
            if len(unhealthy_services) >= policy.failure_threshold and len(healthy_services) > 0:
                logger.info(
                    f"Failover conditions met for policy {policy.id}: "
                    f"{len(unhealthy_services)} unhealthy services (threshold: {policy.failure_threshold}), "
                    f"{len(healthy_services)} healthy secondary services available"
                )
                return True

            return False

        except Exception as e:
            logger.exception(f"Error checking failover conditions for policy {policy.id}: {e}")
            return False

    async def _should_failback(
        self, policy: models.Policy, db: Session,
        last_dr_event: Optional[models.DRFailoverHistory]
    ) -> bool:
        """
        Determine if we should failback from secondary to primary

        Conditions:
        1. Currently running on secondary (policy.active == False means secondary active)
        2. Previously failed over to secondary
        3. Primary services have been healthy for recovery period
        4. Secondary services are still healthy
        5. Data is synchronized (if applicable)
        """
        try:
            # If policy.active is True, we're already on primary
            if policy.active:
                return False  # Already on primary

            # Must have previously failed over to secondary
            if not last_dr_event or not last_dr_event.failed_over_to_secondary:
                return False  # Never failed over, or failed back already

            # Check if enough time has passed since failover to allow for recovery
            time_since_failover = datetime.utcnow() - last_dr_event.start_time
            min_recovery_time = timedelta(minutes=10)  # Configurable
            if time_since_failover < min_recovery_time:
                return False  # Not enough time for recovery

            # TODO: Implement actual health check evaluation for failback
            # For now, simplified check
            unhealthy_services = await self._get_unhealthy_services_for_policy(policy, db)
            healthy_services = await self._get_healthy_services_for_policy(policy, db)

            # Failback if:
            # - Primary services are healthy (no unhealthy services)
            # - Secondary services are still healthy
            if len(unhealthy_services) == 0 and len(healthy_services) > 0:
                logger.info(
                    f"Failback conditions met for policy {policy.id}: "
                    f"Primary services healthy, {len(healthy_suggestions)} secondary services healthy"
                )
                return True

            return False

        except Exception as e:
            logger.exception(f"Error checking failback conditions for policy {policy.id}: {e}")
            return False

    async def _get_unhealthy_services_for_policy(
        self, policy: models.Policy, db: Session
    ) -> List[str]:
        """
        Get list of unhealthy services associated with a policy
        In a full implementation, this would query based on service-policy mappings
        For now, we'll return a placeholder implementation
        """
        # Placeholder implementation - in reality this would:
        # 1. Look up services associated with this policy via service-policy mappings
        # 2. Check their current health status
        # 3. Return those that are unhealthy

        # For now, we'll check all monitored services and return any that are unhealthy
        # This is inefficient but works for demonstration
        try:
            health_statuses = crud.monitoring.get_all_health_status(db)
            unhealthy = [
                status.service_name for status in health_statuses
                if not status.is_healthy and status.consecutive_failures >= 1
            ]
            return unhealthy
        except Exception as e:
            logger.exception(f"Error getting unhealthy services for policy {policy.id}: {e}")
            return []

    async def _get_healthy_services_for_policy(
        self, policy: models.Policy, db: Session
    ) -> List[str]:
        """
        Get list of healthy services associated with a policy
        """
        try:
            health_statuses = crud.monitoring.get_all_health_status(db)
            healthy = [
                status.service_name for status in health_statuses
                if status.is_healthy
            ]
            return healthy
        except Exception as e:
            logger.exception(f"Error getting healthy services for policy {policy.id}: {e}")
            return []

    async def _execute_failover(self, policy: models.Policy, db: Session):
        """Execute failover from primary to secondary"""
        try:
            logger.info(f"Executing failover for policy {policy.id} ({policy.application_name})")

            # Create DR failover record
            dr_record = crud.dr.create_dr_failover_record(
                db=db,
                policy_id=policy.id,
                trigger_reason="Automatic failover due to primary health check failures",
                triggered_by="AUTOMATED",
                failed_over_to_secondary=True
            )

            # Update policy to indicate secondary is now active
            # In a real implementation, this would involve:
            # 1. Updating DNS/traffic routing to point to secondary
            # 2. Potentially updating application configuration
            # 3. Starting any necessary secondary services

            # For now, we'll toggle the policy.active flag to indicate secondary is active
            # NOTE: This is a simplification. In reality, we'd have a more explicit state
            policy_update = schemas.PolicyUpdate(active=False)  # False = secondary active
            updated_policy = crud.policy.update_policy(
                db=db, db_obj=policy, obj_in=policy_update
            )

            # Update DR record as completed
            crud.dr.update_dr_failover_record(
                db=db,
                history_id=dr_record.id,
                status="COMPLETED",
                end_time=datetime.utcnow()
            )

            logger.info(f"Failover completed for policy {policy.id}")

            # TODO: Send notifications/alerts about the failover

        except Exception as e:
            logger.exception(f"Error executing failover for policy {policy.id}: {e}")
            # Mark the DR record as failed if we created one
            if 'dr_record' in locals():
                try:
                    crud.dr.update_dr_failover_record(
                        db=db,
                        history_id=dr_record.id,
                        status="FAILED",
                        end_time=datetime.utcnow()
                    )
                except Exception:
                    pass  # Avoid cascading errors

    async def _execute_failback(self, policy: models.Policy, db: Session):
        """Execute failback from secondary to primary"""
        try:
            logger.info(f"Executing failback for policy {policy.id} ({policy.application_name})")

            # Create DR failback record
            dr_record = crud.dr.create_dr_failover_record(
                db=db,
                policy_id=policy.id,
                trigger_reason="Automatic failback due to primary health restoration",
                triggered_by="AUTOMATED",
                failed_over_to_secondary=False  # This is a failback
            )

            # Update policy to indicate primary is now active again
            # In a real implementation, this would involve:
            # 1. Ensuring data synchronization is complete
            # 2. Updating DNS/traffic routing to point back to primary
            # 3. Verifying primary services are stable
            # 4. Potentially stopping excess secondary capacity

            # For now, we'll toggle the policy.active flag back to indicate primary is active
            policy_update = schemas.PolicyUpdate(active=True)  # True = primary active
            updated_policy = crud.policy.update_policy(
                db=db, db_obj=policy, obj_in=policy_update
            )

            # Update DR record as completed
            crud.dr.update_dr_failover_record(
                db=db,
                history_id=dr_record.id,
                status="COMPLETED",
                end_time=datetime.utcnow()
            )

            logger.info(f"Failback completed for policy {policy.id}")

            # TODO: Send notifications/alerts about the failback

        except Exception as e:
            logger.exception(f"Error executing failback for policy {policy.id}: {e}")
            # Mark the DR record as failed if we created one
            if 'dr_record' in locals():
                try:
                    crud.dr.update_dr_failover_record(
                        db=db,
                        history_id=dr_record.id,
                        status="FAILED",
                        end_time=datetime.utcnow()
                    )
                except Exception:
                    pass  # Avoid cascading errors

    # Utility methods for integration with external systems (DNS, traffic mgmt, etc.)
    async def _update_dns_routing(self, policy: models.Policy, target_region: str):
        """
        Update DNS/traffic routing to point to the specified region
        This would integrate with AWS Route53, Azure Traffic Manager, etc.
        """
        # Placeholder for actual DNS implementation
        logger.info(
            f"Would update DNS routing for policy {policy.id} "
            f"to route to {target_region} region"
        )
        # Actual implementation would call cloud provider APIs

    async def _scale_secondary_environment(self, policy: models.Policy, scale_to: int):
        """
        Scale the secondary environment up or down as needed
        """
        # Placeholder for actual auto-scaling implementation
        logger.info(
            f"Would scale secondary environment for policy {policy.id} "
            f"to {scale_to} instances"
        )
        # Actual implementation would call autoscaling APIs

    @property
    def is_running(self) -> bool:
        """Check if the orchestration service is running"""
        return self._is_running

    @property
    def evaluated_policies_count(self) -> int:
        """Get the number of policies evaluated in the current cycle"""
        return len(self._evaluated_policies)


# Global instance
orchestration_service = OrchestrationService()