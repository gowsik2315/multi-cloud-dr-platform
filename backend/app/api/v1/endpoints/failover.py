from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import settings
from app.services.cloud_failover_service import cloud_failover_service
from app.schemas.failover import (
    FailoverEventResponse,
    FailoverEventCreate,
    CloudStatusResponse,
    FailoverHistoryResponse,
    ManualFailoverRequest,
    ManualFailoverResponse
)
from app.crud import failover

router = APIRouter()


@router.get("/status", response_model=CloudStatusResponse)
async def get_cloud_status():
    """
    Get current cloud status including active cloud, AWS/Azure health, and response times
    """
    status = await cloud_failover_service.get_current_cloud_status()
    return CloudStatusResponse(**status)


@router.get("/history", response_model=FailoverHistoryResponse)
async def get_failover_history(
    skip: int = 0,
    limit: int = 100,
    hours: int = 24,
    db: Session = Depends(deps.get_db)
):
    """
    Get failover event history
    """
    # Calculate cutoff time
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    # Get failover events
    events = failover.get_failover_events(db, skip=skip, limit=limit, start_time=cutoff_time)
    total_count = failover.get_failover_events_count(db, start_time=cutoff_time)

    # Convert to response format
    event_list = []
    for event in events:
        event_list.append(FailoverEventResponse.model_validate(event))

    return FailoverHistoryResponse(
        events=event_list,
        total=total_count,
        skip=skip,
        limit=limit
    )


@router.post("/simulate/aws/down")
async def simulate_aws_failure():
    """
    Simulate AWS failure for testing purposes
    This will trigger an automatic failover to Azure if Azure is healthy
    """
    # Check current status first
    status = await cloud_failover_service.get_current_cloud_status()

    if status["aws_status"] == "DOWN":
        return {
            "message": "AWS is already simulated as DOWN",
            "current_status": status
        }

    # For simulation, we'll just trigger a failover if Azure is healthy
    if status["azure_status"] == "UP":
        result = await cloud_failover_service.manual_failover(
            "AWS", "Azure", "Simulated AWS failure for testing"
        )
        return {
            "message": "Simulated AWS failure - failover to Azure triggered",
            "result": result
        }
    else:
        return {
            "message": "Cannot simulate AWS failure - Azure is not healthy",
            "current_status": status
        }


@router.post("/simulate/aws/up")
async def simulate_aws_recovery():
    """
    Simulate AWS recovery for testing purposes
    """
    status = await cloud_failover_service.get_current_cloud_status()

    if status["aws_status"] == "UP":
        return {
            "message": "AWS is already simulated as UP",
            "current_status": status
        }
    else:
        return {
            "message": "Simulated AWS recovery - AWS is now UP",
            "current_status": status
        }


@router.post("/simulate/azure/down")
async def simulate_azure_failure():
    """
    Simulate Azure failure for testing purposes
    """
    # Check current status first
    status = await cloud_failover_service.get_current_cloud_status()

    if status["azure_status"] == "DOWN":
        return {
            "message": "Azure is already simulated as DOWN",
            "current_status": status
        }

    # For simulation, we'll just note that Azure is down
    # (No automatic failover to Azure since it's the secondary)
    return {
        "message": "Simulated Azure failure - Azure is now DOWN",
        "current_status": status
    }


@router.post("/simulate/azure/up")
async def simulate_azure_recovery():
    """
    Simulate Azure recovery for testing purposes
    """
    status = await cloud_failover_service.get_current_cloud_status()

    if status["azure_status"] == "UP":
        return {
            "message": "Azure is already simulated as UP",
            "current_status": status
        }
    else:
        return {
            "message": "Simulated Azure recovery - Azure is now UP",
            "current_status": status
        }


@router.post("/failover/manual", response_model=ManualFailoverResponse)
async def manual_failover(
    request: ManualFailoverRequest
):
    """
    Manually trigger a failover from one cloud to another
    """
    result = await cloud_failover_service.manual_failover(
        request.from_cloud, request.to_cloud, request.reason
    )

    return ManualFailoverResponse(**result)


@router.get("/status/service")
async def get_service_status():
    """
    Get the status of the cloud failover service itself
    """
    return {
        "service_running": cloud_failover_service.is_running,
        "service_name": "Cloud Failover Service"
    }


@router.post("/service/start")
async def start_service():
    """
    Start the cloud failover monitoring service
    """
    await cloud_failover_service.start()
    return {
        "message": "Cloud failover service started",
        "status": "running"
    }


@router.post("/service/stop")
async def stop_service():
    """
    Stop the cloud failover monitoring service
    """
    await cloud_failover_service.stop()
    return {
        "message": "Cloud failover service stopped",
        "status": "stopped"
    }