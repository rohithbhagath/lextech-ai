from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.answer import AnswerResponse
from backend.app.schemas.source import SourceResponse


class QueryBase(BaseModel):
    query_text: str = Field(..., description="The query string submitted by the user")
    metadata: Optional[dict] = Field(
        default_factory=dict, description="Metadata dictionary context for the query"
    )


class QueryCreate(QueryBase):
    user_id: Optional[UUID] = Field(
        default=None, description="Reference ID of the user submitting the query"
    )


# Schema mapping to database schema response
class QueryDBResponse(QueryBase):
    id: UUID
    user_id: Optional[UUID]
    created_at: datetime
    answers: List[AnswerResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# Schema specifically tailored for POST /query endpoint payload
class QueryRequest(BaseModel):
    query_text: str = Field(..., min_length=1, description="Question or query string")
    user_id: Optional[UUID] = Field(
        default=None, description="Optional user ID submitting the query"
    )


# Schema specifically tailored for POST /query endpoint response
class QueryAPIResponse(BaseModel):
    query_id: UUID = Field(..., description="Unique query registration ID")
    answer_text: str = Field(..., description="Synthesized response from Claude")
    sources: List[SourceResponse] = Field(
        default_factory=list, description="Documents chunks retrieved and utilized"
    )
    created_at: datetime
