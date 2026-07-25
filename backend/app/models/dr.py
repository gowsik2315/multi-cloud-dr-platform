from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from app.db.session import Base
from datetime import datetime


class DRResourceMapping(Base):
    """
    Mapping between primary and secondary resources for DR purposes
    """
    __tablename__ = "dr_resource_mappings"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=False)
    resource_type = Column(String(50), nullable=False)  # e.g., 'database', 'storage', 'compute'
    primary_resource_id = Column(String(255), nullable=False)
    secondary_resource_id = Column(String(255), nullable=True)
    sync_status = Column(String(20), default='PENDING')  # PENDING, IN_SYNC, OUT_OF_SYNC, FAILED
    last_sync = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    # policy = relationship("Policy", back_populates="resource_mappings")


class DRFailoverHistory(Base):
    """
    History of DR failover and failback operations
    """
    __tablename__ = "dr_failover_history"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=False)
    trigger_reason = Column(String(255), nullable=False)
    started_by = Column(String(50), nullable=False)  # MANUAL or AUTOMATED
    failed_over_to_secondary = Column(Boolean, nullable=False)  # True=failover, False=failback
    start_time = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False)  # IN_PROGRESS, COMPLETED, FAILED, ROLLED_BACK
    primary_healthy_during_event = Column(Boolean, nullable=True)  # Was primary healthy during failover?
    secondary_healthy_during_event = Column(Boolean, nullable=True)  # Was secondary healthy during failover?
    data_loss_risk = Column(Boolean, default=False)  # Whether there was potential data loss
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    # policy = relationship("Policy", back_populates="failover_history")