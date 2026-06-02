from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.app.api.deps import get_current_user
from backend.app.evaluation.ragas_evaluator import (
    RagasEvaluator,
    generate_100_evaluation_samples,
)
from backend.app.main import app

client = TestClient(app)

# Helper mock user
TEST_USER_ID = "d3b07384-d113-4efb-a5d6-ec25d3b07384"


async def override_get_current_user():
    return {"id": TEST_USER_ID, "role": "user"}


def test_generate_samples():
    """Verify programmatic generation of 100 legal evaluation samples."""
    samples = generate_100_evaluation_samples()
    assert len(samples) == 100
    for sample in samples:
        assert "id" in sample
        assert "category" in sample
        assert "query" in sample
        assert "contexts" in sample
        assert "answer" in sample
        assert "ground_truth" in sample
        assert isinstance(sample["contexts"], list)
        assert len(sample["contexts"]) >= 1


def test_offline_evaluation_heuristics():
    """Verify correctness of offline heuristic metric scores calculations."""
    samples = generate_100_evaluation_samples()[:5]  # Subsample for speed
    evaluator = RagasEvaluator()
    results = evaluator.evaluate_offline(samples)

    assert "timestamp" in results
    assert "aggregated" in results
    assert "results" in results
    assert results["mode"] == "offline_heuristics"

    agg = results["aggregated"]
    assert 0.0 <= agg["faithfulness"] <= 1.0
    assert 0.0 <= agg["context_recall"] <= 1.0
    assert 0.0 <= agg["context_precision"] <= 1.0
    assert 0.0 <= agg["answer_relevance"] <= 1.0

    for item in results["results"]:
        m = item["metrics"]
        assert 0.0 <= m["faithfulness"] <= 1.0
        assert 0.0 <= m["context_recall"] <= 1.0
        assert 0.0 <= m["context_precision"] <= 1.0
        assert 0.0 <= m["answer_relevance"] <= 1.0


def test_get_evaluation_results():
    """Verify retrieval of aggregated results from API endpoint."""
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.get("/api/v1/evaluation/results")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "aggregated" in data
    assert data["results_count"] == 100
    assert len(data["results"]) == 100


def test_get_evaluation_report_html():
    """Verify HTML report rendering from API endpoint."""
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.get("/api/v1/evaluation/report")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "RAGAS Evaluation Audit Report" in response.text
    assert "Detailed Case Evaluations" in response.text


@patch("backend.app.api.v1.evaluation.bg_run_evaluation")
def test_trigger_evaluation_run(mock_bg_run):
    """Verify background evaluation run scheduling."""
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.post("/api/v1/evaluation/run?force_offline=true")
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "queued"
    assert "scheduled" in data["message"]
