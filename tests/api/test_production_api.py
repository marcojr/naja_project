"""
API smoke tests for NAJA Production API (Phase 6).

These tests exercise FastAPI startup, /health, and /generate-summary endpoints
using the in-process TestClient. They validate the full request path including
RAG initialization and LLM mock generation.
"""

from fastapi.testclient import TestClient

from src.api.naja_production_api import app


def test_health_endpoint():
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in {"healthy", "unhealthy"}
        assert data["version"].startswith("6.")
        assert "system_status" in data


def test_generate_summary_endpoint():
    payload = {
        "data_context": (
            "Q4 2024 Highlights: Revenue $18.7M (+25% YoY), EBITDA $4.1M, "
            "Cash Flow $3.5M, 3,200 active customers, churn 3.8%."
        ),
        "focus_areas": ["financial_performance", "customer_metrics"],
        "summary_type": "comprehensive",
        "target_audience": "executives",
        "include_recommendations": True,
        "max_length": 300,
    }

    with TestClient(app) as client:
        resp = client.post("/generate-summary", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        # Basic shape checks
        assert "summary" in data and isinstance(data["summary"], str)
        assert "metadata" in data and isinstance(data["metadata"], dict)
        assert "context_summary" in data
        assert "retrieved_sources" in data and isinstance(data["retrieved_sources"], list)
        assert "request_id" in data
        # Sanity on metadata
        meta = data["metadata"]
        assert meta.get("summary_type") == payload["summary_type"]
        assert meta.get("target_audience") == payload["target_audience"]
        assert isinstance(meta.get("word_count"), int)
