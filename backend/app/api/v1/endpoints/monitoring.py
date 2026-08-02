from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import settings
from app.crud import monitoring
from app.models.health import MonitoredService, HealthCheck, HealthStatus
from app.schemas.monitoring import (
    MonitoredServiceCreate,
    MonitoredServiceUpdate,
    MonitoredServiceResponse,
    HealthCheckResponse,
    HealthStatusResponse,
    MonitoringStats
)
from app.services.monitoring_service import monitoring_service

router = APIRouter()


# Monitored Service Endpoints
@router.post("/services", response_model=MonitoredServiceResponse, status_code=status.HTTP_201_CREATED)
async def create_monitored_service(
    service_in: MonitoredServiceCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(deps.get_db)
):
    """
    Create a new service to monitor.
    """
    service = await monitoring_service.add_service(service_in)
    return service


@router.get("/services", response_model=List[MonitoredServiceResponse])
async def get_monitored_services(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    db: Session = Depends(deps.get_db)
):
    """
    Retrieve monitored services.
    """
    services = await monitoring_service.get_services(active_only=active_only)
    return services[skip:skip+limit]


@router.get("/services/{service_id}", response_model=MonitoredServiceResponse)
async def get_monitored_service(
    service_id: int,
    db: Session = Depends(deps.get_db)
):
    """
    Get a specific monitored service by ID.
    """
    service = await monitoring_service.get_service(service_id)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )
    return service


@router.put("/services/{service_id}", response_model=MonitoredServiceResponse)
async def update_monitored_service(
    service_id: int,
    service_in: MonitoredServiceUpdate,
    db: Session = Depends(deps.get_db)
):
    """
    Update a monitored service.
    """
    service = await monitoring_service.update_service(service_id, service_in)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )
    return service


@router.delete("/services/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_monitored_service(
    service_id: int,
    db: Session = Depends(deps.get_db)
):
    """
    Delete a monitored service.
    """
    success = await monitoring_service.delete_service(service_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )
    return None


# Health Check Endpoints
@router.get("/status", response_model=List[HealthStatusResponse])
async def get_health_status(
    db: Session = Depends(deps.get_db)
):
    """
    Get current health status for all monitored services.
    """
    statuses = await monitoring_service.get_all_health_status()
    return statuses


@router.get("/status/{service_name}", response_model=HealthStatusResponse)
async def get_service_health_status(
    service_name: str,
    db: Session = Depends(deps.get_db)
):
    """
    Get current health status for a specific service.
    """
    status = await monitoring_service.get_health_status(service_name)
    if not status:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )
    return status


@router.get("/history/{service_name}", response_model=List[HealthCheckResponse])
async def get_health_history(
    service_name: str,
    hours: int = 24,
    db: Session = Depends(deps.get_db)
):
    """
    Get health check history for a specific service.
    """
    history = await monitoring_service.get_health_history(service_name, hours)
    return history


@router.get("/metrics")
async def get_metrics():
    """
    Get Prometheus metrics for monitoring.
    """
    stats = await monitoring_service.get_monitoring_stats()
    
    # Format as Prometheus metrics
    lines = []
    lines.append(f"# HELP monitor_services_total Total number of monitored services")
    lines.append(f"# TYPE monitor_services_total gauge")
    lines.append(f"monitor_services_total {stats['total_services']}")
    
    lines.append(f"# HELP monitor_services_active Number of active monitored services")
    lines.append(f"# TYPE monitor_services_active gauge")
    lines.append(f"monitor_services_active {stats['active_services']}")
    
    lines.append(f"# HELP monitor_services_healthy Number of healthy services")
    lines.append(f"# TYPE monitor_services_healthy gauge")
    lines.append(f"monitor_services_healthy {stats['healthy_services']}")
    
    lines.append(f"# HELP monitor_services_unhealthy Number of unhealthy services")
    lines.append(f"# TYPE monitor_services_unhealthy gauge")
    lines.append(f"monitor_services_unhealthy {stats['unhealthy_services']}")
    
    lines.append(f"# HELP monitor_checks_total Total number of health checks performed")
    lines.append(f"# TYPE monitor_checks_total counter")
    lines.append(f"monitor_checks_total {stats.get('total_checks', 0)}")
    
    lines.append(f"# HELP monitor_checks_successful Number of successful health checks")
    lines.append(f"# TYPE monitor_checks_successful counter")
    lines.append(f"monitor_checks_successful {stats.get('successful_checks', 0)}")
    
    lines.append(f"# HELP monitor_checks_failed Number of failed health checks")
    lines.append(f"# TYPE monitor_checks_failed counter")
    lines.append(f"monitor_checks_failed {stats.get('failed_checks', 0)}")
    
    avg_response_time = stats.get('average_response_time_ms')
    if avg_response_time is not None:
        lines.append(f"# HELP monitor_response_time_ms Average response time in milliseconds")
        lines.append(f"# TYPE monitor_response_time_ms gauge")
        lines.append(f"monitor_response_time_ms {avg_response_time}")
    
    uptime_percentage = stats.get('uptime_percentage', 0)
    lines.append(f"# HELP monitor_uptime_percentage Uptime percentage")
    lines.append(f"# TYPE monitor_uptime_percentage gauge")
    lines.append(f"monitor_uptime_percentage {uptime_percentage}")
    
    return "\n".join(lines)


@router.get("/stats", response_model=MonitoringStats)
async def get_monitoring_stats(
    db: Session = Depends(deps.get_db)
):
    """
    Get monitoring statistics.
    """
    stats = await monitoring_service.get_monitoring_stats()
    return stats


# Simulation Endpoints (only enabled in development)
@router.get("/simulation/health")
async def simulation_health(
    service: str,
    db: Session = Depends(deps.get_db)
):
    """
    Simulate health check for a service. Only available when ENABLE_SIMULATION_ENDPOINTS is True.
    Returns a mock health check response based on simulation flags.
    """
    if not settings.ENABLE_SIMULATION_ENDPOINTS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation endpoints are not enabled"
        )

    # Only allow simulating our cloud services
    if service not in ["aws-primary", "azure-secondary"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only 'aws-primary' and 'azure-secondary' services can be simulated"
        )

    # Determine health status based on simulation flags
    if service == "aws-primary":
        is_healthy = settings.SIMULATE_AWS_HEALTH
    else:  # azure-secondary
        is_healthy = settings.SIMULATE_AZURE_HEALTH

    # Simulate a response time
    import random
    response_time_ms = random.uniform(50.0, 200.0) if is_healthy else random.uniform(500.0, 2000.0)

    # Simulate status code
    status_code = 200 if is_healthy else 503

    # Simulate error message if not healthy
    error_message = None if is_healthy else "Simulated failure"

    # Return a health check response
    return {
        "service_name": service,
        "endpoint_url": "",  # We don't have the actual URL here, but the health checker doesn't use this field in the response for storage?
        "status_code": status_code,
        "response_time_ms": round(response_time_ms, 2),
        "is_healthy": is_healthy,
        "error_message": error_message,
        "checked_at": datetime.utcnow()
    }
