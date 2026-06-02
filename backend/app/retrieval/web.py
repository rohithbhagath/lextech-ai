import asyncio
import logging
from typing import Any, Dict, List

from duckduckgo_search import DDGS
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class WebRetriever:
    """Retrieves real-time context from the web using DuckDuckGo search."""

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=6)
    )
    async def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Asynchronously searches the web with fallback retry wrappers."""
        return await asyncio.to_thread(self._search_sync, query, top_k)

    def _search_sync(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(keywords=query, max_results=top_k))

            formatted_results = []
            for idx, res in enumerate(results):
                formatted_results.append(
                    {
                        "chunk_id": f"web_{idx}_{hash(res.get('href', ''))}",
                        "content": f"Title: {res.get('title', '')}\nSnippet: {res.get('body', '')}\nLink: {res.get('href', '')}",
                        # Normalize score downward for web search since it is less trusted than legal database
                        "score": 0.6 / (idx + 1.0),
                        "metadata": {
                            "source": "web_search",
                            "title": res.get("title", ""),
                            "url": res.get("href", ""),
                        },
                        "source_type": "web_search",
                    }
                )
            return formatted_results
        except Exception as e:
            logger.warning(f"DuckDuckGo search failed. Error: {e}")
            return []
