from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Text, ForeignKey, Index
from sqlalchemy.sql import func
from app.db.session import Base
from datetime import datetime


class MonitoredService(Base):
    """
    Service being monitored for health
    """
    __tablename__ = "monitored_services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    url = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    interval_seconds = Column(Integer, nullable=False, default=30)
    timeout_seconds = Column(Integer, nullable=False, default=10)
    failure_threshold = Column(Integer, nullable=False, default=3)
    recovery_threshold = Column(Integer, nullable=False, default=2)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Indexes for common queries
    __table_args__ = (
        Index('ix_monitored_services_name', 'name'),
        Index('ix_monitor_active', 'is_active'),
    )


class HealthCheck(Base):
    """
    Individual health check result record
    """
    __tablename__ = "health_checks"

    id = Column(Integer, primary_key=True, index=True)
    service_name = Column(String(100), nullable=False, index=True)
    endpoint_url = Column(String(500), nullable=False)
    status_code = Column(Integer, nullable=True)
    response_time_ms = Column(Float, nullable=True)
    is_healthy = Column(Boolean, nullable=False)
    error_message = Column(Text, nullable=True)
    checked_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Indexes for common queries
    __table_args__ = (
        Index('ix_health_checks_service_time', 'service_name', 'checked_at'),
        Index('ix_health_checks_healthy_time', 'is_healthy', 'checked_at'),
    )


class HealthStatus(Base):
    """
    Current health status of services (latest known state)
    """
    __tablename__ = "health_status"

    id = Column(Integer, primary_key=True, index=True)
    service_name = Column(String(100), unique=True, nullable=False, index=True)
    endpoint_url = Column(String(500), nullable=False)
    is_healthy = Column(Boolean, nullable=False, default=False)
    last_check_time = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_error = Column(Text, nullable=True)
    consecutive_failures = Column(Integer, nullable=False, default=0)
    consecutive_successes = Column(Integer, nullable=False, default=0)

    # Indexes for common queries
    __table_args__ = (
        Index('ix_health_status_healthy', 'is_healthy'),
    )
