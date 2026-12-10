import asyncio
import os
from typing import Any

# Ensure test environment variables exist before importing app modules
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("JWT_SECRET", "test-only-jwt-secret-placeholder-not-for-prod")
os.environ.setdefault("FRONTEND_ORIGIN", "http://localhost:5173")

import httpx
import pytest
from fastapi import FastAPI

from app.core.config import get_settings
from app.core.database import reset_db_engine
from app.main import create_app


class SyncASGITestClient:
    """Synchronous wrapper over httpx.AsyncClient + ASGITransport (avoids TestClient deprecation)."""

    def __init__(self, app: FastAPI) -> None:
        self.app = app

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async def _send() -> httpx.Response:
            transport = httpx.ASGITransport(app=self.app, raise_app_exceptions=False)
            async with httpx.AsyncClient(
                transport=transport, base_url="http://testserver"
            ) as async_client:
                return await async_client.request(method, url, **kwargs)

        return asyncio.run(_send())

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)


@pytest.fixture()
def client() -> SyncASGITestClient:
    get_settings.cache_clear()
    reset_db_engine()
    app = create_app()
    return SyncASGITestClient(app)
