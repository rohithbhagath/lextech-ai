import json
import logging
import os
from typing import Any, Dict, List, Optional

import httpx

from backend.app.graph.state import AgentState
from backend.app.observability import trace_span
from backend.app.retrieval.orchestrator import RetrievalOrchestrator

logger = logging.getLogger(__name__)


# --- Unified Claude Async Helper ---
# ...
# (call_claude_async definition is unchanged, lines 13-50)
async def call_claude_async(system_prompt: str, user_prompt: str) -> str:
    """Helper calling Anthropic Claude API asynchronously with fallback mocks."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key == "your_anthropic_api_key_here":
        # Fallback Mock logic for local testing/development
        if "reformulate" in user_prompt.lower():
            return "refined legal search query for case law"
        if "contradict" in user_prompt.lower():
            return "[]"  # Empty list representing no contradictions detected
        return "Mock response from legal assistant. (Please add valid ANTHROPIC_API_KEY for Claude integration)."

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-3-5-sonnet-20240620",
                    "max_tokens": 1500,
                    "temperature": 0.0,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
            )

            if response.status_code == 200:
                res_data = response.json()
                return res_data["content"][0]["text"].strip()
            else:
                logger.error(
                    f"Claude API failed: {response.status_code} - {response.text}"
                )
    except Exception as e:
        logger.error(f"Error calling Claude: {e}")

    return "Error generating response from Claude. Local fallback active."


# --- Nodes Implementation ---


class QueryAnalyzerNode:
    """Node: QueryAnalyzer - Classifies legal intent, extracts parameters, and selects base strategies."""

    @trace_span("query_analyzer")
    async def __call__(self, state: AgentState) -> Dict[str, Any]:

        query = state["original_query"]
        logger.info(f"QueryAnalyzer executing for query: {query}")

        system = (
            "You are a legal query intent analyzer. Respond ONLY with a JSON object."
        )
        user = (
            "Analyze the legal question: \n"
            f'"{query}"\n\n'
            "Extract:\n"
            "1. categories: list of tags (e.g. contract, corporate, criminal, litigation)\n"
            "2. jurisdiction: e.g. US Federal, California, Delaware, unknown\n"
            "3. authority_level: e.g. Statute, Case Law, Regulation, Contract, unknown\n"
            "4. requires_web_search: true/false (true if asking about recent news, current events, or terms outside typical statutes)\n\n"
            "Format response as JSON: {'categories': [], 'jurisdiction': '', 'authority_level': '', 'requires_web_search': false}"
        )

        # Get Claude analysis or use local fallback
        res_text = await call_claude_async(system, user)

        try:
            start = res_text.find("{")
            end = res_text.rfind("}") + 1
            data = json.loads(res_text[start:end])
        except Exception:
            # Fallback parsing heuristics
            data = {
                "categories": ["general_legal"],
                "jurisdiction": "unknown",
                "authority_level": "unknown",
                "requires_web_search": False,
            }

        # Dynamically set initial strategies
        strategies = ["dense"]
        if (
            data.get("requires_web_search")
            or "latest" in query.lower()
            or "recent" in query.lower()
        ):
            strategies.append("web")
        if (
            data.get("authority_level") != "unknown"
            or "section" in query.lower()
            or "article" in query.lower()
        ):
            strategies.append("sparse")  # Enables hybrid RRF search
            strategies.append("graph")  # Enables adjacent reading flow expansion

        filter_metadata = {}
        if data.get("jurisdiction") != "unknown":
            filter_metadata["jurisdiction"] = data["jurisdiction"]
        if data.get("authority_level") != "unknown":
            filter_metadata["authority_level"] = data["authority_level"]

        return {
            "current_query": query,
            "strategies": strategies,
            "filter_metadata": filter_metadata,
            "step_history": state.get("step_history", []) + ["QueryAnalyzer"],
        }


class RouterAgentNode:
    """Node: RouterAgent - Validates and coordinates search strategy routing pathways."""

    @trace_span("router_agent")
    async def __call__(self, state: AgentState) -> Dict[str, Any]:
        logger.info("RouterAgent executing strategy evaluations.")
        strategies = state.get("strategies", ["dense"])

        # If both dense and sparse exist, merge into hybrid
        if "dense" in strategies and "sparse" in strategies:
            strategies = [s for s in strategies if s not in ["dense", "sparse"]]
            strategies.insert(0, "hybrid")

        return {
            "strategies": strategies,
            "step_history": state.get("step_history", []) + ["RouterAgent"],
        }


class RetrievalExecutorNode:
    """Node: RetrievalExecutor - Triggers parallel search clients and consolidates results."""

    def __init__(self):
        self.orchestrator = RetrievalOrchestrator()

    @trace_span("retrieval_executor")
    async def __call__(self, state: AgentState) -> Dict[str, Any]:
        query = state["current_query"]
        strategies = state["strategies"]
        filters = state.get("filter_metadata")

        logger.info(f"RetrievalExecutor searching for '{query}' using {strategies}")

        # Run retrieval pipeline
        documents = await self.orchestrator.retrieve_and_rerank(
            query=query,
            strategies=strategies,
            top_k=5,
            filter_metadata=filters,
            enable_reranking=True,
        )

        return {
            "documents": documents,
            "step_history": state.get("step_history", []) + ["RetrievalExecutor"],
        }


class ContextEvaluatorNode:
    """Node: ContextEvaluator - Assesses document relevance, reformulates queries if context is insufficient."""

    @trace_span("context_evaluator")
    async def __call__(self, state: AgentState) -> Dict[str, Any]:
        documents = state.get("documents", [])
        retry_count = state.get("retry_count", 0)
        max_retries = state.get("max_retries", 3)

        logger.info(
            f"ContextEvaluator checking {len(documents)} retrieved docs. Current retry: {retry_count}"
        )

        # Heuristics: if no docs or all scores are very low, context is insufficient
        is_sufficient = len(documents) > 0 and any(
            doc.get("score", doc.get("rerank_score", 0)) > 0.35 for doc in documents
        )

        if is_sufficient or retry_count >= max_retries:
            return {
                "evaluation_feedback": (
                    "sufficient" if is_sufficient else "max_retries_reached"
                ),
                "step_history": state.get("step_history", []) + ["ContextEvaluator"],
            }

        # Otherwise: Context is insufficient, trigger query reformulation
        logger.info("Context insufficient. Reformulating query...")
        system = (
            "You are a legal search optimizer. Output ONLY the refined search query."
        )
        user = (
            f"The original query was: \"{state['original_query']}\"\n"
            f"The failed query was: \"{state['current_query']}\"\n"
            "We found no relevant documents. Suggest a reformulated query that simplifies search terms, "
            "uses synonyms, or focuses on the key legal issue. Return ONLY the new query string."
        )

        new_query = await call_claude_async(system, user)

        return {
            "current_query": new_query,
            "retry_count": retry_count + 1,
            "evaluation_feedback": "insufficient",
            "step_history": state.get("step_history", [])
            + ["ContextEvaluator (Reformulation)"],
        }


class AnswerSynthesizerNode:
    """Node: AnswerSynthesizer - Synthesizes responses based on validated context documents."""

    @trace_span("answer_synthesizer")
    async def __call__(self, state: AgentState) -> Dict[str, Any]:
        query = state["original_query"]
        documents = state.get("documents", [])

        logger.info(
            f"AnswerSynthesizer creating reply using {len(documents)} context docs."
        )

        context_str = ""
        for idx, doc in enumerate(documents):
            source = doc.get("metadata", {}).get("source", "Legal Database")
            context_str += f"[Source {idx + 1} - {source}]:\n{doc['content']}\n\n"

        system = (
            "You are a professional legal assistant. Answer the user's query utilizing ONLY the provided context blocks. "
            "Always cite sources by their [Source X] index. If the answer cannot be derived from the context, state that clearly."
        )
        user = (
            f"Context Documents:\n{context_str}\n"
            f'User Question: "{query}"\n\n'
            "Generate legal analysis with citations:"
        )

        answer = await call_claude_async(system, user)

        return {
            "synthesized_answer": answer,
            "step_history": state.get("step_history", []) + ["AnswerSynthesizer"],
        }


class PostProcessorNode:
    """Node: PostProcessor - Audits synthesized response for contradictions, factual errors, or compliance guidelines."""

    @trace_span("post_processor")
    async def __call__(self, state: AgentState) -> Dict[str, Any]:
        answer = state.get("synthesized_answer", "")
        documents = state.get("documents", [])
        retry_count = state.get("retry_count", 0)

        max_retries = state.get("max_retries", 3)

        logger.info("PostProcessor performing self-contradiction checking.")

        context_str = "\n\n".join(doc["content"] for doc in documents)

        system = "You are a legal editor auditing legal responses. Respond ONLY in valid JSON format."
        user = (
            "Check if the synthesized legal answer contradicts any direct statements in the context document chunks. \n\n"
            f"Context Documents:\n{context_str}\n\n"
            f"Synthesized Answer:\n{answer}\n\n"
            "Return a JSON list of contradictions found, e.g. ['Statement X claims A but Context says B']. "
            "If there are no contradictions, respond with an empty list: []"
        )

        res_text = await call_claude_async(system, user)

        try:
            start = res_text.find("[")
            end = res_text.rfind("]") + 1
            contradictions = json.loads(res_text[start:end])
        except Exception:
            contradictions = []

        if not contradictions or retry_count >= max_retries:
            return {
                "post_processed_answer": answer,
                "contradictions": contradictions,
                "evaluation_feedback": "passed",
                "step_history": state.get("step_history", []) + ["PostProcessor"],
            }

        # Contradictions found, retry synthesis
        logger.info(
            f"Contradictions detected: {contradictions}. Returning to Synthesizer."
        )
        return {
            "retry_count": retry_count + 1,
            "contradictions": contradictions,
            "evaluation_feedback": "contradictory",
            "step_history": state.get("step_history", [])
            + ["PostProcessor (Contradiction Loop)"],
        }
