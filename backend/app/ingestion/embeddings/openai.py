import os
from typing import List

from openai import AsyncOpenAI


class OpenAIEmbeddings:
    """Asynchronous client calling OpenAI API for text-embedding-3-large."""

    def __init__(self, model: str = "text-embedding-3-large", dimensions: int = 3072):
        self.model = model
        self.dimensions = dimensions
        # Instantiates the async client reading OPENAI_API_KEY from environment
        self.client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY", "mock-key"))

    async def embed_query(self, text: str) -> List[float]:
        """Generates an embedding vector for a single query string."""
        response = await self.client.embeddings.create(
            input=[text], model=self.model, dimensions=self.dimensions
        )
        return response.data[0].embedding

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Generates embedding vectors for a batch of documents."""
        if not texts:
            return []

        # Batch requests to OpenAI (limit size is 2048 typically, we can chunk if needed)
        response = await self.client.embeddings.create(
            input=texts, model=self.model, dimensions=self.dimensions
        )
        return [item.embedding for item in response.data]
