import logging
from datetime import datetime
from typing import Any, Dict
from uuid import uuid4

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import check_rate_limit, get_current_user
from backend.app.schemas.feedback import FeedbackCreate, FeedbackResponse
from backend.db.models.feedback import Feedback as DBFeedback
from backend.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(check_rate_limit)],
)
async def submit_feedback(
    request: FeedbackCreate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Submits user review feedback (rating, comment) for an executed query session.
    Logs feedback directly to PostgreSQL.
    """
    feedback_id = uuid4()
    logger.info(
        f"User {current_user['id']} submitted feedback {feedback_id} for Query: {request.query_id} with rating: {request.rating}"
    )

    db_feedback = DBFeedback(
        id=feedback_id,
        query_id=request.query_id,
        rating=request.rating,
        feedback_text=request.feedback_text,
        metadata_json=request.metadata or {},
        created_at=datetime.utcnow(),
    )

    db.add(db_feedback)
    await db.commit()

    return FeedbackResponse(
        id=feedback_id,
        query_id=request.query_id,
        rating=request.rating,
        feedback_text=request.feedback_text,
        metadata=request.metadata or {},
        created_at=datetime.utcnow(),
    )
