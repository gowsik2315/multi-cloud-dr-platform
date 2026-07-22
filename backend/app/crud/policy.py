from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.policy import Policy
from app.schemas.policy import PolicyCreate, PolicyUpdate


def get(db: Session, id: int) -> Optional[Policy]:
    return db.query(Policy).filter(Policy.id == id).first()


def get_multi(
    db: Session, *, skip: int = 0, limit: int = 100
) -> List[Policy]:
    return db.query(Policy).offset(skip).limit(limit).all()


def create(db: Session, *, obj_in: PolicyCreate) -> Policy:
    db_obj = Policy(
        application_name=obj_in.application_name,
        primary_region=obj_in.primary_region,
        secondary_region=obj_in.secondary_region,
        rpo_minutes=obj_in.rpo_minutes,
        rto_minutes=obj_in.rto_minutes,
        failure_threshold=obj_in.failure_threshold,
        evaluation_window_minutes=obj_in.evaluation_window_minutes,
        active=obj_in.active
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update(
    db: Session,
    *,
    db_obj: Policy,
    obj_in: PolicyUpdate
) -> Policy:
    update_data = obj_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_obj, field, value)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def remove(db: Session, *, id: int) -> Policy:
    obj = db.query(Policy).get(id)
    db.delete(obj)
    db.commit()
    return obj