import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.health import MonitoredService
from app.schemas.monitoring import MonitoredServiceCreate, MonitoredServiceUpdate
from app.services.health_checker import HealthChecker
from app.crud import monitoring
from app.db.session import SessionLocal

logger = logging.getLogger(__name__)


class MonitoringService:
    """Service for managing health monitoring of services"""
    
    def __init__(self):
        self._monitoring_tasks: Dict[str, asyncio.Task] = {}
        self._is_running = False
        self._health_checker: Optional[HealthChecker] = None
    
    async def start(self):
        """Start the monitoring service"""
        if self._is_running:
            logger.warning("Monitoring service is already running")
            return
        
        self._is_running = True
        self._health_checker = HealthChecker()
        
        # Start the background monitoring task
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        logger.info("Monitoring service started")
    
    async def stop(self):
        """Stop the monitoring service"""
        if not self._is_running:
            logger.warning("Monitoring service is not running")
            return
        
        self._is_running = False
        
        # Cancel the monitoring task
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        # Cancel all individual service monitoring tasks
        for task_name, task in self._monitoring_tasks.items():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        self._monitoring_tasks.clear()
        
        # Close health checker
        if self._health_checker:
            await self._health_checker.__aexit__(None, None, None)
            self._health_checker = None
        
        logger.info("Monitoring service stopped")

    async def _monitoring_loop(self):
        """Main monitoring loop that runs in the background"""
        logger.info("Starting monitoring loop")
        
        while self._is_running:
            try:
                # Get all active services from database
                db = SessionLocal()
                try:
                    active_services = db.query(MonitoredService).filter(
                        MonitoredService.is_active == True
                    ).all()
                    
                    # Start monitoring tasks for any new services
                    for service in active_services:
                        if service.name not in self._monitoring_tasks:
                            task = asyncio.create_task(
                                self._service_monitoring_loop(service)
                            )
                            self._monitoring_tasks[service.name] = task
                            logger.debug(f"Started monitoring task for service: {service.name}")
                    
                    # Stop monitoring tasks for services that are no longer active
                    active_service_names = {s.name for s in active_services}
                    for task_name in list(self._monitoring_tasks.keys()):
                        if task_name not in active_service_names:
                            task = self._monitoring_tasks.pop(task_name)
                            task.cancel()
                            try:
                                await task
                            except asyncio.CancelledError:
                                pass
                            logger.debug(f"Stopped monitoring task for service: {task_name}")
                            
                finally:
                    db.close()
                
                # Wait before next check cycle
                await asyncio.sleep(min(settings.HEALTH_CHECK_INTERVAL, 30))
                
            except asyncio.CancelledError:
                logger.info("Monitoring loop cancelled")
                break
            except Exception as e:
                logger.exception(f"Error in monitoring loop: {e}")
                # Wait a bit before retrying to avoid tight error loops
                await asyncio.sleep(min(5, settings.HEALTH_CHECK_INTERVAL))

    async def _service_monitoring_loop(self, service: MonitoredService):
        """Monitoring loop for a specific service"""
        logger.debug(f"Starting monitoring loop for service: {service.name}")
        
        while self._is_running and service.is_active:
            try:
                # Perform health check
                health_check_result = await HealthChecker().check_endpoint(
                    service.name,
                    str(service.url)
                )
                
                # Store the health check result
                await self._store_health_check_result(service, health_check_result)
                
                # Update the health status
                await self._update_health_status(service, health_check_result)
                
                # Wait for the next check based on service interval
                await asyncio.sleep(service.interval_seconds)
                
            except asyncio.CancelledError:
                logger.debug(f"Monitoring loop cancelled for service: {service.name}")
                break
            except Exception as e:
                logger.error(f"Error in service monitoring loop for {service.name}: {e}")
                # Wait before retrying
                await asyncio.sleep(min(service.interval_seconds, 30))
        
        logger.debug(f"Monitoring loop ended for service: {service.name}")

    async def _store_health_check_result(
        self, 
        service: MonitoredService, 
        health_check_result: dict
    ):
        """Store a health check result in the database"""
        db = SessionLocal()
        try:
            health_check_data = {
                "service_name": service.name,
                "endpoint_url": str(service.url),
                "status_code": health_check_result.get("status_code"),
                "response_time_ms": health_check_result.get("response_time_ms"),
                "is_healthy": health_check_result.get("is_healthy"),
                "error_message": health_check_result.get("error_message")
            }
            
            monitoring.create_health_check(db, health_check_data)
        finally:
            db.close()
    
    async def _update_health_status(
        self, 
        service: MonitoredService, 
        health_check_result: dict
    ):
        """Update the health status of a service in the database"""
        db = SessionLocal()
        try:
            monitoring.create_or_update_health_status(
                db,
                service.name,
                str(service.url),
                health_check_result.get("is_healthy", False),
                health_check_result.get("error_message")
            )
        finally:
            db.close()

    # Service management methods
    async def add_service(self, service_data: MonitoredServiceCreate) -> MonitoredService:
        """Add a new service to monitor"""
        db = SessionLocal()
        try:
            # Create the service in database
            db_service = MonitoredService(**service_data.model_dump())
            db.add(db_service)
            db.commit()
            db.refresh(db_service)
            
            # Start monitoring if service is active and service is running
            if service_data.is_active and self._is_running:
                task = asyncio.create_task(
                    self._service_monitoring_loop(db_service)
                )
                self._monitoring_tasks[db_service.name] = task
                logger.info(f"Added and started monitoring service: {db_service.name}")
            
            return db_service
        finally:
            db.close()
    
    async def update_service(
        self, 
        service_id: int, 
        service_data: MonitoredServiceUpdate
    ) -> Optional[MonitoredService]:
        """Update an existing service"""
        db = SessionLocal()
        try:
            db_service = (
                db.query(MonitoredService)
                .filter(MonitoredService.id == service_id)
                .first()
            )
            
            if not db_service:
                return None
            
            # Store old values for comparison
            old_name = db_service.name
            old_is_active = db_service.is_active
            
            # Update fields
            update_data = service_data.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                setattr(db_service, field, value)
            
            db.commit()
            db.refresh(db_service)
            
            # Handle monitoring state changes
            new_name = db_service.name
            new_is_active = db_service.is_active
            
            # If service name changed, we need to handle the task mapping
            if old_name != new_name:
                # Cancel old task if it exists
                if old_name in self._monitoring_tasks:
                    task = self._monitoring_tasks.pop(old_name)
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
                
                # Start new task if service is active
                if new_is_active and self._is_running:
                    task = asyncio.create_task(
                        self._service_monitoring_loop(db_service)
                    )
                    self._monitoring_tasks[new_name] = task
                    logger.info(f"Renamed and restarted monitoring service: {old_name} -> {new_name}")
            
            # If active status changed
            elif old_is_active != new_is_active:
                if new_is_active and self._is_running:
                    # Start monitoring
                    if new_name not in self._monitoring_tasks:
                        task = asyncio.create_task(
                            self._service_monitoring_loop(db_service)
                        )
                        self._monitoring_tasks[new_name] = task
                        logger.info(f"Started monitoring service: {new_name}")
                elif not new_is_active:
                    # Stop monitoring
                    if new_name in self._monitoring_tasks:
                        task = self._monitoring_tasks.pop(new_name)
                        task.cancel()
                        try:
                            await task
                        except asyncio.CancelledError:
                            pass
                        logger.info(f"Stopped monitoring service: {new_name}")
            
            # If service is active and running but we don't have a task, start one
            elif new_is_active and self._is_running and new_name not in self._monitoring_tasks:
                task = asyncio.create_task(
                    self._service_monitoring_loop(db_service)
                )
                self._monitoring_tasks[new_name] = task
                logger.info(f"Started monitoring service: {new_name}")
            
            return db_service
        finally:
            db.close()
    
    async def delete_service(self, service_id: int) -> bool:
        """Remove a service from monitoring"""
        db = SessionLocal()
        try:
            db_service = (
                db.query(MonitoredService)
                .filter(MonitoredService.id == service_id)
                .first()
            )
            
            if not db_service:
                return False
            
            service_name = db_service.name
            
            # Stop monitoring if active
            if service_name in self._monitoring_tasks:
                task = self._monitoring_tasks.pop(service_name)
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                logger.info(f"Stopped monitoring service: {service_name}")
            
            # Delete from database
            db.delete(db_service)
            db.commit()
            
            return True
        finally:
            db.close()
    
    async def get_services(self, active_only: bool = False) -> List[MonitoredService]:
        """Get all monitored services"""
        db = SessionLocal()
        try:
            query = db.query(MonitoredService)
            if active_only:
                query = query.filter(MonitoredService.is_active == True)
            return query.all()
        finally:
            db.close()
    
    async def get_service(self, service_id: int) -> Optional[MonitoredService]:
        """Get a specific service by ID"""
        db = SessionLocal()
        try:
            return db.query(MonitoredService).filter(
                MonitoredService.id == service_id
            ).first()
        finally:
            db.close()
    
    async def get_service_by_name(self, name: str) -> Optional[MonitoredService]:
        """Get a service by name"""
        db = SessionLocal()
        try:
            return db.query(MonitoredService).filter(
                MonitoredService.name == name
            ).first()
        finally:
            db.close()

    # Health status methods
    async def get_health_status(self, service_name: str) -> Optional[dict]:
        """Get current health status for a service"""
        db = SessionLocal()
        try:
            status = monitoring.get_health_status(db, service_name)
            if status:
                return {
                    "service_name": status.service_name,
                    "is_healthy": status.is_healthy,
                    "last_check_time": status.last_check_time,
                    "last_error": status.last_error,
                    "consecutive_failures": status.consecutive_failures,
                    "consecutive_successes": status.consecutive_successes
                }
            return None
        finally:
            db.close()
    
    async def get_all_health_status(self) -> List[dict]:
        """Get health status for all services"""
        db = SessionLocal()
        try:
            statuses = monitoring.get_all_health_status(db)
            return [
                {
                    "service_name": status.service_name,
                    "is_healthy": status.is_healthy,
                    "last_check_time": status.last_check_time,
                    "last_error": status.last_error,
                    "consecutive_failures": status.consecutive_failures,
                    "consecutive_successes": status.consecutive_successes
                }
                for status in statuses
            ]
        finally:
            db.close()
    
    async def get_health_history(
        self, 
        service_name: str, 
        hours: int = 24
    ) -> List[dict]:
        """Get health check history for a service"""
        db = SessionLocal()
        try:
            history = monitoring.get_health_check_history(db, service_name, hours)
            return [
                {
                    "id": h.id,
                    "service_name": h.service_name,
                    "status_code": h.status_code,
                    "response_time_ms": h.response_time_ms,
                    "is_healthy": h.is_healthy,
                    "error_message": h.error_message,
                    "checked_at": h.checked_at
                }
                for h in history
            ]
        finally:
            db.close()
    
    async def get_monitoring_stats(self) -> dict:
        """Get overall monitoring statistics"""
        db = SessionLocal()
        try:
            # Get service counts
            total_services = db.query(MonitoredService).count()
            active_services = db.query(MonitoredService).filter(
                MonitoredService.is_active == True
            ).count()
            
            # Get health status counts
            health_statuses = monitoring.get_all_health_status(db)
            healthy_services = sum(1 for s in health_statuses if s.is_healthy)
            unhealthy_services = len(health_statuses) - healthy_services
            
            # Get recent check statistics
            stats = monitoring.get_health_check_stats(db, hours=24)
            
            return {
                "total_services": total_services,
                "active_services": active_services,
                "healthy_services": healthy_services,
                "unhealthy_services": unhealthy_services,
                "unknown_services": max(0, total_services - len(health_statuses)),
                **stats
            }
        finally:
            db.close()
    
    @property
    def is_running(self) -> bool:
        """Check if the monitoring service is running"""
        return self._is_running
    
    @property
    def monitored_services_count(self) -> int:
        """Get the number of services currently being monitored"""
        return len(self._monitoring_tasks)


# Global instance
monitoring_service = MonitoringService()
