import logging
import os
from typing import Any, Dict, List

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """Reranks retrieved segments using Cohere Rerank API or an algorithmic fallback."""

    def __init__(self):
        self.cohere_api_key = os.getenv("COHERE_API_KEY")
        self.model = "rerank-english-v3.0"

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=6)
    )
    async def rerank(
        self, query: str, documents: List[Dict[str, Any]], top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """Asynchronously reranks documents based on query semantic relevance."""
        if not documents:
            return []

        # If Cohere API Key is present, execute API reranking
        if self.cohere_api_key and self.cohere_api_key != "your_cohere_api_key_here":
            try:
                doc_contents = [doc["content"] for doc in documents]
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.post(
                        "https://api.cohere.ai/v1/rerank",
                        headers={
                            "Authorization": f"Bearer {self.cohere_api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": self.model,
                            "query": query,
                            "documents": doc_contents,
                            "top_n": top_n,
                        },
                    )

                    if response.status_code == 200:
                        res_data = response.json()
                        reranked_docs = []
                        for result in res_data.get("results", []):
                            idx = result["index"]
                            score = result["relevance_score"]
                            doc = documents[idx].copy()
                            doc["rerank_score"] = score
                            reranked_docs.append(doc)
                        return reranked_docs
            except Exception as e:
                logger.warning(
                    f"Cohere rerank failed, falling back to heuristic scoring. Error: {e}"
                )

        # Fallback heuristic: basic character-level token overlap similarity
        return self._heuristic_rerank(query, documents, top_n)

    def _heuristic_rerank(
        self, query: str, documents: List[Dict[str, Any]], top_n: int
    ) -> List[Dict[str, Any]]:
        """A simple token overlap similarity scorer representing a local fallback."""
        query_tokens = set(query.lower().split())
        scored_docs = []

        for doc in documents:
            doc_copy = doc.copy()
            doc_tokens = set(doc["content"].lower().split())
            intersection = query_tokens.intersection(doc_tokens)
            union = query_tokens.union(doc_tokens)

            # Jaccard index score
            jaccard_score = len(intersection) / len(union) if union else 0.0

            # Combine original retrieval score and jaccard score
            base_score = doc.get("score", 0.5)
            doc_copy["rerank_score"] = (base_score * 0.4) + (jaccard_score * 0.6)
            scored_docs.append(doc_copy)

        # Sort by new rerank_score
        scored_docs.sort(key=lambda x: x["rerank_score"], reverse=True)
        return scored_docs[:top_n]
