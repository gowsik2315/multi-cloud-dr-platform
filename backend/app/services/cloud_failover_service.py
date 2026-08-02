import asyncio
import logging
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.monitoring_service import monitoring_service
from app.crud import failover, monitoring
from app.models.health import HealthStatus
from app.schemas.failover import FailoverEventCreate

logger = logging.getLogger(__name__)


class CloudFailoverService:
    """
    Service for monitoring cloud health and managing automatic failover/failback
    between AWS (primary) and Azure (secondary)
    """

    def __init__(self):
        self._is_running = False
        self._monitor_task: Optional[asyncio.Task] = None
        self._aws_service_name = "aws-primary"
        self._azure_service_name = "azure-secondary"
        self._last_failover_time: Optional[datetime] = None
        self._failover_cooldown = timedelta(minutes=5)  # Prevent rapid failover/failback

    async def start(self):
        """Start the cloud failover monitoring service"""
        if self._is_running:
            logger.warning("Cloud failover service is already running")
            return

        self._is_running = True
        self._monitor_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Cloud failover service started")

    async def stop(self):
        """Stop the cloud failover monitoring service"""
        if not self._is_running:
            logger.warning("Cloud failover service is not running")
            return

        self._is_running = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            self._monitor_task = None

        logger.info("Cloud failover service stopped")

    async def _monitoring_loop(self):
        """Main monitoring loop that checks cloud health and handles failover/failback"""
        logger.info("Starting cloud failover monitoring loop")

        while self._is_running:
            try:
                # Check health of both clouds
                aws_healthy, azure_healthy = await self._check_cloud_health()

                # Evaluate failover/failback conditions
                await self._evaluate_failover_conditions(aws_healthy, azure_healthy)

                # Wait before next check
                await asyncio.sleep(settings.HEALTH_CHECK_INTERVAL or 5)

            except asyncio.CancelledError:
                logger.info("Cloud failover monitoring loop cancelled")
                break
            except Exception as e:
                logger.exception(f"Error in cloud failover monitoring loop: {e}")
                await asyncio.sleep(min(5, settings.HEALTH_CHECK_INTERVAL or 5))

    async def _check_cloud_health(self) -> Tuple[bool, bool]:
        """
        Check the health status of AWS and Azure
        Returns: (aws_healthy, azure_healthy)
        """
        db = SessionLocal()
        try:
            # Get health status for AWS and Azure services
            aws_status = monitoring.get_health_status(db, self._aws_service_name)
            azure_status = monitoring.get_health_status(db, self._azure_service_name)

            aws_healthy = aws_status.is_healthy if aws_status else False
            azure_healthy = azure_status.is_healthy if azure_status else False

            return aws_healthy, azure_healthy
        finally:
            db.close()

    async def _evaluate_failover_conditions(self, aws_healthy: bool, azure_healthy: bool):
        """
        Evaluate whether to trigger failover or failback based on cloud health
        """
        # Get current active cloud from the most recent failover event
        db = SessionLocal()
        try:
            latest_event = failover.get_latest_failover_event(db)
            current_active_cloud = "AWS"  # Default to AWS as primary

            if latest_event:
                # The current active cloud is the 'new_cloud' from the latest event
                current_active_cloud = latest_event.new_cloud

            # Check if we're in a cooldown period after a recent failover
            if self._last_failover_time:
                time_since_last_failover = datetime.utcnow() - self._last_failover_time
                if time_since_last_failover < self._failover_cooldown:
                    logger.debug(
                        f"In failover cooldown period. "
                        f"Time since last failover: {time_since_last_failover}"
                    )
                    return

            # Evaluate failover conditions (AWS -> Azure)
            # Only failover if:
            # 1. Currently active on AWS (primary)
            # 2. AWS is unhealthy
            # 3. Azure is healthy (ready to take over)
            if (current_active_cloud == "AWS" and
                not aws_healthy and
                azure_healthy):

                logger.warning(
                    f"Failover conditions met: AWS unhealthy ({aws_healthy}), "
                    f"Azure healthy ({azure_healthy}). Initiating failover to Azure."
                )
                await self._execute_failover("AWS", "Azure", "Automatic failover due to AWS health check failures")
                return

            # Evaluate failback conditions (Azure -> AWS)
            # Only failback if:
            # 1. Currently active on Azure (secondary)
            # 2. AWS is healthy again (recovered)
            # 3. Azure is still healthy (to ensure we have a healthy fallback if needed)
            # Note: Per requirements, failback is NOT automatic - requires manual trigger
            # So we only log this condition but don't automatically failback

            if (current_active_cloud == "Azure" and
                aws_healthy and
                azure_healthy):

                logger.info(
                    f"Failback conditions met: AWS healthy ({aws_healthy}), "
                    f"Azure healthy ({azure_healthy}). Ready for manual failback to AWS."
                )
                # We don't automatically failback per requirements, but we could
                # send a notification or alert that failback is possible

        except Exception as e:
            logger.exception(f"Error evaluating failover conditions: {e}")
        finally:
            db.close()

    async def _execute_failover(
        self,
        from_cloud: str,
        to_cloud: str,
        trigger_reason: str,
        triggered_by: str = "AUTOMATED"
    ):
        """
        Execute a failover from one cloud to another
        """
        db = SessionLocal()
        try:
            # Get current health status before failover
            aws_status_before = monitoring.get_health_status(db, self._aws_service_name)
            azure_status_before = monitoring.get_health_status(db, self._azure_service_name)

            # Record the failover event
            failover_event = FailoverEventCreate(
                previous_cloud=from_cloud,
                new_cloud=to_cloud,
                trigger_reason=trigger_reason,
                triggered_by=triggered_by,
                is_automatic=(triggered_by == "AUTOMATED"),
                aws_healthy_before=aws_status_before.is_healthy if aws_status_before else None,
                azure_healthy_before=azure_status_before.is_healthy if azure_status_before else None,
                aws_healthy_after=None,  # Will update after failover
                azure_healthy_after=None  # Will update after failover
            )

            db_event = failover.create_failover_event(db, failover_event)

            # Update health status after failover (simulate the change)
            # In a real implementation, this would involve actually switching traffic
            # For now, we'll just update the recorded health status to reflect the change

            # Simulate that after failover, the target cloud becomes healthy
            # and the source cloud remains unhealthy (until it recovers)
            aws_healthy_after = aws_status_before.is_healthy if aws_status_before else None
            azure_healthy_after = azure_status_before.is_healthy if azure_status_before else None

            if to_cloud == "AWS":
                aws_healthy_after = True  # AWS becomes healthy after failover to it
            elif to_cloud == "Azure":
                azure_healthy_after = True  # Azure becomes healthy after failover to it

            # Update the failover event with post-failover health status
            db_event.aws_healthy_after = aws_healthy_after
            db_event.azure_healthy_after = azure_healthy_after
            db_event.duration_seconds = 0  # Instantaneous for now
            db.commit()
            db.refresh(db_event)

            # Update last failover time for cooldown
            self._last_failover_time = datetime.utcnow()

            logger.info(
                f"Failover executed: {from_cloud} -> {to_cloud}. "
                f"Reason: {trigger_reason}. Event ID: {db_event.id}"
            )

            # TODO: In a real implementation, this would trigger actual traffic switching
            # e.g., update DNS, load balancer configurations, etc.

        except Exception as e:
            logger.exception(f"Error executing failover: {e}")
            db.rollback()
        finally:
            db.close()

    async def manual_failover(self, from_cloud: str, to_cloud: str, reason: str) -> dict:
        """
        Manually trigger a failover from one cloud to another
        """
        if from_cloud not in ["AWS", "Azure"] or to_cloud not in ["AWS", "Azure"]:
            raise ValueError("Invalid cloud provider. Must be 'AWS' or 'Azure'")

        if from_cloud == to_cloud:
            raise ValueError("Cannot failover to the same cloud")

        await self._execute_failover(from_cloud, to_cloud, reason, "MANUAL")

        return {
            "message": f"Manual failover initiated from {from_cloud} to {to_cloud}",
            "triggered_by": "MANUAL",
            "timestamp": datetime.utcnow().isoformat()
        }

    async def get_current_cloud_status(self) -> dict:
        """
        Get the current status of both clouds and which one is active
        """
        db = SessionLocal()
        try:
            aws_status = monitoring.get_health_status(db, self._aws_service_name)
            azure_status = monitoring.get_health_status(db, self._azure_service_name)
            latest_event = failover.get_latest_failover_event(db)

            # Determine current active cloud
            active_cloud = "AWS"  # Default
            if latest_event:
                active_cloud = latest_event.new_cloud

            return {
                "active_cloud": active_cloud,
                "aws_status": "UP" if (aws_status and aws_status.is_healthy) else "DOWN",
                "azure_status": "UP" if (azure_status and azure_status.is_healthy) else "DOWN",
                "last_check": max(
                    aws_status.checked_at if aws_status else datetime.min,
                    azure_status.checked_at if azure_status else datetime.min
                ).isoformat() if (aws_status or azure_status) else None,
                "response_times": {
                    "aws": aws_status.response_time_ms if aws_status else None,
                    "azure": azure_status.response_time_ms if azure_status else None
                },
                "aws_healthy": aws_status.is_healthy if aws_status else False,
                "azure_healthy": azure_status.is_healthy if azure_status else False
            }
        finally:
            db.close()

    async def get_failover_history(
        self,
        skip: int = 0,
        limit: int = 100,
        hours: int = 24
    ) -> dict:
        """
        Get failover event history
        """
        db = SessionLocal()
        try:
            # Calculate cutoff time
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)

            # Get failover events
            events = failover.get_failover_events(db, skip=skip, limit=limit, start_time=cutoff_time)
            total_count = failover.get_failover_events_count(db, start_time=cutoff_time)

            # Convert to response format
            event_list = []
            for event in events:
                event_list.append({
                    "id": event.id,
                    "previous_cloud": event.previous_cloud,
                    "new_cloud": event.new_cloud,
                    "trigger_reason": event.trigger_reason,
                    "triggered_by": event.triggered_by,
                    "timestamp": event.timestamp.isoformat(),
                    "duration_seconds": event.duration_seconds,
                    "is_automatic": event.is_automatic,
                    "aws_healthy_before": event.aws_healthy_before,
                    "azure_healthy_before": event.azure_healthy_before,
                    "aws_healthy_after": event.aws_healthy_after,
                    "azure_healthy_after": event.azure_healthy_after
                })

            return {
                "events": event_list,
                "total": total_count,
                "skip": skip,
                "limit": limit
            }
        finally:
            db.close()


    @property
    def is_running(self) -> bool:
        """Check if the cloud failover service is running"""
        return self._is_running


# Global instance
cloud_failover_service = CloudFailoverService()