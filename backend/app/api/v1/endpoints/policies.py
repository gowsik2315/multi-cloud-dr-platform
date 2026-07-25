from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from app import crud, schemas
from app.db.session import get_db
from app.services.orchestration_service import orchestration_service

router = APIRouter()


@router.get("/", response_model=List[schemas.policy.Policy])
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


@router.post("/", response_model=schemas.policy.Policy, status_code=status.HTTP_201_CREATED)
def create_policy(
    *,
    db: Session = Depends(get_db),
    policy_in: schemas.policy.PolicyCreate
):
    """
    Create new policy.
    """
    policy = crud.policy.create(db=db, obj_in=policy_in)
    return policy


@router.get("/{policy_id}", response_model=schemas.policy.Policy)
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


@router.put("/{policy_id}", response_model=schemas.policy.Policy)
def update_policy(
    *,
    db: Session = Depends(get_db),
    policy_id: int,
    policy_in: schemas.policy.PolicyUpdate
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


@router.delete("/{policy_id}", response_model=schemas.policy.Policy)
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


@router.post("/{policy_id}/failover", response_model=schemas.policy.PolicyActionResponse)
def trigger_failover(
    *,
    db: Session = Depends(get_db),
    policy_id: int,
    action_request: schemas.policy.PolicyActionRequest,
    background_tasks: BackgroundTasks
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

    # Execute failover in background to avoid blocking the API response
    def execute_failover():
        # Create a new database session for the background task
        from app.db.session import SessionLocal
        db_session = SessionLocal()
        try:
            # This would typically call the orchestration service
            # For now, we'll simulate by updating the policy directly
            # In a full implementation, we'd use: orchestration_service._execute_failover(policy, db_session)

            # Simple implementation: toggle the active flag to indicate secondary is active
            policy_update = schemas.policy.PolicyUpdate(active=False)  # False = secondary active
            updated_policy = crud.policy.update_policy(
                db=db_session, db_obj=policy, obj_in=policy_update
            )

            if updated_policy:
                # Create a failover history record
                from app import models
                from datetime import datetime
                import uuid

                dr_history = models.DRFailoverHistory(
                    policy_id=policy.id,
                    trigger_reason=action_request.trigger_reason or "Manual failover triggered",
                    started_by=action_request.triggered_by,
                    failed_over_to_secondary=True,
                    start_time=datetime.utcnow(),
                    status="COMPLETED",
                    end_time=datetime.utcnow()
                )
                db_session.add(dr_history)
                db_session.commit()

        except Exception as e:
            # Log the error - in production, use proper logging
            print(f"Error executing failover: {e}")
            if db_session:
                db_session.rollback()
        finally:
            if db_session:
                db_session.close()

    # Add the failover execution to background tasks
    background_tasks.add_task(execute_failover)

    return {
        "message": "Failover initiated",
        "policy_id": policy_id,
        "action": "failover",
        "triggered_by": action_request.triggered_by,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.post("/{policy_id}/failback", response_model=schemas.policy.PolicyActionResponse)
def trigger_failback(
    *,
    db: Session = Depends(get_db),
    policy_id: int,
    action_request: schemas.policy.PolicyActionRequest,
    background_tasks: BackgroundTasks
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

    # Execute failback in background to avoid blocking the API response
    def execute_failback():
        # Create a new database session for the background task
        from app.db.session import SessionLocal
        db_session = SessionLocal()
        try:
            # This would typically call the orchestration service
            # For now, we'll simulate by updating the policy directly
            # In a full implementation, we'd use: orchestration_service._execute_failback(policy, db_session)

            # Simple implementation: toggle the active flag back to indicate primary is active
            policy_update = schemas.policy.PolicyUpdate(active=True)  # True = primary active
            updated_policy = crud.policy.update_policy(
                db=db_session, db_obj=policy, obj_in=policy_update
            )

            if updated_policy:
                # Create a failback history record
                from app import models
                from datetime import datetime
                import uuid

                dr_history = models.DRFailoverHistory(
                    policy_id=policy.id,
                    trigger_reason=action_request.trigger_reason or "Manual failback triggered",
                    started_by=action_request.triggered_by,
                    failed_over_to_secondary=False,  # This is a failback
                    start_time=datetime.utcnow(),
                    status="COMPLETED",
                    end_time=datetime.utcnow()
                )
                db_session.add(dr_history)
                db_session.commit()

        except Exception as e:
            # Log the error - in production, use proper logging
            print(f"Error executing failback: {e}")
            if db_session:
                db_session.rollback()
        finally:
            if db_session:
                db_session.close()

    # Add the failback execution to background tasks
    background_tasks.add_task(execute_failback)

    return {
        "message": "Failback initiated",
        "policy_id": policy_id,
        "action": "failback",
        "triggered_by": action_request.triggered_by,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@router.get("/{policy_id}/status", response_model=schemas.policy.PolicyStatus)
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