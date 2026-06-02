from typing import Any, Dict, List, Optional

from backend.app.retrieval.dense import DenseRetriever
from backend.app.retrieval.sparse import SparseRetriever


class HybridRetriever:
    """Fuses Dense (Semantic) and Sparse (BM25 Keyword) retrieval results using Reciprocal Rank Fusion (RRF)."""

    def __init__(
        self,
        dense_retriever: Optional[DenseRetriever] = None,
        sparse_retriever: Optional[SparseRetriever] = None,
    ):
        self.dense_retriever = dense_retriever or DenseRetriever()
        self.sparse_retriever = sparse_retriever or SparseRetriever()

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
        rrf_constant: int = 60,
    ) -> List[Dict[str, Any]]:
        """
        Retrieves in parallel from Dense and Sparse streams, then merges using Reciprocal Rank Fusion.
        """
        import asyncio

        # Run queries in parallel
        dense_results, sparse_results = await asyncio.gather(
            self.dense_retriever.retrieve(
                query, top_k=top_k * 2, filter_metadata=filter_metadata
            ),
            self.sparse_retriever.retrieve(
                query, top_k=top_k * 2, filter_metadata=filter_metadata
            ),
        )

        # Merge results via Reciprocal Rank Fusion (RRF)
        rrf_scores: Dict[str, float] = {}
        docs_map: Dict[str, Dict[str, Any]] = {}

        def apply_rrf(results: List[Dict[str, Any]]):
            for rank, doc in enumerate(results):
                chunk_id = doc["chunk_id"]
                if chunk_id not in docs_map:
                    docs_map[chunk_id] = doc

                # RRF Score calculation
                score = 1.0 / (rrf_constant + rank + 1)
                rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + score

        apply_rrf(dense_results)
        apply_rrf(sparse_results)

        # Build combined list sorted by RRF score
        sorted_ids = sorted(
            rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True
        )

        fused_results = []
        for cid in sorted_ids:
            doc = docs_map[cid].copy()
            # Normalize RRF score to range [0, 1] roughly (divide by max theoretical score: 2 * (1/61))
            doc["score"] = rrf_scores[cid] / (2.0 / (rrf_constant + 1))
            doc["source_type"] = "hybrid"
            fused_results.append(doc)

        return fused_results[:top_k]
