from typing import Any, Dict, List, Optional

from sqlalchemy import select

from backend.db.models.document import Document
from backend.db.session import SessionLocal


class SQLRetriever:
    """Retrieves document records and content directly using relational filters (SQL queries)."""

    async def retrieve_documents(
        self,
        jurisdiction: Optional[str] = None,
        authority_level: Optional[str] = None,
        title_keyword: Optional[str] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Asynchronously queries the database for documents matching filters.
        """
        async with SessionLocal() as session:
            stmt = select(Document)

            # Apply filters
            # In our db schema, jurisdiction and authority_level are saved inside the JSONB metadata column
            # SQLAlchemy 2.0 JSONB key access looks like: Document.metadata_json['key']
            filters = []
            if jurisdiction:
                filters.append(
                    Document.metadata_json["jurisdiction"].astext == jurisdiction
                )
            if authority_level:
                filters.append(
                    Document.metadata_json["authority_level"].astext == authority_level
                )
            if title_keyword:
                filters.append(Document.title.ilike(f"%{title_keyword}%"))

            if filters:
                stmt = stmt.where(*filters)

            stmt = stmt.limit(limit)

            res = await session.execute(stmt)
            documents = res.scalars().all()

            results = []
            for doc in documents:
                results.append(
                    {
                        "document_id": str(doc.id),
                        "title": doc.title,
                        "content": doc.content,
                        "metadata": doc.metadata_json or {},
                        "source_type": "sql_metadata_filter",
                    }
                )
            return results
