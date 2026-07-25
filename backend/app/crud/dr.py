from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from typing import List, Optional
from datetime import datetime, timedelta

from app.models.dr import DRResourceMapping, DRFailoverHistory
from app.models.policy import Policy


def get_dr_resource_mapping(db: Session, mapping_id: int) -> Optional[DRResourceMapping]:
    """Get a DR resource mapping by ID"""
    return db.query(DRResourceMapping).filter(DRResourceMapping.id == mapping_id).first()


def get_dr_resource_mappings_by_policy(
    db: Session, policy_id: int, skip: int = 0, limit: int = 100
) -> List[DRResourceMapping]:
    """Get DR resource mappings for a specific policy"""
    return (
        db.query(DRResourceMapping)
        .filter(DRResourceMapping.policy_id == policy_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_dr_resource_mapping(
    db: Session, policy_id: int, resource_type: str,
    primary_resource_id: str, secondary_resource_id: Optional[str] = None
) -> DRResourceMapping:
    """Create a new DR resource mapping"""
    db_mapping = DRResourceMapping(
        policy_id=policy_id,
        resource_type=resource_type,
        primary_resource_id=primary_resource_id,
        secondary_resource_id=secondary_resource_id,
        sync_status="PENDING"
    )
    db.add(db_mapping)
    db.commit()
    db.refresh(db_mapping)
    return db_mapping


def update_dr_resource_mapping_sync_status(
    db: Session, mapping_id: int, sync_status: str,
    secondary_resource_id: Optional[str] = None
) -> Optional[DRResourceMapping]:
    """Update the sync status of a DR resource mapping"""
    db_mapping = get_dr_resource_mapping(db, mapping_id)
    if db_mapping:
        db_mapping.sync_status = sync_status
        db_mapping.last_sync = datetime.utcnow()
        if secondary_resource_id is not None:
            db_mapping.secondary_resource_id = secondary_resource_id
        db.commit()
        db.refresh(db_mapping)
    return db_mapping


def get_dr_failover_history(
    db: Session, policy_id: int, skip: int = 0, limit: int = 100
) -> List[DRFailoverHistory]:
    """Get DR failover history for a specific policy"""
    return (
        db.query(DRFailoverHistory)
        .filter(DRFailoverHistory.policy_id == policy_id)
        .order_by(desc(DRFailoverHistory.start_time))
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_dr_failover_record(
    db: Session, policy_id: int, trigger_reason: str,
    triggered_by: str, failed_over_to_secondary: bool
) -> DRFailoverHistory:
    """Create a new DR failover/failback record"""
    db_history = DRFailoverHistory(
        policy_id=policy_id,
        trigger_reason=trigger_reason,
        triggered_by=triggered_by,
        failed_over_to_secondary=failed_over_to_secondary,
        status="IN_PROGRESS"
    )
    db.add(db_history)
    db.commit()
    db.refresh(db_history)
    return db_history


def update_dr_failover_record(
    db: Session, history_id: int, status: str,
    end_time: Optional[datetime] = None
) -> Optional[DRFailoverHistory]:
    """Update a DR failover/failback record"""
    db_history = (
        db.query(DRFailoverHistory)
        .filter(DRFailoverHistory.id == history_id)
        .first()
    )
    if db_history:
        db_history.status = status
        if end_time is not None:
            db_history.end_time = end_time
        db.commit()
        db.refresh(db_history)
    return db_history


def get_latest_dr_failover_record(
    db: Session, policy_id: int
) -> Optional[DRFailoverHistory]:
    """Get the most recent DR failover/failback record for a policy"""
    return (
        db.query(DRFailoverHistory)
        .filter(DRFailoverHistory.policy_id == policy_id)
        .order_by(desc(DRFailoverHistory.start_time))
        .first()
    )