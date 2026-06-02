import uuid
from typing import Any, Dict, List

from sqlalchemy import select

from backend.db.models.chunk import Chunk
from backend.db.session import SessionLocal


class GraphRetriever:
    """Retrieves document structural context (neighbor nodes/preceding & succeeding chunks) to preserve legal context flow."""

    async def retrieve_neighbors(
        self, chunk_id: uuid.UUID, context_window: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Retrieves the preceding and succeeding chunks of a given chunk_id within the same document.
        Ensures reading order is maintained.
        """
        async with SessionLocal() as session:
            # 1. Fetch current chunk to find its document_id and creation time/order
            query_curr = select(Chunk).where(Chunk.id == chunk_id)
            res_curr = await session.execute(query_curr)
            curr_chunk = res_curr.scalar_one_or_none()

            if not curr_chunk:
                return []

            doc_id = curr_chunk.document_id

            # 2. Fetch all chunks for the document ordered by created_at or document_id
            # In production, we'd also sort by page_number or a specific sequence index
            query_all = (
                select(Chunk)
                .where(Chunk.document_id == doc_id)
                .order_by(Chunk.created_at.asc())
            )
            res_all = await session.execute(query_all)
            all_chunks = list(res_all.scalars().all())

            # 3. Find current chunk position
            curr_idx = -1
            for idx, chk in enumerate(all_chunks):
                if chk.id == chunk_id:
                    curr_idx = idx
                    break

            if curr_idx == -1:
                return []

            # 4. Extract neighbor bounds
            start_idx = max(0, curr_idx - context_window)
            end_idx = min(len(all_chunks), curr_idx + context_window + 1)

            neighbor_nodes = []
            for idx in range(start_idx, end_idx):
                chk = all_chunks[idx]
                neighbor_nodes.append(
                    {
                        "chunk_id": str(chk.id),
                        "content": chk.content,
                        # Calculate rank similarity: direct match is 1.0, neighbors are lower
                        "score": (
                            1.0
                            if idx == curr_idx
                            else 0.8 / (abs(idx - curr_idx) + 0.2)
                        ),
                        "metadata": chk.metadata_json or {},
                        "source_type": "graph_adjacent",
                    }
                )
            return neighbor_nodes

    async def retrieve_connected_entities(
        self, entity_list: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Retrieves other chunks that share matching entity keys (acting as an entity graph node connection).
        """
        if not entity_list:
            return []

        async with SessionLocal() as session:
            results = []
            for entity in entity_list:
                # Query chunks whose metadata JSON contains the entity term
                # JSONB containment or text match
                # Using ILIKE check in the serialized metadata column for robust local match
                stmt = (
                    select(Chunk)
                    .where(
                        Chunk.metadata_json.cast(type_=Chunk.content.type).ilike(
                            f"%{entity}%"
                        )
                    )
                    .limit(3)
                )
                res = await session.execute(stmt)
                chunks = res.scalars().all()
                for chk in chunks:
                    results.append(
                        {
                            "chunk_id": str(chk.id),
                            "content": chk.content,
                            "score": 0.7,
                            "metadata": chk.metadata_json or {},
                            "source_type": f"graph_entity_link ({entity})",
                        }
                    )
            return results
