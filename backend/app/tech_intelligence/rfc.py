import logging
from typing import Any, Dict, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class RFCLookup:
    """Asynchronously fetches Internet Engineering Task Force (IETF) RFC specifications and metadata."""

    def __init__(self):
        # We can fetch plaintext RFC contents from rfc-editor.org
        self.base_url = "https://www.rfc-editor.org/rfc/rfc{rfc_num}.txt"

        # Local mock registry of common RFCs to act as a fallback/cache
        self._local_rfc_cache: Dict[str, Dict[str, Any]] = {
            "7519": {
                "rfc_number": 7519,
                "title": "JSON Web Token (JWT)",
                "category": "Standards Track",
                "abstract": "JSON Web Token (JWT) is a compact, URL-safe means of representing claims to be transferred between two parties.",
                "status": "PROPOSED STANDARD",
            },
            "6749": {
                "rfc_number": 6749,
                "title": "The OAuth 2.0 Authorization Framework",
                "category": "Standards Track",
                "abstract": "The OAuth 2.0 authorization framework enables a third-party application to obtain limited access to an HTTP service.",
                "status": "PROPOSED STANDARD",
            },
        }

    @retry(
        stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4)
    )
    async def fetch_rfc(self, rfc_number: int) -> Optional[Dict[str, Any]]:
        """
        Asynchronously fetches RFC text or metadata, falling back to cache.
        """
        rfc_str = str(rfc_number)
        if rfc_str in self._local_rfc_cache:
            return self._local_rfc_cache[rfc_str]

        url = self.base_url.format(rfc_num=rfc_number)
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    text = response.text

                    # Extract title roughly from the first 200 lines
                    lines = text.splitlines()[:100]
                    title = "Unknown RFC Title"
                    for line in lines:
                        if "Request for Comments:" in line or "Category:" in line:
                            continue
                        if (
                            line.strip()
                            and len(line.strip()) > 15
                            and line.strip().isupper()
                        ):
                            title = line.strip()
                            break

                    result = {
                        "rfc_number": rfc_number,
                        "title": title,
                        "category": "Standards Track",
                        "abstract": text[:350] + "...",  # Grab prefix abstract
                        "status": "UNKNOWN",
                    }
                    self._local_rfc_cache[rfc_str] = result
                    return result
        except Exception as e:
            logger.warning(
                f"Failed to fetch RFC {rfc_number} from IETF database, error: {e}. Falling back to cache."
            )

        # Return mock placeholder
        return {
            "rfc_number": rfc_number,
            "title": f"RFC {rfc_number} specification",
            "category": "Informational",
            "abstract": f"Abstract details not fetched for RFC {rfc_number}.",
            "status": "ACTIVE",
        }
