from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class PolicyActionResponse(BaseModelStatus(BaseModel):
    policy_id: int
    application_name: str = Field(..., max_length=100)
    primary_region: str = Field(..., max_length=50)
    secondary_region = Field(..., max_length=50)
    rpo_minutes: int = Field(..., gt=0)
    rto_minutes: int = Field(..., gt=0)
    failure_threshold: int = Field(..., ge=1)
    evaluation_window_minutes: int = Field(..., gt=0)
    active: Optional[bool] = True


class PolicyCreate(PolicyBase):
    pass


class PolicyUpdate(BaseModel):
    application_name: Optional[str] = Field(None, max_length=100)
    primary_region: Optional[str] = Field(None, max_length=50)
    secondary_region: Optional[str] = Field(None, max_length=50)
    rpo_minutes: Optional[int] = Field(None, gt=0)
    rto_minutes: Optional[int] = Field(None, gt=0)
    failure_threshold: Optional[int] = Field(None, ge=1)
    evaluation_window_minutes: Optional[int] = Field(None, gt=0)
    active: Optional[bool] = None


class PolicyInDBBase(PolicyBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class Policy(PolicyInDBBase):
    pass


class PolicyActionRequest(BaseModel):
    trigger_reason: str = Field(..., max_length=255)
    triggered_by: str = Field(..., regex="^(MANUAL|AUTOMATED_TEST)$")


class PolicyActionResponse(BaseModel):
    message: str
    policy_id: int
    action: str  # "failover" or "failback"
    triggered_by: str
    timestamp: datetime


class PolicyStatus(BaseModel):
    policy_id: int
    application_name: str
    primary_region: str
    secondary_region: str
    active: bool
    status: str  # e.g., "primary_active", "secondary_active", "failover_in_progress", etc.
    primary_health: str  # e.g., "healthy", "degraded", "unhealthy"
    secondary_health: str  # e.g., "healthy", "degraded", "unhealthy"
    replication_lag_seconds: int
    last_failover: Optional[datetime]
    last_failback: Optional[datetime]
    next_evaluation: datetime
    active_alerts: List[dict]  # Simplified for now; in reality would be a proper Alert model