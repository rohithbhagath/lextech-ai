import asyncio
from pathlib import Path
from typing import Any, Dict, List

from bs4 import BeautifulSoup


class HTMLLoader:
    """Asynchronous HTML Loader processing pages and cleaning tags."""

    @staticmethod
    async def load(file_path: Path) -> List[Dict[str, Any]]:
        return await asyncio.to_thread(HTMLLoader._load_sync, file_path)

    @staticmethod
    def _load_sync(file_path: Path) -> List[Dict[str, Any]]:
        with open(file_path, "r", encoding="utf-8") as f:
            soup = BeautifulSoup(
                f.read(), "lxml" if "lxml" in soup_parsers() else "html.parser"
            )

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        title = soup.title.string.strip() if soup.title else file_path.stem
        text = soup.get_text()

        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        clean_text = "\n".join(chunk for chunk in chunks if chunk)

        return [{"content": clean_text, "metadata": {"section_title": title}}]


def soup_parsers():
    # Helper to check available parsers
    import sys

    return sys.modules
