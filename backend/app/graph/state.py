from typing import Any, Dict, List, Optional, TypedDict


class AgentState(TypedDict):
    """Execution state representing the RAG agentic workflow data context."""

    original_query: str
    current_query: str
    user_id: Optional[str]
    strategies: List[str]
    filter_metadata: Optional[Dict[str, Any]]
    documents: List[Dict[str, Any]]
    synthesized_answer: Optional[str]
    post_processed_answer: Optional[str]
    contradictions: Optional[List[str]]
    evaluation_feedback: Optional[str]
    retry_count: int
    max_retries: int
    step_history: List[str]
