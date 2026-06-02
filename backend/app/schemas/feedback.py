from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FeedbackBase(BaseModel):
    query_id: UUID = Field(..., description="The query ID being rated")
    rating: int = Field(..., ge=1, le=5, description="User rating from 1 to 5")
    feedback_text: Optional[str] = Field(
        default=None, description="Optional text review or comment from user"
    )
    metadata: Optional[dict] = Field(
        default_factory=dict, description="Metadata parameters for feedback context"
    )


class FeedbackCreate(FeedbackBase):
    pass


class FeedbackResponse(FeedbackBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
