import asyncio
import csv
import json
from pathlib import Path
from typing import Any, Dict, List


class StructuredLoader:
    """Asynchronous Loader for tabular and nested structured text format (JSON, CSV)."""

    @staticmethod
    async def load_json(file_path: Path) -> List[Dict[str, Any]]:
        return await asyncio.to_thread(StructuredLoader._load_json_sync, file_path)

    @staticmethod
    def _load_json_sync(file_path: Path) -> List[Dict[str, Any]]:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # If it's a list, process each record; otherwise, serialize the object
        if isinstance(data, list):
            return [
                {
                    "content": json.dumps(item, ensure_ascii=False, indent=2),
                    "metadata": {"index": idx},
                }
                for idx, item in enumerate(data)
            ]

        return [
            {"content": json.dumps(data, ensure_ascii=False, indent=2), "metadata": {}}
        ]

    @staticmethod
    async def load_csv(file_path: Path) -> List[Dict[str, Any]]:
        return await asyncio.to_thread(StructuredLoader._load_csv_sync, file_path)

    @staticmethod
    def _load_csv_sync(file_path: Path) -> List[Dict[str, Any]]:
        records = []
        with open(file_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                # Represent each row as a key-value description
                row_content = ", ".join(f"{k}: {v}" for k, v in row.items() if v)
                records.append(
                    {"content": row_content, "metadata": {"row_number": idx + 1}}
                )
        return records
