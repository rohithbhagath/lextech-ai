import asyncio
from pathlib import Path
from typing import Any, Dict, List

import docx


class DocxLoader:
    """Asynchronous DOCX Loader extracting text from Word documents."""

    @staticmethod
    async def load(file_path: Path) -> List[Dict[str, Any]]:
        """
        Asynchronously reads a DOCX file and returns its content.
        """
        return await asyncio.to_thread(DocxLoader._load_sync, file_path)

    @staticmethod
    def _load_sync(file_path: Path) -> List[Dict[str, Any]]:
        doc = docx.Document(str(file_path))
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)

        # Combine paragraphs to process as one single block
        content = "\n\n".join(full_text)
        return [
            {"content": content, "metadata": {"paragraphs_count": len(doc.paragraphs)}}
        ]
