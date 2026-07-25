from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List
from datetime import datetime
from enum import Enum


class HealthStatusEnum(str, Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class MonitoredServiceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    url: HttpUrl
    description: Optional[str] = None
    interval_seconds: int = Field(30, ge=5, le=3600)  # 5 seconds to 1 hour
    timeout_seconds: int = Field(10, ge=1, le=300)    # 1 second to 5 minutes
    failure_threshold: int = Field(3, ge=1, le=10)    # 1 to 10 consecutive failures
    recovery_threshold: int = Field(2, ge=1, le=10)   # 1 to 10 consecutive successes
    is_active: bool = True


class MonitoredServiceCreate(MonitoredServiceBase):
    pass


class MonitoredServiceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    url: Optional[HttpUrl] = None
    description: Optional[str] = None
    interval_seconds: Optional[int] = Field(None, ge=5, le=3600)
    timeout_seconds: Optional[int] = Field(None, ge=1, le=300)
    failure_threshold: Optional[int] = Field(None, ge=1, le=10)
    recovery_threshold: Optional[int] = Field(None, ge=1, le=10)
    is_active: Optional[bool] = None


class MonitoredServiceResponse(MonitoredServiceBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class HealthCheckBase(BaseModel):
    service_name: str = Field(..., min_length=1, max_length=100)
    endpoint_url: HttpUrl
    status_code: Optional[int] = Field(None, ge=100, le=599)
    response_time_ms: Optional[float] = Field(None, ge=0)
    is_healthy: bool
    error_message: Optional[str] = None


class HealthCheckCreate(HealthCheckBase):
    checked_at: Optional[datetime] = None


class HealthCheckResponse(HealthCheckBase):
    id: int
    checked_at: datetime
    
    class Config:
        from_attributes = True


class HealthStatusBase(BaseModel):
    service_name: str = Field(..., min_length=1, max_length=100)
    is_healthy: bool
    last_check_time: datetime
    last_error: Optional[str] = None
    consecutive_failures: int = Field(0, ge=0)
    consecutive_successes: int = Field(0, ge=0)


class HealthStatusResponse(HealthStatusBase):
    id: int
    
    class Config:
        from_attributes = True


class MonitoringStats(BaseModel):
    total_services: int
    active_services: int
    healthy_services: int
    unhealthy_services: int
    unknown_services: int
    total_checks_24h: int
    successful_checks_24h: int
    failed_checks_24h: int
    average_response_time_ms: Optional[float] = None
    uptime_percentage: float


# Legacy compatibility - keeping the old names for backward compatibility during transition
HealthCheckCreateLegacy = HealthCheckCreate
HealthCheckResponseLegacy = HealthCheckResponse
HealthStatusResponseLegacy = HealthStatusResponse
MonitoredServiceResponseLegacy = MonitoredServiceResponse
