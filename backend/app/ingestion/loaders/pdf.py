import asyncio
from pathlib import Path
from typing import Any, Dict, List

from pypdf import PdfReader


class PDFLoader:
    """Asynchronous PDF Loader extracting text and metadata from PDF files."""

    @staticmethod
    async def load(file_path: Path) -> List[Dict[str, Any]]:
        """
        Asynchronously reads a PDF file and returns a list of dictionaries,
        one per page, containing page content and page number.
        """
        return await asyncio.to_thread(PDFLoader._load_sync, file_path)

    @staticmethod
    def _load_sync(file_path: Path) -> List[Dict[str, Any]]:
        reader = PdfReader(str(file_path))
        pages_data = []

        for idx, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            pages_data.append(
                {
                    "content": text,
                    "metadata": {
                        "page_number": idx + 1,
                        "total_pages": len(reader.pages),
                    },
                }
            )
        return pages_data
