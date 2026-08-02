from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class FailoverEventBase(BaseModel):
    previous_cloud: str = Field(..., description="The cloud that was active before the event (AWS or Azure)")
    new_cloud: str = Field(..., description="The cloud that became active after the event (AWS or Azure)")
    trigger_reason: str = Field(..., description="Reason for the failover/failback event")
    triggered_by: str = Field(..., description="Who/what triggered the event (AUTOMATED or MANUAL)")
    duration_seconds: Optional[int] = Field(None, description="Duration of the failover event in seconds")
    is_automatic: bool = Field(True, description="Whether the event was triggered automatically")
    aws_healthy_before: Optional[bool] = Field(None, description="AWS health status before the event")
    azure_healthy_before: Optional[bool] = Field(None, description="Azure health status before the event")
    aws_healthy_after: Optional[bool] = Field(None, description="AWS health status after the event")
    azure_healthy_after: Optional[bool] = Field(None, description="Azure health status after the event")


class FailoverEventCreate(FailoverEventBase):
    pass


class FailoverEventResponse(FailoverEventBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


class CloudStatusResponse(BaseModel):
    active_cloud: str = Field(..., description="Currently active cloud (AWS or Azure)")
    aws_status: str = Field(..., description="AWS status (UP or DOWN)")
    azure_status: str = Field(..., description="Azure status (UP or DOWN)")
    last_check: Optional[datetime] = Field(None, description="Timestamp of last health check")
    response_times: dict = Field(..., description="Response times for each cloud in milliseconds")


class FailoverHistoryResponse(BaseModel):
    events: List[FailoverEventResponse]
    total: int
    skip: int
    limit: int


class ManualFailoverRequest(BaseModel):
    from_cloud: str = Field(..., description="Source cloud (AWS or Azure)")
    to_cloud: str = Field(..., description="Target cloud (AWS or Azure)")
    reason: str = Field(..., description="Reason for the failover")


class ManualFailoverResponse(BaseModel):
    message: str
    triggered_by: str
    timestamp: datetime