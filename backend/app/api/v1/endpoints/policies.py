from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app import crud, schemas
from app.db.session import get_db

router = APIRouter()


@router.get("/", response_model=List[schemas.Policy])
def read_policies(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Retrieve policies.
    """
    policies = crud.policy.get_multi(db, skip=skip, limit=limit)
    return policies


@router.post("/", response_model=schemas.Policy, status_code=status.HTTP_201_CREATED)
def create_policy(
    *,
    db: Session = Depends(get_db),
    policy_in: schemas.PolicyCreate
):
    """
    Create new policy.
    """
    policy = crud.policy.create(db=db, obj_in=policy_in)
    return policy


@router.get("/{policy_id}", response_model=schemas.Policy)
def read_policy(
    *,
    db: Session = Depends(get_db),
    policy_id: int
):
    """
    Get policy by ID.
    """
    policy = crud.policy.get(db=db, id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    return policy


@router.put("/{policy_id}", response_model=schemas.Policy)
def update_policy(
    *,
    db: Session = Depends(get_db),
    policy_id: int,
    policy_in: schemas.PolicyUpdate
):
    """
    Update a policy.
    """
    policy = crud.policy.get(db=db, id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    policy = crud.policy.update(db=db, db_obj=policy, obj_in=policy_in)
    return policy


@router.delete("/{policy_id}", response_model=schemas.Policy)
def delete_policy(
    *,
    db: Session = Depends(get_db),
    policy_id: int
):
    """
    Delete a policy.
    """
    policy = crud.policy.get(db=db, id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    policy = crud.policy.remove(db=db, id=policy_id)
    return policy


@router.post("/{policy_id}/failover", response_model=schemas.PolicyActionResponse)
def trigger_failover(
    *,
    db: Session = Depends(get_db),
    policy_id: int,
    action_request: schemas.PolicyActionRequest
):
    """
    Trigger a failover for the policy.
    """
    policy = crud.policy.get(db=db, id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    # In a real implementation, this would trigger the actual failover process
    return {
        "message": "Failover triggered",
        "policy_id": policy_id,
        "action": "failover",
        "triggered_by": action_request.triggered_by,
        "timestamp": "2023-01-01T00:00:00Z"  # Would be actual timestamp
    }


@router.post("/{policy_id}/failback", response_model=schemas.PolicyActionResponse)
def trigger_failback(
    *,
    db: Session = Depends(get_db),
    policy_id: int,
    action_request: schemas.PolicyActionRequest
):
    """
    Trigger a failback for the policy.
    """
    policy = crud.policy.get(db=db, id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    # In a real implementation, this would trigger the actual failback process
    return {
        "message": "Failback triggered",
        "policy_id": policy_id,
        "action": "failback",
        "triggered_by": action_request.triggered_by,
        "timestamp": "2023-01-01T00:00:00Z"  # Would be actual timestamp
    }


@router.get("/{policy_id}/status", response_model=schemas.PolicyStatus)
def get_policy_status(
    *,
    db: Session = Depends(get_db),
    policy_id: int
):
    """
    Get the current status of a policy.
    """
    policy = crud.policy.get(db=db, id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    # In a real implementation, this would check actual health status from monitoring services
    return {
        "policy_id": policy.id,
        "application_name": policy.application_name,
        "primary_region": policy.primary_region,
        "secondary_region": policy.secondary_region,
        "active": policy.active,
        "status": "primary_active" if policy.active else "secondary_active",  # Simplified
        "primary_health": "healthy",  # Would come from monitoring
        "secondary_health": "healthy",  # Would come from monitoring
        "replication_lag_seconds": 0,  # Would come from monitoring
        "last_failover": None,  # Would come from history
        "last_failback": None,  # Would come from history
        "next_evaluation": None,  # Would be calculated based on policy
        "active_alerts": []  # Would come from monitoring/alerting system
    }