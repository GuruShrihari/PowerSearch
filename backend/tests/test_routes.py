"""Tests for the consolidated FastAPI routes."""

from pathlib import Path

import pytest
from starlette.testclient import TestClient

from powersearch.server import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_dashboard_stats(client: TestClient) -> None:
    response = client.get("/api/dashboard/stats")

    assert response.status_code == 200
    data = response.json()
    assert data["indexed_files"] == 0
    assert data["indexed_folders"] == 0
    assert data["recent_searches"] == []
    assert "database_size_bytes" in data
    assert "database_size" in data
    assert "last_index_time" in data


def test_settings(client: TestClient) -> None:
    response = client.get("/api/settings")

    assert response.status_code == 200
    data = response.json()
    assert data["embedding_model"] == "all-MiniLM-L6-v2"
    assert data["theme"] == "dark"
    assert data["batch_size"] == 32
    assert data["max_chars"] == 4000
    assert data["indexed_folders"] == []
    assert "storage_location" in data
