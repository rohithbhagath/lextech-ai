from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SourceBase(BaseModel):
    answer_id: UUID
    chunk_id: Optional[UUID] = None
    relevance_score: Optional[float] = Field(
        default=None, description="Relevance score computed by RAG retrieval"
    )
    metadata: Optional[dict] = Field(
        default_factory=dict, description="Metadata dictionary for the source chunk"
    )


class SourceCreate(SourceBase):
    pass


class SourceResponse(SourceBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
