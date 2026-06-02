import logging
import tempfile
from pathlib import Path
from typing import Any, Dict, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import RoleChecker, check_rate_limit, get_current_user
from backend.app.ingestion.pipeline import IngestionPipeline
from backend.app.schemas.document import DocumentResponse, IngestRequest, IngestResponse
from backend.db.models.document import Document as DBDocument
from backend.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter()

# Restricted access dependency: requires role "admin" to ingest documents
require_admin = RoleChecker(["admin"])


@router.post(
    "/ingest",
    response_model=IngestResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(check_rate_limit)],
)
async def ingest_document(
    request: IngestRequest,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Ingests document strings by writing them to a temporary file,
    segmenting/chunking, extracting metadata, and indexing.
    Restricted to Administrators.
    """
    logger.info(
        f"Admin User {current_user['id']} triggered ingestion of title: {request.title}"
    )

    # Instantiate pipeline orchestrator
    pipeline = IngestionPipeline()

    # Save content to temporary file for parser compatibility
    try:
        with tempfile.NamedTemporaryFile(
            suffix=".txt", delete=False, mode="w", encoding="utf-8"
        ) as temp_file:
            temp_file.write(request.content)
            temp_path = Path(temp_file.name)

        # Run async ingestion pipeline
        result = await pipeline.ingest_file(
            file_path=temp_path,
            title=request.title,
            user_id=current_user["id"],
            chunking_strategy="recursive",
        )

        # Clean up temp file
        temp_path.unlink(missing_ok=True)

        return IngestResponse(
            document_id=result["document_id"],
            status=result["status"],
            chunks_count=result["chunks_count"],
        )

    except Exception as e:
        logger.error(f"Document ingestion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest document. Reason: {e}",
        )


@router.get(
    "/documents",
    response_model=List[DocumentResponse],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(check_rate_limit)],
)
async def list_documents(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns lists of all ingested documents.
    Authorized for both standard users and administrators.
    """
    stmt = select(DBDocument).order_by(DBDocument.created_at.desc())
    res = await db.execute(stmt)
    db_docs = res.scalars().all()

    response = []
    for doc in db_docs:
        response.append(
            DocumentResponse(
                id=doc.id,
                title=doc.title,
                content=doc.content,
                metadata=doc.metadata_json or {},
                created_by=doc.created_by,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
        )
    return response
