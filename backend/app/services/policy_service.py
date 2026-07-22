from sqlalchemy.orm import Session
from app.models import policy as policy_model
from app.schemas import policy as policy_schema
from typing import List, Optional


def get_policy(db: Session, policy_id: int) -> Optional[policy_model.Policy]:
    return db.query(policy_model.Policy).filter(policy_model.Policy.id == policy_id).first()


def get_policies(
    db: Session,
    skip: int = 0,
    limit: int = 100
) -> List[policy_model.Policy]:
    return db.query(policy_model.Policy).offset(skip).limit(limit).all()


def create_policy(db: Session, policy_in: policy_schema.PolicyCreate) -> policy_model.Policy:
    db_obj = policy_model.Policy(
        application_name=policy_in.application_name,
        primary_region=policy_in.primary_region,
        secondary_region=policy_in.secondary_region,
        rpo_minutes=policy_in.rpo_minutes,
        rto_minutes=policy_in.rto_minutes,
        failure_threshold=policy_in.failure_threshold,
        evaluation_window_minutes=policy_in.evaluation_window_minutes,
        active=policy_in.active
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update_policy(
    db: Session,
    db_obj: policy_model.Policy,
    obj_in: policy_schema.PolicyUpdate
) -> policy_model.Policy:
    obj_data = obj_in.dict(exclude_unset=True)
    for field in obj_data:
        if hasattr(db_obj, field):
            setattr(db_obj, field, obj_data[field])
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete_policy(db: Session, policy_id: int) -> policy_model.Policy:
    obj = db.query(policy_model.Policy).filter(policy_model.Policy.id == policy_id).first()
    if obj:
        db.delete(obj)
        db.commit()
    return obj