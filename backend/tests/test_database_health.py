"""Tests for GET /health/db endpoint."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_database_health_returns_200_when_connected():
    with patch(
        "routers.database.check_database_connection",
        new=AsyncMock(return_value=(True, "sqlite")),
    ):
        response = client.get("/health/db")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "connected",
        "database_type": "sqlite",
    }


def test_database_health_returns_503_when_disconnected_without_leaking_secrets():
    with patch(
        "routers.database.check_database_connection",
        new=AsyncMock(return_value=(False, "postgresql")),
    ):
        response = client.get("/health/db")

    assert response.status_code == 503
    body = response.json()
    assert body == {
        "status": "unhealthy",
        "database": "disconnected",
    }
    raw_text = response.text.lower()
    assert "password" not in raw_text
    assert "sqlite" not in raw_text
    assert "storage" not in raw_text
    assert "traceback" not in raw_text


def test_database_health_endpoint_is_in_openapi():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "/health/db" in schema["paths"]
