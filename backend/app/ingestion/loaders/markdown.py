import asyncio
import re
from pathlib import Path
from typing import Any, Dict, List


class MarkdownLoader:
    """Asynchronous Markdown Loader capturing titles and structural text."""

    @staticmethod
    async def load(file_path: Path) -> List[Dict[str, Any]]:
        return await asyncio.to_thread(MarkdownLoader._load_sync, file_path)

    @staticmethod
    def _load_sync(file_path: Path) -> List[Dict[str, Any]]:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Simple extraction of the first H1 header as section_title
        h1_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        section_title = h1_match.group(1).strip() if h1_match else file_path.stem

        return [{"content": content, "metadata": {"section_title": section_title}}]
