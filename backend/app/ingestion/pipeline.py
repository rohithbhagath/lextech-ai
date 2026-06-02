import json
import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

# Import Chunkers
from backend.app.ingestion.chunkers import (
    CodeChunker,
    HierarchicalChunker,
    LegalChunker,
    RecursiveChunker,
)

# Import Embeddings and Vector DB
from backend.app.ingestion.embeddings import OpenAIEmbeddings, VectorStoreManager

# Import Loaders
from backend.app.ingestion.loaders import (
    DocxLoader,
    HTMLLoader,
    MarkdownLoader,
    PDFLoader,
    StructuredLoader,
)
from backend.app.observability import trace_span
from backend.db.models.chunk import Chunk
from backend.db.models.document import Document
from backend.db.session import SessionLocal

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Async Ingestion Pipeline coordinating loading, chunking, metadata extraction, database write, and vector indexing."""

    def __init__(self):
        self.embeddings_client = OpenAIEmbeddings()
        self.vector_store_manager = VectorStoreManager()

    @trace_span("ingest_file")
    async def ingest_file(
        self,
        file_path: Path,
        title: str,
        user_id: Optional[uuid.UUID] = None,
        chunking_strategy: str = "recursive",
        jurisdiction_fallback: str = "US Federal",
        authority_fallback: str = "Statute",
    ) -> Dict[str, Any]:
        """
        Coordinates the complete ingestion sequence:
          1. Loader selection and document parsing.
          2. LLM-based (Claude) or heuristic metadata extraction.
          3. Chunker selection and text segment splitting.
          4. Embedding generation for all chunks.
          5. SQL Database storage for Document and Chunk.
          6. Vector DB indexing (ChromaDB or Pinecone).
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Step 1: Parse file based on extension
        raw_pages = await self._parse_file(file_path)
        full_content = "\n\n".join(page["content"] for page in raw_pages)

        # Step 2: Extract document-level metadata (jurisdiction, authority level, entities)
        doc_metadata = await self._extract_metadata(
            full_content[:6000],  # Pass prefix to minimize tokens
            title,
            jurisdiction_fallback,
            authority_fallback,
        )

        # Step 3: Perform Chunking
        chunk_dicts = self._split_content(full_content, chunking_strategy, raw_pages)

        # Step 4: Generate Embeddings
        chunk_texts = [c["content"] for c in chunk_dicts]
        embeddings = await self.embeddings_client.embed_documents(chunk_texts)

        # Step 5: Persist to Postgres database
        document_id = uuid.uuid4()

        async with SessionLocal() as db_session:
            # Create primary document record
            db_doc = Document(
                id=document_id,
                title=title,
                content=full_content,
                metadata_json={
                    "jurisdiction": doc_metadata["jurisdiction"],
                    "authority_level": doc_metadata["authority_level"],
                    "entities": doc_metadata["entities"],
                    "chunking_strategy": chunking_strategy,
                },
                created_by=user_id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            db_session.add(db_doc)

            # Create chunk records and vector inputs
            vector_ids = []
            vector_metadatas = []

            for idx, (chunk_data, embedding) in enumerate(zip(chunk_dicts, embeddings)):
                chunk_id = uuid.uuid4()
                vector_id = f"vec_{chunk_id}"
                vector_ids.append(vector_id)

                # Combine doc metadata and chunk-level metadata
                full_chunk_meta = {
                    "document_id": str(document_id),
                    "jurisdiction": doc_metadata["jurisdiction"],
                    "authority_level": doc_metadata["authority_level"],
                    "section_title": chunk_data["metadata"].get(
                        "section_title", "General"
                    ),
                    "page_number": chunk_data["metadata"].get("page_number", 1),
                    "entities": ",".join(doc_metadata["entities"]),
                }
                vector_metadatas.append(full_chunk_meta)

                db_chunk = Chunk(
                    id=chunk_id,
                    document_id=document_id,
                    content=chunk_data["content"],
                    metadata_json=full_chunk_meta,
                    vector_id=vector_id,
                    created_at=datetime.utcnow(),
                )
                db_session.add(db_chunk)

            await db_session.commit()

        # Step 6: Index to Vector Database
        await self.vector_store_manager.upsert_vectors(
            ids=vector_ids,
            embeddings=embeddings,
            metadatas=vector_metadatas,
            documents=chunk_texts,
        )

        return {
            "document_id": document_id,
            "status": "success",
            "chunks_count": len(chunk_dicts),
        }

    @trace_span("parse_file")
    async def _parse_file(self, file_path: Path) -> List[Dict[str, Any]]:
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            return await PDFLoader.load(file_path)
        elif ext == ".docx":
            return await DocxLoader.load(file_path)
        elif ext in [".html", ".htm"]:
            return await HTMLLoader.load(file_path)
        elif ext in [".md", ".markdown"]:
            return await MarkdownLoader.load(file_path)
        elif ext == ".json":
            return await StructuredLoader.load_json(file_path)
        elif ext == ".csv":
            return await StructuredLoader.load_csv(file_path)
        else:
            # Fallback to plain text load
            content = file_path.read_text(encoding="utf-8")
            return [{"content": content, "metadata": {}}]

    @trace_span("extract_metadata")
    async def _extract_metadata(
        self,
        sample_text: str,
        title: str,
        jurisdiction_fallback: str,
        authority_fallback: str,
    ) -> Dict[str, Any]:
        """Extract metadata using Claude LLM analysis with regex heuristic fallback."""
        api_key = os.getenv("ANTHROPIC_API_KEY")

        # If API key isn't set or is a mock, use heuristic fallback
        if not api_key or api_key == "your_anthropic_api_key_here":
            return self._extract_metadata_heuristics(
                sample_text, jurisdiction_fallback, authority_fallback
            )

        try:
            # Call Claude API to extract structured parameters
            # Standard Anthropic Claude 3.5 Sonnet payload structure
            import httpx

            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": "claude-3-5-sonnet-20240620",
                        "max_tokens": 1000,
                        "temperature": 0.0,
                        "system": "You are a legal metadata extraction system. Respond ONLY in valid JSON format.",
                        "messages": [
                            {
                                "role": "user",
                                "content": (
                                    "Analyze the following legal document content prefix and extract: \n"
                                    "1. jurisdiction (e.g. US Federal, California, UK, Global)\n"
                                    "2. authority_level (e.g. Statute, Regulation, Case Law, Contract, Policy)\n"
                                    "3. entities (list of key organizational/company names, governing bodies, or individuals mentioned)\n\n"
                                    "Respond ONLY with a JSON object containing keys: 'jurisdiction', 'authority_level', 'entities'.\n\n"
                                    f"Document Title: {title}\n"
                                    f"Document Sample:\n{sample_text}"
                                ),
                            }
                        ],
                    },
                )

                if response.status_code == 200:
                    res_json = response.json()
                    res_content = res_json["content"][0]["text"]
                    # Extract JSON block
                    start = res_content.find("{")
                    end = res_content.rfind("}") + 1
                    data = json.loads(res_content[start:end])
                    return {
                        "jurisdiction": data.get("jurisdiction", jurisdiction_fallback),
                        "authority_level": data.get(
                            "authority_level", authority_fallback
                        ),
                        "entities": data.get("entities", []),
                    }
        except Exception as e:
            logger.warning(
                f"Claude metadata extraction failed, falling back to heuristics. Error: {e}"
            )

        return self._extract_metadata_heuristics(
            sample_text, jurisdiction_fallback, authority_fallback
        )

    def _extract_metadata_heuristics(
        self, text: str, jurisdiction_fallback: str, authority_fallback: str
    ) -> Dict[str, Any]:
        """Simple regex and token scan to approximate jurisdiction, authority level, and entities."""
        # Simple Jurisdiction Check
        jurisdiction = jurisdiction_fallback
        text_lower = text.lower()
        if "california" in text_lower:
            jurisdiction = "California"
        elif "delaware" in text_lower:
            jurisdiction = "Delaware"
        elif "united states" in text_lower or "federal" in text_lower:
            jurisdiction = "US Federal"

        # Simple Authority Level Check
        authority_level = authority_fallback
        if (
            "contract" in text_lower
            or "agreement" in text_lower
            or "lease" in text_lower
        ):
            authority_level = "Contract"
        elif "regulation" in text_lower or "rule" in text_lower:
            authority_level = "Regulation"
        elif "court" in text_lower or "judge" in text_lower or "v." in text_lower:
            authority_level = "Case Law"

        # Extract uppercase entities roughly
        entities = []
        entity_matches = re.findall(
            r"\b[A-Z][a-zA-Z0-9\s]{3,25}\b(?:\s+(?:Inc\.|Corp\.|LLC|LTD))?", text
        )
        if entity_matches:
            # Get unique values and filter out common false positives
            entities = list(
                set([m.strip() for m in entity_matches if len(m.split()) > 1])
            )[:5]

        return {
            "jurisdiction": jurisdiction,
            "authority_level": authority_level,
            "entities": entities,
        }

    def _split_content(
        self, content: str, strategy: str, raw_pages: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Handles selecting chunker and partitioning text into maps containing content & metadata."""
        strategy = strategy.lower()

        if strategy == "legal":
            chunker = LegalChunker()
            return chunker.split_text(content)

        elif strategy == "code":
            chunker = CodeChunker()
            splits = chunker.split_code(content)
            return [{"content": s, "metadata": {}} for s in splits]

        elif strategy == "hierarchical":
            chunker = HierarchicalChunker()
            structure = chunker.split_document(content)
            # Flatten structure into flat child array carrying reference to parent_id in metadata
            flattened_chunks = []
            for item in structure:
                for child in item["children"]:
                    flattened_chunks.append(
                        {
                            "content": child["content"],
                            "metadata": {
                                "parent_id": child["parent_id"],
                                "parent_content": item["parent_content"],
                            },
                        }
                    )
            return flattened_chunks

        else:  # Default is recursive
            chunker = RecursiveChunker()
            splits = chunker.split_text(content)

            # Re-associate page numbers if the document was loaded as pages
            chunks = []
            for split in splits:
                # Find which page this split belongs to by searching it
                page_num = 1
                for page in raw_pages:
                    if split in page["content"]:
                        page_num = page["metadata"].get("page_number", 1)
                        break
                chunks.append({"content": split, "metadata": {"page_number": page_num}})
            return chunks
