import asyncio
import logging
from typing import Any, Dict, List, Optional

from backend.app.observability import trace_span
from backend.app.retrieval.dense import DenseRetriever
from backend.app.retrieval.graph import GraphRetriever
from backend.app.retrieval.hybrid import HybridRetriever
from backend.app.retrieval.reranker import CrossEncoderReranker
from backend.app.retrieval.sparse import SparseRetriever
from backend.app.retrieval.web import WebRetriever

logger = logging.getLogger(__name__)


class RetrievalOrchestrator:
    """Orchestrates parallel retrieval strategies, handles deduplication, and coordinates semantic reranking."""

    def __init__(self):
        self.dense_retriever = DenseRetriever()
        self.sparse_retriever = SparseRetriever()
        self.hybrid_retriever = HybridRetriever(
            self.dense_retriever, self.sparse_retriever
        )
        self.graph_retriever = GraphRetriever()
        self.web_retriever = WebRetriever()
        self.reranker = CrossEncoderReranker()

    @trace_span("retrieve_and_rerank")
    async def retrieve_and_rerank(
        self,
        query: str,
        strategies: List[str],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
        enable_reranking: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Asynchronously triggers selected retrieval strategies in parallel,
        deduplicates chunks, and applies Cross-Encoder reranking.
        """
        tasks = []

        # Parse selected strategies
        if "hybrid" in strategies:
            tasks.append(
                self.hybrid_retriever.retrieve(
                    query, top_k=top_k * 2, filter_metadata=filter_metadata
                )
            )
        else:
            if "dense" in strategies:
                tasks.append(
                    self.dense_retriever.retrieve(
                        query, top_k=top_k * 2, filter_metadata=filter_metadata
                    )
                )
            if "sparse" in strategies:
                tasks.append(
                    self.sparse_retriever.retrieve(
                        query, top_k=top_k * 2, filter_metadata=filter_metadata
                    )
                )

        if "web" in strategies:
            tasks.append(self.web_retriever.retrieve(query, top_k=top_k * 2))

        if not tasks:
            # Default fallback to dense
            tasks.append(
                self.dense_retriever.retrieve(
                    query, top_k=top_k * 2, filter_metadata=filter_metadata
                )
            )

        # Execute parallel tasks
        results_lists = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten and deduplicate results
        flat_results = []
        for res in results_lists:
            if isinstance(res, Exception):
                logger.error(f"Retrieval task failed: {res}")
                continue
            flat_results.extend(res)

        deduped_docs = self._deduplicate_chunks(flat_results)

        # Optionally retrieve structural graph context (neighbors) for top matches
        if "graph" in strategies and deduped_docs:
            import uuid

            # Fetch neighbors for top 2 matches to restore reading context
            graph_tasks = []
            for doc in deduped_docs[:2]:
                try:
                    cid = uuid.UUID(doc["chunk_id"])
                    graph_tasks.append(
                        self.graph_retriever.retrieve_neighbors(cid, context_window=1)
                    )
                except (ValueError, KeyError):
                    continue

            if graph_tasks:
                graph_results = await asyncio.gather(
                    *graph_tasks, return_exceptions=True
                )
                for res in graph_results:
                    if isinstance(res, Exception):
                        continue
                    deduped_docs.extend(res)

                # Re-deduplicate after adding graph adjacent chunks
                deduped_docs = self._deduplicate_chunks(deduped_docs)

        # Apply Cross-Encoder reranking
        if enable_reranking and deduped_docs:
            reranked_docs = await self.reranker.rerank(query, deduped_docs, top_n=top_k)
            return reranked_docs

        return deduped_docs[:top_k]

    def _deduplicate_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Deduplicates list of chunks by ID, merging source types and keeping highest base score."""
        seen_chunks: Dict[str, Dict[str, Any]] = {}
        for chunk in chunks:
            cid = chunk["chunk_id"]
            if cid not in seen_chunks:
                seen_chunks[cid] = chunk.copy()
            else:
                # Chunk already seen; keep highest score
                if chunk["score"] > seen_chunks[cid]["score"]:
                    seen_chunks[cid]["score"] = chunk["score"]
                # Append source type tracking details
                existing_source = seen_chunks[cid]["source_type"]
                new_source = chunk["source_type"]
                if new_source not in existing_source:
                    seen_chunks[cid][
                        "source_type"
                    ] = f"{existing_source} + {new_source}"

        # Return list sorted by score
        sorted_chunks = list(seen_chunks.values())
        sorted_chunks.sort(key=lambda x: x["score"], reverse=True)
        return sorted_chunks
