from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.api.deps import get_current_user
from backend.app.main import app
from backend.db.models.document import Document
from backend.db.session import get_db

client = TestClient(app)

# Helper UUIDs
TEST_USER_ID = "d3b07384-d113-4efb-a5d6-ec25d3b07384"
TEST_DOC_ID = "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d"

# --- Mocks and Dependency Overrides ---


async def override_get_db():
    mock_session = AsyncMock()
    # Mock commit, rollback, close methods
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.close = AsyncMock()
    yield mock_session


async def override_get_current_user():
    return {"id": TEST_USER_ID, "role": "user"}


async def override_get_current_admin():
    return {"id": TEST_USER_ID, "role": "admin"}


@pytest.fixture(autouse=True)
def reset_overrides():
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


# --- Basic & Health Endpoints Tests ---


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


@patch("backend.app.main.SessionLocal")
def test_ready_check_success(mock_session_local):
    mock_session = AsyncMock()
    mock_session_local.return_value.__aenter__.return_value = mock_session

    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "services": {"database": "connected"}}


@patch("backend.app.main.SessionLocal")
def test_ready_check_failure(mock_session_local):
    # Mock database failure on ready check
    mock_session = AsyncMock()
    mock_session.execute.side_effect = Exception("DB Connection Refused")
    mock_session_local.return_value.__aenter__.return_value = mock_session

    response = client.get("/ready")
    assert response.status_code == 503
    assert "Database service connection unavailable." in response.json()["detail"]


# --- Auth Token Generator Tests ---


def test_generate_auth_token():
    response = client.post(
        "/api/v1/auth/token", json={"user_id": TEST_USER_ID, "role": "admin"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user_id"] == TEST_USER_ID
    assert data["role"] == "admin"


# --- RAG Query Endpoint Tests ---


@patch("backend.app.api.v1.query.compiled_graph.ainvoke")
def test_run_query(mock_ainvoke):
    # Setup dependency overrides
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    # Mock LangGraph return value
    mock_ainvoke.return_value = {
        "original_query": "What is the liability standard in Delaware?",
        "current_query": "What is the liability standard in Delaware?",
        "user_id": TEST_USER_ID,
        "strategies": ["dense", "sparse"],
        "documents": [
            {
                "chunk_id": TEST_DOC_ID,
                "score": 0.92,
                "rerank_score": 0.95,
                "metadata": {"jurisdiction": "Delaware", "section_title": "Liability"},
            }
        ],
        "synthesized_answer": "Under Delaware law, the liability standard is gross negligence.",
        "post_processed_answer": "Under Delaware law, the liability standard is gross negligence.",
        "contradictions": [],
        "step_history": [
            "query_analyzer",
            "router_agent",
            "retrieval_executor",
            "context_evaluator",
            "answer_synthesizer",
            "post_processor",
        ],
    }

    response = client.post(
        "/api/v1/query",
        json={"query_text": "What is the liability standard in Delaware?"},
        headers={"Authorization": "Bearer mock-token"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["query_id"] is not None
    assert "Delaware" in data["answer_text"]
    assert len(data["sources"]) == 1
    assert data["sources"][0]["relevance_score"] == 0.95
    assert data["sources"][0]["metadata"]["jurisdiction"] == "Delaware"


# --- Documents Manager Endpoint Tests ---


def test_list_documents_unauthorized():
    # Attempting to access without token override
    response = client.get("/api/v1/documents")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_documents_success():
    app.dependency_overrides[get_current_user] = override_get_current_user

    # Define mock DB session override returning list of documents
    async def mock_get_db_docs():
        mock_session = AsyncMock()
        mock_result = MagicMock()

        # Instantiate test document instances
        doc = Document(
            id=uuid4(),
            title="Delaware Corp Act Section 102",
            content="Content of section 102...",
            metadata_json={"jurisdiction": "DE"},
            created_by=TEST_USER_ID,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        mock_result.scalars.return_value.all.return_value = [doc]
        mock_session.execute.return_value = mock_result
        yield mock_session

    app.dependency_overrides[get_db] = mock_get_db_docs

    response = client.get(
        "/api/v1/documents", headers={"Authorization": "Bearer mock-token"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "Delaware Corp Act Section 102"
    assert data[0]["metadata"]["jurisdiction"] == "DE"


@patch("backend.app.api.v1.documents.IngestionPipeline.ingest_file")
def test_ingest_document_as_admin(mock_ingest_file):
    app.dependency_overrides[get_current_user] = override_get_current_admin
    app.dependency_overrides[get_db] = override_get_db

    # Mock pipeline returns
    mock_ingest_file.return_value = {
        "document_id": TEST_DOC_ID,
        "status": "success",
        "chunks_count": 5,
    }

    response = client.post(
        "/api/v1/ingest",
        json={
            "title": "Important Precedent",
            "content": "This is a legal case detailing liability...",
        },
        headers={"Authorization": "Bearer mock-admin-token"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["document_id"] == TEST_DOC_ID
    assert data["status"] == "success"
    assert data["chunks_count"] == 5


def test_ingest_document_forbidden_for_regular_user():
    # Override user to be non-admin role
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_db] = override_get_db

    response = client.post(
        "/api/v1/ingest",
        json={
            "title": "Important Precedent",
            "content": "This is a legal case detailing liability...",
        },
        headers={"Authorization": "Bearer mock-token"},
    )

    # Regular user should receive 403 Forbidden
    assert response.status_code == 403
