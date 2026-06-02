from typing import Any, Dict, List, Optional

from tenacity import retry, stop_after_attempt, wait_exponential

from backend.app.ingestion.embeddings.openai import OpenAIEmbeddings
from backend.app.ingestion.embeddings.vector_stores import VectorStoreManager


class DenseRetriever:
    """Retrieves context segments semantically from the vector database (Chroma/Pinecone)."""

    def __init__(self):
        self.embeddings = OpenAIEmbeddings()
        self.vector_store = VectorStoreManager()

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=6)
    )
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Asynchronously computes query embedding and queries vector DB with retry capabilities.
        Returns a list of dictionaries with matching chunk details.
        """
        query_vector = await self.embeddings.embed_query(query)
        matches = await self.vector_store.query_vectors(
            query_embedding=query_vector, top_k=top_k, filter_metadata=filter_metadata
        )

        # Standardize return format
        results = []
        for match in matches:
            results.append(
                {
                    "chunk_id": match["id"].replace(
                        "vec_", ""
                    ),  # Strip prefix to get UUID
                    "content": match["content"],
                    "score": match["score"],
                    "metadata": match["metadata"],
                    "source_type": "dense",
                }
            )
        return results
