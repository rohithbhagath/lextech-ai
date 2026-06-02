from typing import Any, Dict, Literal

from langgraph.graph import END, StateGraph

from backend.app.graph.nodes import (
    AnswerSynthesizerNode,
    ContextEvaluatorNode,
    PostProcessorNode,
    QueryAnalyzerNode,
    RetrievalExecutorNode,
    RouterAgentNode,
)
from backend.app.graph.state import AgentState

# --- Routing Conditional Functions ---


def route_after_context_evaluation(
    state: AgentState,
) -> Literal["retrieval_executor", "answer_synthesizer"]:
    """Decides if the graph should loop back for retrieval or continue to synthesis."""
    feedback = state.get("evaluation_feedback")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)

    if feedback == "insufficient" and retry_count < max_retries:
        return "retrieval_executor"

    return "answer_synthesizer"


def route_after_post_processing(
    state: AgentState,
) -> Literal["answer_synthesizer", "__end__"]:
    """Decides if the graph should rewrite the response due to contradictions or finish."""
    feedback = state.get("evaluation_feedback")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)

    if feedback == "contradictory" and retry_count < max_retries:
        return "answer_synthesizer"

    return "__end__"


# --- Workflow Builder ---


def build_workflow() -> StateGraph:
    """Builds and compiles the compiled LangGraph workflow state machine."""
    workflow = StateGraph(AgentState)

    # Add Nodes
    workflow.add_node("query_analyzer", QueryAnalyzerNode())
    workflow.add_node("router_agent", RouterAgentNode())
    workflow.add_node("retrieval_executor", RetrievalExecutorNode())
    workflow.add_node("context_evaluator", ContextEvaluatorNode())
    workflow.add_node("answer_synthesizer", AnswerSynthesizerNode())
    workflow.add_node("post_processor", PostProcessorNode())

    # Setup Edges
    workflow.set_entry_point("query_analyzer")

    workflow.add_edge("query_analyzer", "router_agent")
    workflow.add_edge("router_agent", "retrieval_executor")
    workflow.add_edge("retrieval_executor", "context_evaluator")

    # Conditional router after context evaluation (insufficient -> loop back to retrieve)
    workflow.add_conditional_edges(
        "context_evaluator",
        route_after_context_evaluation,
        {
            "retrieval_executor": "retrieval_executor",
            "answer_synthesizer": "answer_synthesizer",
        },
    )

    workflow.add_edge("answer_synthesizer", "post_processor")

    # Conditional router after post processing (contradictory -> loop back to synthesize)
    workflow.add_conditional_edges(
        "post_processor",
        route_after_post_processing,
        {"answer_synthesizer": "answer_synthesizer", "__end__": END},
    )

    return workflow.compile()


# Compile the graph for external usage
compiled_graph = build_workflow()
