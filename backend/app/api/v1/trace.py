import logging
from typing import Any, Dict, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_current_user
from backend.app.schemas.trace import AgentTraceResponse
from backend.db.models.trace import AgentTrace as DBAgentTrace
from backend.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get(
    "/trace/{session_id}",
    response_model=List[AgentTraceResponse],
    status_code=status.HTTP_200_OK,
)
async def get_execution_trace(
    session_id: UUID,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieves all agent execution trace records associated with a specific query session ID.
    """
    logger.info(
        f"User {current_user['id']} requested traces for query session: {session_id}"
    )

    # Query database for matching trace steps ordered by execution sequence time
    stmt = (
        select(DBAgentTrace)
        .where(DBAgentTrace.query_id == session_id)
        .order_by(DBAgentTrace.created_at.asc())
    )
    res = await db.execute(stmt)
    db_traces = res.scalars().all()

    if not db_traces:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No execution traces found for session ID {session_id}",
        )

    response = []
    for trace in db_traces:
        response.append(
            AgentTraceResponse(
                id=trace.id,
                query_id=trace.query_id,
                step_name=trace.step_name,
                input=trace.input_json or {},
                output=trace.output_json or {},
                latency_ms=trace.latency_ms,
                created_at=trace.created_at,
            )
        )
    return response
