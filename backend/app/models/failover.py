from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from app.db.session import Base
from datetime import datetime


class FailoverEvent(Base):
    """
    History of cloud failover and failback operations
    """
    __tablename__ = "failover_events"

    id = Column(Integer, primary_key=True, index=True)
    previous_cloud = Column(String(20), nullable=False)  # AWS or Azure
    new_cloud = Column(String(20), nullable=False)       # AWS or Azure
    trigger_reason = Column(String(255), nullable=False)
    triggered_by = Column(String(20), nullable=False)    # AUTOMATED or MANUAL
    duration_seconds = Column(Integer, nullable=True)
    is_automatic = Column(Boolean, nullable=False, default=True)
    aws_healthy_before = Column(Boolean, nullable=True)
    azure_healthy_before = Column(Boolean, nullable=True)
    aws_healthy_after = Column(Boolean, nullable=True)
    azure_healthy_after = Column(Boolean, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Indexes for common queries
    __table_args__ = (
        # Index for querying events by time range
        # Index for querying by cloud transition
    )


# Note: Indexes are commented out for simplicity, but in a production environment
# you would want to add appropriate indexes based on query patterns