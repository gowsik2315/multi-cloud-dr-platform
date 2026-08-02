from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app import schemas, models
from app.api import deps
from app.services import policy_service
from app.api.v1.endpoints import monitoring, failover

api_router = APIRouter()


@api_router.get("/policies", response_model=List[schemas.policy.Policy])
def read_policies(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100
):
    """
    Retrieve policies.
    """
    policies = policy_service.get_policies(db, skip=skip, limit=limit)
    return policies


@api_router.post("/policies", response_model=schemas.policy.Policy)
def create_policy(
    *,
    db: Session = Depends(deps.get_db),
    policy_in: schemas.policy.PolicyCreate
):
    """
    Create new policy.
    """
    policy = policy_service.create_policy(db=db, policy_in=policy_in)
    return policy


@api_router.get("/policies/{policy_id}", response_model=schemas.policy.Policy)
def read_policy(
    *,
    db: Session = Depends(deps.get_db),
    policy_id: int
):
    """
    Get policy by ID.
    """
    policy = policy_service.get_policy(db=db, policy_id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    return policy


@api_router.put("/policies/{policy_id}", response_model=schemas.policy.Policy)
def update_policy(
    *,
    db: Session = Depends(deps.get_db),
    policy_id: int,
    policy_in: schemas.policy.PolicyUpdate
):
    """
    Update a policy.
    """
    policy = policy_service.get_policy(db=db, policy_id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    policy = policy_service.update_policy(
        db=db, db_obj=policy, obj_in=policy_in
    )
    return policy


@api_router.delete("/policies/{policy_id}", response_model=schemas.policy.Policy)
def delete_policy(
    *,
    db: Session = Depends(deps.get_db),
    policy_id: int
):
    """
    Delete a policy.
    """
    policy = policy_service.get_policy(db=db, policy_id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    policy = policy_service.delete_policy(db=db, policy_id=policy_id)
    return policy


@api_router.post("/policies/{policy_id}/failover")
def trigger_failover(
    *,
    db: Session = Depends(deps.get_db),
    policy_id: int
):
    """
    Trigger a failover for the policy.
    """
    # This would integrate with the orchestration service
    policy = policy_service.get_policy(db=db, policy_id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    # In a real implementation, this would trigger the actual failover process
    return {"message": "Failover triggered", "policy_id": policy_id}


@api_router.post("/policies/{policy_id}/failback")
def trigger_failback(
    *,
    db: Session = Depends(deps.get_db),
    policy_id: int
):
    """
    Trigger a failback for the policy.
    """
    # This would integrate with the orchestration service
    policy = policy_service.get_policy(db=db, policy_id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    # In a real implementation, this would trigger the actual failback process
    return {"message": "Failback triggered", "policy_id": policy_id}


@api_router.get("/policies/{policy_id}/status")
def get_policy_status(
    *,
    db: Session = Depends(deps.get_db),
    policy_id: int
):
    """
    Get the current status of a policy.
    """
    policy = policy_service.get_policy(db=db, policy_id=policy_id)
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy not found"
        )
    # In a real implementation, this would check actual health status
    return {
        "policy_id": policy.id,
        "application_name": policy.application_name,
        "primary_region": policy.primary_region,
        "secondary_region": policy.secondary_region,
        "active": policy.active,
        # Additional status fields would come from monitoring services
        "status": "active" if policy.active else "inactive"
    }


# Include monitoring routes
api_router.include_router(
    monitoring.router,
    prefix="/monitor",
    tags=["monitoring"]
)

# Include failover routes
api_router.include_router(
    failover.router,
    prefix="/failover",
    tags=["failover"]
)
