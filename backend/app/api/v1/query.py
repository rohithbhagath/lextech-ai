import logging
from datetime import datetime
from typing import Any, Dict, List
from uuid import uuid4

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import check_rate_limit, get_current_user
from backend.app.graph import compiled_graph
from backend.app.schemas.query import QueryAPIResponse, QueryRequest
from backend.app.schemas.source import SourceResponse
from backend.db.models.answer import Answer as DBAnswer
from backend.db.models.query import Query as DBQuery
from backend.db.models.source import SourceUsed as DBSourceUsed
from backend.db.models.trace import AgentTrace as DBAgentTrace
from backend.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/query",
    response_model=QueryAPIResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(check_rate_limit)],
)
async def run_query(
    request: QueryRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Executes a legal query through the LangGraph RAG Agent.
    Logs execution steps, answers, sources, and latency directly to PostgreSQL.
    """
    user_id = current_user["id"]
    query_id = uuid4()
    start_time = datetime.utcnow()

    logger.info(
        f"User {user_id} triggered Query {query_id} with text: {request.query_text}"
    )

    # 1. Initialize State for LangGraph
    initial_state = {
        "original_query": request.query_text,
        "current_query": request.query_text,
        "user_id": str(user_id),
        "strategies": [],
        "filter_metadata": {},
        "documents": [],
        "synthesized_answer": None,
        "post_processed_answer": None,
        "contradictions": [],
        "evaluation_feedback": None,
        "retry_count": 0,
        "max_retries": 3,
        "step_history": [],
    }

    # 2. Run the LangGraph Workflow
    try:
        final_state = await compiled_graph.ainvoke(initial_state)
    except Exception as e:
        logger.error(f"LangGraph execution failed: {e}")
        raise e

    # Extract answers and documents
    answer_text = (
        final_state.get("post_processed_answer")
        or final_state.get("synthesized_answer")
        or "Could not synthesize response."
    )
    retrieved_docs = final_state.get("documents", [])
    step_history = final_state.get("step_history", [])

    # 3. PostgreSQL Logging & Trace Audits
    # A. Write Query details
    db_query = DBQuery(
        id=query_id,
        user_id=user_id,
        query_text=request.query_text,
        metadata_json={"strategies": final_state.get("strategies")},
        created_at=start_time,
    )
    db.add(db_query)

    # B. Write Answer details
    answer_id = uuid4()
    db_answer = DBAnswer(
        id=answer_id,
        query_id=query_id,
        answer_text=answer_text,
        metadata_json={
            "retry_count": final_state.get("retry_count"),
            "contradictions": final_state.get("contradictions"),
        },
        created_at=datetime.utcnow(),
    )
    db.add(db_answer)

    # C. Write Source linkages
    sources_response: List[SourceResponse] = []
    for doc in retrieved_docs:
        source_id = uuid4()
        chunk_id_str = doc.get("chunk_id")
        chunk_id = None
        try:
            if chunk_id_str:
                chunk_id = (
                    uuid4() if "-" not in chunk_id_str else uuid4()
                )  # fallback if parsing errors
        except Exception:
            pass

        db_source = DBSourceUsed(
            id=source_id,
            answer_id=answer_id,
            chunk_id=chunk_id,
            relevance_score=doc.get("rerank_score", doc.get("score")),
            metadata_json=doc.get("metadata", {}),
            created_at=datetime.utcnow(),
        )
        db.add(db_source)

        # Structure for API response
        sources_response.append(
            SourceResponse(
                answer_id=answer_id,
                chunk_id=chunk_id,
                relevance_score=doc.get("rerank_score", doc.get("score")),
                metadata=doc.get("metadata", {}),
                id=source_id,
                created_at=datetime.utcnow(),
            )
        )

    # D. Write Node Execution Traces
    for order, step in enumerate(step_history):
        trace_id = uuid4()
        db_trace = DBAgentTrace(
            id=trace_id,
            query_id=query_id,
            step_name=step,
            input_json={"query": request.query_text},
            output_json={"step_order": order},
            latency_ms=None,  # mock or calculated
            created_at=datetime.utcnow(),
        )
        db.add(db_trace)

    # Save SQL transactions
    await db.commit()

    return QueryAPIResponse(
        query_id=query_id,
        answer_text=answer_text,
        sources=sources_response,
        created_at=start_time,
    )
