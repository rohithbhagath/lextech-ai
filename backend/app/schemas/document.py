from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentBase(BaseModel):
    title: str = Field(..., max_length=500, description="Title of the document")
    content: str = Field(..., description="Raw text content of the document")
    metadata: Optional[dict] = Field(
        default_factory=dict, description="Metadata dictionary for index filtering"
    )


class DocumentCreate(DocumentBase):
    created_by: Optional[UUID] = Field(
        default=None, description="User ID of the document creator"
    )


class DocumentResponse(DocumentBase):
    id: UUID
    created_by: Optional[UUID]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Schema specifically tailored for POST /ingest request payload
class IngestRequest(BaseModel):
    title: str = Field(
        ..., min_length=1, max_length=500, description="Title of the document to ingest"
    )
    content: str = Field(
        ..., min_length=1, description="Raw document content to segment and embed"
    )
    metadata: Optional[dict] = Field(
        default_factory=dict,
        description="Custom metadata tags to associate with vectors",
    )


# Schema specifically tailored for POST /ingest response payload
class IngestResponse(BaseModel):
    document_id: UUID = Field(..., description="The registered document UUID")
    status: str = Field(
        ..., description="Ingestion execution state (e.g. success, queued)"
    )
    chunks_count: int = Field(
        ..., description="Number of document chunks produced and indexed"
    )
