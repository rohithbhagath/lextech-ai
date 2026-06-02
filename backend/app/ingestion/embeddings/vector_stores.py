import asyncio
import os
from typing import Any, Dict, List, Optional

import chromadb
from pinecone import Pinecone


class VectorStoreManager:
    """Manages indexing documents to either local ChromaDB or production Pinecone."""

    def __init__(self, provider: Optional[str] = None):
        self.provider = provider or os.getenv("VECTOR_DB_PROVIDER", "chroma").lower()
        self.dimension = 3072  # matching text-embedding-3-large

        if self.provider == "pinecone":
            self.pinecone_key = os.getenv("PINECONE_API_KEY", "")
            self.index_name = os.getenv("PINECONE_INDEX_NAME", "lextech-legal-docs")
            self.pc = Pinecone(api_key=self.pinecone_key)
        else:  # chroma default
            self.chroma_host = os.getenv("CHROMA_HOST", "localhost")
            self.chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
            self._chroma_client = None

    @property
    def chroma_client(self):
        if self._chroma_client is None:
            self._chroma_client = chromadb.HttpClient(
                host=self.chroma_host, port=self.chroma_port
            )
        return self._chroma_client

    async def upsert_vectors(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
        documents: List[str],
    ) -> None:
        """Asynchronously upserts a batch of document vectors to the active provider."""
        if self.provider == "pinecone":
            await asyncio.to_thread(
                self._upsert_pinecone, ids, embeddings, metadatas, documents
            )
        else:
            await asyncio.to_thread(
                self._upsert_chroma, ids, embeddings, metadatas, documents
            )

    def _upsert_pinecone(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
        documents: List[str],
    ) -> None:
        index = self.pc.Index(self.index_name)

        # Format payloads for Pinecone (include doc content in metadata for retrieval)
        vectors_to_upsert = []
        for i, (vid, emb, meta, doc) in enumerate(
            zip(ids, embeddings, metadatas, documents)
        ):
            # Combine content into metadata
            pinecone_meta = {**meta, "text": doc}
            vectors_to_upsert.append((vid, emb, pinecone_meta))

        index.upsert(vectors=vectors_to_upsert)

    def _upsert_chroma(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
        documents: List[str],
    ) -> None:
        # Chroma handles metadata and documents natively
        collection = self.chroma_client.get_or_create_collection(
            name="lextech_legal_collection", metadata={"hnsw:space": "cosine"}
        )
        collection.upsert(
            ids=ids, embeddings=embeddings, metadatas=metadatas, documents=documents
        )

    async def query_vectors(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Asynchronously queries vectors from the active provider."""
        if self.provider == "pinecone":
            return await asyncio.to_thread(
                self._query_pinecone, query_embedding, top_k, filter_metadata
            )
        else:
            return await asyncio.to_thread(
                self._query_chroma, query_embedding, top_k, filter_metadata
            )

    def _query_pinecone(
        self,
        query_embedding: List[float],
        top_k: int,
        filter_metadata: Optional[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        index = self.pc.Index(self.index_name)
        result = index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True,
            filter=filter_metadata,
        )

        matches = []
        for match in result.matches:
            meta = match.metadata or {}
            content = meta.pop("text", "")
            matches.append(
                {
                    "id": match.id,
                    "score": match.score,
                    "content": content,
                    "metadata": meta,
                }
            )
        return matches

    def _query_chroma(
        self,
        query_embedding: List[float],
        top_k: int,
        filter_metadata: Optional[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        collection = self.chroma_client.get_or_create_collection(
            name="lextech_legal_collection"
        )
        result = collection.query(
            query_embeddings=[query_embedding], n_results=top_k, where=filter_metadata
        )

        matches = []
        if result and result["ids"]:
            # De-nest results
            ids = result["ids"][0]
            documents = (
                result["documents"][0] if result["documents"] else [""] * len(ids)
            )
            metadatas = (
                result["metadatas"][0] if result["metadatas"] else [{}] * len(ids)
            )
            distances = (
                result["distances"][0] if result["distances"] else [0.0] * len(ids)
            )

            for i in range(len(ids)):
                # Invert distance to represent similarity score roughly
                score = 1.0 - distances[i]
                matches.append(
                    {
                        "id": ids[i],
                        "score": score,
                        "content": documents[i],
                        "metadata": metadatas[i],
                    }
                )
        return matches
