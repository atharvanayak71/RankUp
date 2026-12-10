import os

# Ensure test environment variables exist before importing app modules
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("JWT_SECRET", "test-only-jwt-secret-placeholder-not-for-prod")
os.environ.setdefault("FRONTEND_ORIGIN", "http://localhost:5173")

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import reset_db_engine
from app.main import create_app


@pytest.fixture()
def client() -> TestClient:
    get_settings.cache_clear()
    reset_db_engine()
    app = create_app()
    return TestClient(app, raise_server_exceptions=False)
