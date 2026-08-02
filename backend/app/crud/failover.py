from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime, timedelta

from app.models.failover import FailoverEvent
from app.schemas.failover import FailoverEventCreate


def create_failover_event(db: Session, event: FailoverEventCreate) -> FailoverEvent:
    """Create a new failover event record"""
    db_event = FailoverEvent(
        previous_cloud=event.previous_cloud,
        new_cloud=event.new_cloud,
        trigger_reason=event.trigger_reason,
        triggered_by=event.triggered_by,
        duration_seconds=event.duration_seconds,
        is_automatic=event.is_automatic,
        aws_healthy_before=event.aws_healthy_before,
        azure_healthy_before=event.azure_healthy_before,
        aws_healthy_after=event.aws_healthy_after,
        azure_healthy_after=event.azure_healthy_after
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event


def get_failover_event(db: Session, event_id: int) -> Optional[FailoverEvent]:
    """Get a failover event by ID"""
    return db.query(FailoverEvent).filter(FailoverEvent.id == event_id).first()


def get_failover_events(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None
) -> List[FailoverEvent]:
    """Get failover events with optional filtering"""
    query = db.query(FailoverEvent)

    if start_time:
        query = query.filter(FailoverEvent.timestamp >= start_time)

    if end_time:
        query = query.filter(FailoverEvent.timestamp <= end_time)

    return (
        query.order_by(FailoverEvent.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_failover_events_count(
    db: Session,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None
) -> int:
    """Get count of failover events with optional filtering"""
    query = db.query(FailoverEvent)

    if start_time:
        query = query.filter(FailoverEvent.timestamp >= start_time)

    if end_time:
        query = query.filter(FailoverEvent.timestamp <= end_time)

    return query.count()


def get_latest_failover_event(db: Session) -> Optional[FailoverEvent]:
    """Get the most recent failover event"""
    return (
        db.query(FailoverEvent)
        .order_by(FailoverEvent.timestamp.desc())
        .first()
    )