from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime, timedelta

from app.models.health import MonitoredService, HealthCheck, HealthStatus
from app.schemas.monitoring import (
    MonitoredServiceCreate, 
    MonitoredServiceUpdate, 
    HealthCheckCreate,
    HealthCheckResponse,
    HealthStatusResponse
)


def create_monitored_service(db: Session, service: MonitoredServiceCreate) -> MonitoredService:
    """Create a new monitored service"""
    db_service = MonitoredService(**service.model_dump())
    db.add(db_service)
    db.commit()
    db.refresh(db_service)
    return db_service


def get_monitored_service(db: Session, service_id: int) -> Optional[MonitoredService]:
    """Get a monitored service by ID"""
    return db.query(MonitoredService).filter(MonitoredService.id == service_id).first()


def get_monitored_service_by_name(db: Session, name: str) -> Optional[MonitoredService]:
    """Get a monitored service by name"""
    return db.query(MonitoredService).filter(MonitoredService.name == name).first()


def get_monitored_services(
    db: Session, 
    skip: int = 0, 
    limit: int = 100,
    active_only: bool = False
) -> List[MonitoredService]:
    """Get monitored services with pagination"""
    query = db.query(MonitoredService)
    if active_only:
        query = query.filter(MonitoredService.is_active == True)
    return query.offset(skip).limit(limit).all()


def update_monitored_service(
    db: Session, 
    service_id: int, 
    service_update: MonitoredServiceUpdate
) -> Optional[MonitoredService]:
    """Update a monitored service"""
    db_service = get_monitored_service(db, service_id)
    if not db_service:
        return None
    
    update_data = service_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_service, field, value)
    
    db.commit()
    db.refresh(db_service)
    return db_service


def delete_monitored_service(db: Session, service_id: int) -> bool:
    """Delete a monitored service"""
    db_service = get_monitored_service(db, service_id)
    if not db_service:
        return False
    
    db.delete(db_service)
    db.commit()
    return True


def create_health_check(db: Session, health_check: HealthCheckCreate) -> HealthCheck:
    """Create a new health check record"""
    db_health_check = HealthCheck(
        service_name=health_check.service_name,
        endpoint_url=str(health_check.endpoint_url),
        status_code=health_check.status_code,
        response_time_ms=health_check.response_time_ms,
        is_healthy=health_check.is_healthy,
        error_message=health_check.error_message,
        checked_at=health_check.checked_at or datetime.utcnow()
    )
    db.add(db_health_check)
    db.commit()
    db.refresh(db_health_check)
    return db_health_check


def get_health_checks(
    db: Session, 
    service_name: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
) -> List[HealthCheck]:
    """Get health check records with optional filtering"""
    query = db.query(HealthCheck)
    
    if service_name:
        query = query.filter(HealthCheck.service_name == service_name)
    
    return (
        query.order_by(HealthCheck.checked_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def get_latest_health_check(db: Session, service_name: str) -> Optional[HealthCheck]:
    """Get the most recent health check for a service"""
    return (
        db.query(HealthCheck)
        .filter(HealthCheck.service_name == service_name)
        .order_by(HealthCheck.checked_at.desc())
        .first()
    )


def create_or_update_health_status(
    db: Session,
    service_name: str,
    endpoint_url: str,
    is_healthy: bool,
    error_message: Optional[str] = None
) -> HealthStatus:
    """Create or update the current health status for a service"""
    db_status = (
        db.query(HealthStatus)
        .filter(HealthStatus.service_name == service_name)
        .first()
    )
    
    if db_status:
        # Update existing record
        db_status.endpoint_url = endpoint_url
        db_status.is_healthy = is_healthy
        db_status.last_check_time = datetime.utcnow()
        if error_message is not None:
            db_status.last_error = error_message
        # Reset counters based on health status
        if is_healthy:
            db_status.consecutive_successes += 1
            db_status.consecutive_failures = 0
        else:
            db_status.consecutive_failures += 1
            db_status.consecutive_successes = 0
    else:
        # Create new record
        db_status = HealthStatus(
            service_name=service_name,
            endpoint_url=endpoint_url,
            is_healthy=is_healthy,
            last_check_time=datetime.utcnow(),
            last_error=error_message,
            consecutive_failures=0 if is_healthy else 1,
            consecutive_successes=1 if is_healthy else 0
        )
        db.add(db_status)
    
    db.commit()
    db.refresh(db_status)
    return db_status


def get_health_status(db: Session, service_name: str) -> Optional[HealthStatus]:
    """Get current health status for a service"""
    return (
        db.query(HealthStatus)
        .filter(HealthStatus.service_name == service_name)
        .first()
    )


def get_all_health_status(db: Session) -> List[HealthStatus]:
    """Get current health status for all services"""
    return db.query(HealthStatus).all()


def get_health_check_history(
    db: Session,
    service_name: str,
    hours: int = 24
) -> List[HealthCheck]:
    """Get health check history for a service within the specified hours"""
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    
    return (
        db.query(HealthCheck)
        .filter(
            HealthCheck.service_name == service_name,
            HealthCheck.checked_at >= cutoff_time
        )
        .order_by(HealthCheck.checked_at.desc())
        .all()
    )


def get_health_check_stats(db: Session, hours: int = 24) -> dict:
    """Get health check statistics for the specified time period"""
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    
    total_checks = db.query(HealthCheck).filter(
        HealthCheck.checked_at >= cutoff_time
    ).count()
    
    successful_checks = db.query(HealthCheck).filter(
        HealthCheck.checked_at >= cutoff_time,
        HealthCheck.is_healthy == True
    ).count()
    
    failed_checks = total_checks - successful_checks
    
    # Calculate average response time for successful checks
    avg_response_time = db.query(
        func.avg(HealthCheck.response_time_ms)
    ).filter(
        HealthCheck.checked_at >= cutoff_time,
        HealthCheck.is_healthy == True,
        HealthCheck.response_time_ms.isnot(None)
    ).scalar()
    
    uptime_percentage = (
        (successful_checks / total_checks * 100) 
        if total_checks > 0 else 0.0
    )
    
    return {
        "total_checks": total_checks,
        "successful_checks": successful_checks,
        "failed_checks": failed_checks,
        "average_response_time_ms": float(avg_response_time) if avg_response_time else None,
        "uptime_percentage": round(uptime_percentage, 2)
    }
