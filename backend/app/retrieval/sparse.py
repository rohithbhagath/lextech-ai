import logging
import os
from typing import Any, Dict, List, Optional

from elasticsearch import AsyncElasticsearch
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class SparseRetriever:
    """Retrieves document chunks using BM25 keyword matching via Elasticsearch."""

    def __init__(self):
        es_url = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")
        es_api_key = os.getenv("ELASTICSEARCH_API_KEY")

        # Initialize Async Elasticsearch client
        if es_api_key:
            self.client = AsyncElasticsearch(es_url, api_key=es_api_key)
        else:
            self.client = AsyncElasticsearch(es_url)

        self.index_name = os.getenv("ELASTICSEARCH_INDEX", "lextech_documents")

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=6)
    )
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Asynchronously runs BM25 search against Elasticsearch index."""
        try:
            # Construct standard search body
            must_clauses = [{"match": {"content": query}}]

            # Apply metadata filters if provided
            if filter_metadata:
                for k, v in filter_metadata.items():
                    must_clauses.append({"term": {f"metadata.{k}": v}})

            query_body = {"query": {"bool": {"must": must_clauses}}, "size": top_k}

            response = await self.client.search(index=self.index_name, body=query_body)

            results = []
            hits = response["hits"]["hits"]
            for hit in hits:
                source = hit["_source"]
                # Normalize score (Elasticsearch scores are unbounded, scale roughly)
                max_score = response["hits"]["max_score"] or 1.0
                score = hit["_score"] / max_score if max_score > 0 else 0.5

                results.append(
                    {
                        "chunk_id": hit["_id"],
                        "content": source.get("content", ""),
                        "score": score,
                        "metadata": source.get("metadata", {}),
                        "source_type": "sparse",
                    }
                )
            return results

        except Exception as e:
            # Gracefully handle connection errors in local-development
            logger.warning(
                f"Elasticsearch sparse query failed, returning empty. Error: {e}"
            )
            return []

    async def close(self):
        await self.client.close()
