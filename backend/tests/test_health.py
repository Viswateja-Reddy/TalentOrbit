"""Automated tests for TalentOrbit Phase 1 API endpoints and configuration."""

from fastapi.testclient import TestClient

from core.config import Settings, settings
from main import app

client = TestClient(app)


def test_app_starts_successfully():
    """FastAPI application instance should be created with expected metadata."""
    assert app.title == "TalentOrbit API"
    assert app.version == "1.0.0"
    assert app.description == "AI-Powered Personalized Growth and Career Intelligence Platform"


def test_root_returns_200_and_expected_structure():
    """GET / should return HTTP 200 and expected welcome JSON."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to TalentOrbit API",
        "version": "1.0.0",
    }


def test_health_returns_200_and_exact_values():
    """GET /health should return HTTP 200 and exact health payload."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "TalentOrbit Backend",
        "version": "1.0.0",
    }


def test_docs_accessible():
    """Swagger UI documentation endpoint should return HTTP 200."""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")


def test_openapi_json_accessible():
    """OpenAPI schema endpoint should return HTTP 200 and valid JSON."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "TalentOrbit API"
    assert schema["info"]["version"] == "1.0.0"
    assert "/health" in schema["paths"]


def test_invalid_route_returns_404():
    """Unknown routes should return HTTP 404."""
    response = client.get("/does-not-exist")
    assert response.status_code == 404


def test_cors_allows_configured_frontend_origins():
    """Allowed local frontend origins should receive matching CORS headers."""
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        response = client.get("/health", headers={"Origin": origin})
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == origin


def test_cors_blocks_unauthorized_origins():
    """Unauthorized origins should not receive permissive CORS headers."""
    response = client.get("/health", headers={"Origin": "https://malicious.example.com"})
    assert response.status_code == 200
    allow_origin = response.headers.get("access-control-allow-origin")
    assert allow_origin is None


def test_environment_settings_load_correctly():
    """Environment settings should load expected development values."""
    assert settings.APP_NAME == "TalentOrbit"
    assert settings.APP_VERSION == "1.0.0"
    assert settings.ENVIRONMENT == "development"
    assert settings.HOST == "127.0.0.1"
    assert settings.PORT == 8000
    assert "http://localhost:5173" in settings.CORS_ORIGINS
    assert "http://127.0.0.1:5173" in settings.CORS_ORIGINS


def test_cors_origins_parser_supports_comma_separated_string():
    """Settings validator should handle comma-separated CORS_ORIGINS."""
    parsed = Settings.parse_cors_origins("http://localhost:5173, http://127.0.0.1:5173")
    assert parsed == ["http://localhost:5173", "http://127.0.0.1:5173"]
