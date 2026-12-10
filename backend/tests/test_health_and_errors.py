import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.database import reset_db_engine
from app.core.logging import redact_mapping, sanitize_message
from app.main import create_app


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "rankup-api"
    assert "timestamp" in data


def test_health_db_without_database_url_returns_safe_503(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    reset_db_engine()
    app = create_app()
    client = TestClient(app)

    response = client.get("/api/v1/health/db")
    assert response.status_code == 503
    body = response.json()
    assert set(body.keys()) == {"error"}
    assert set(body["error"].keys()) == {"code", "message", "details"}
    assert body["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert body["error"]["details"] is None
    assert "postgres" not in body["error"]["message"].lower()


@pytest.mark.skipif(
    not os.getenv("DATABASE_URL"),
    reason="DATABASE_URL is not configured; skipping live database health check.",
)
def test_health_db_with_configured_database(client: TestClient) -> None:
    response = client.get("/api/v1/health/db")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_http_404_error_shape(client: TestClient) -> None:
    response = client.get("/api/v1/nonexistent-endpoint")
    assert response.status_code == 404
    body = response.json()
    assert set(body.keys()) == {"error"}
    assert set(body["error"].keys()) == {"code", "message", "details"}
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"


def test_validation_422_error_shape(client: TestClient) -> None:
    class SamplePayload(BaseModel):
        count: int

    app: FastAPI = client.app  # type: ignore[assignment]

    @app.post("/api/v1/_test-validation")
    def _validate(payload: SamplePayload) -> dict[str, int]:
        return {"count": payload.count}

    response = client.post("/api/v1/_test-validation", json={"count": "not-an-int"})
    assert response.status_code == 422
    body = response.json()
    assert set(body.keys()) == {"error"}
    assert set(body["error"].keys()) == {"code", "message", "details"}
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(body["error"]["details"], list)


def test_unexpected_500_error_shape_hides_internals(client: TestClient) -> None:
    app: FastAPI = client.app  # type: ignore[assignment]

    @app.get("/api/v1/_test-crash")
    def _crash() -> None:
        raise RuntimeError("postgresql://user:supersecret@db.internal:5432/rankup")

    response = client.get("/api/v1/_test-crash")
    assert response.status_code == 500
    body = response.json()
    assert body == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred.",
            "details": None,
        }
    }


def test_cors_allows_configured_origin_and_blocks_disallowed_origin(
    client: TestClient,
) -> None:
    allowed = client.get(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173"},
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    disallowed = client.get(
        "/api/v1/health",
        headers={"Origin": "https://evil.example.com"},
    )
    assert disallowed.status_code == 200
    assert "access-control-allow-origin" not in disallowed.headers


def test_config_fails_fast_when_jwt_secret_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(Exception):
        Settings(_env_file=None)


def test_config_rejects_wildcard_cors() -> None:
    with pytest.raises(ValueError):
        Settings(_env_file=None, JWT_SECRET="valid-secret", FRONTEND_ORIGIN="*")


def test_logging_redacts_secrets_and_dsns() -> None:
    sanitized = sanitize_message(
        "Failed connecting to postgresql+psycopg://admin:MySecretPass@db.supabase.co:5432/postgres"
    )
    assert "MySecretPass" not in sanitized
    assert "***:***@" in sanitized

    redacted = redact_mapping({"authorization": "Bearer abc", "path": "/api/v1/health"})
    assert redacted["authorization"] == "***REDACTED***"
    assert redacted["path"] == "/api/v1/health"
