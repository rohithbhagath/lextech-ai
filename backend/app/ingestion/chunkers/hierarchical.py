import uuid
from typing import Any, Dict, List

from backend.app.ingestion.chunkers.recursive import RecursiveChunker


class HierarchicalChunker:
    """Generates larger parent chunks mapped to smaller child chunks for multi-vector retrieval."""

    def __init__(
        self,
        parent_size: int = 1600,
        parent_overlap: int = 200,
        child_size: int = 400,
        child_overlap: int = 50,
    ):
        self.parent_splitter = RecursiveChunker(
            chunk_size=parent_size, chunk_overlap=parent_overlap
        )
        self.child_splitter = RecursiveChunker(
            chunk_size=child_size, chunk_overlap=child_overlap
        )

    def split_document(self, text: str) -> List[Dict[str, Any]]:
        """
        Splits text into parent-child structure.
        Returns a list of dictionaries with parent details and its child list.
        """
        parents = self.parent_splitter.split_text(text)
        hierarchical_structure = []

        for parent_text in parents:
            parent_id = str(uuid.uuid4())
            children = self.child_splitter.split_text(parent_text)

            hierarchical_structure.append(
                {
                    "parent_id": parent_id,
                    "parent_content": parent_text,
                    "children": [
                        {
                            "child_id": str(uuid.uuid4()),
                            "parent_id": parent_id,
                            "content": child_text,
                        }
                        for child_text in children
                    ],
                }
            )

        return hierarchical_structure
