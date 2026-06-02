from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AgentTraceBase(BaseModel):
    query_id: UUID
    step_name: str = Field(
        ..., max_length=255, description="Name of the agent step or graph node"
    )
    input: Optional[dict] = Field(
        default_factory=dict, description="Input variables to this agent step"
    )
    output: Optional[dict] = Field(
        default_factory=dict, description="Output variables from this agent step"
    )
    latency_ms: Optional[int] = Field(
        default=None, description="Step latency in milliseconds"
    )


class AgentTraceCreate(AgentTraceBase):
    pass


class AgentTraceResponse(AgentTraceBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
