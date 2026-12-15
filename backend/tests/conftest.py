import asyncio
import os
import re
from typing import Any
from urllib.parse import unquote, urlparse

# Ensure test environment variables exist before importing app modules
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("JWT_SECRET", "test-only-jwt-secret-placeholder-not-for-prod")
os.environ.setdefault("FRONTEND_ORIGIN", "http://localhost:5173")

import httpx
import pytest
from fastapi import FastAPI

from app.core.config import get_settings
from app.core.database import reset_db_engine
from app.core.logging import sanitize_message
from app.core.rate_limit import reset_rate_limiter
from app.main import create_app

_CONNINFO_PASSWORD_RE = re.compile(r"(password\s*=\s*)([^\s'\",}]+)")
_DICT_PASSWORD_RE = re.compile(r"(['\"]password['\"]\s*:\s*['\"])([^'\"]+)(['\"])")


def _collect_db_secrets() -> list[str]:
    """Collect configured DB URLs and passwords to scrub from pytest tracebacks."""
    secrets: list[str] = []
    candidates: list[str] = []
    for env_key in ("DATABASE_URL", "DIRECT_DATABASE_URL", "TEST_DATABASE_URL"):
        val = os.environ.get(env_key, "").strip()
        if val:
            candidates.append(val)
    try:
        settings = get_settings()
        for getter in (
            settings.get_database_url,
            settings.get_direct_or_database_url,
            settings.get_test_database_url,
        ):
            val = getter()
            if val:
                candidates.append(val)
    except Exception:
        pass

    for raw in candidates:
        secrets.append(raw)
        parsed = urlparse(raw)
        if parsed.password:
            secrets.append(parsed.password)
            decoded = unquote(parsed.password)
            if decoded:
                secrets.append(decoded)
    return sorted({s for s in secrets if len(s) >= 3}, key=len, reverse=True)


def _scrub_db_secrets(text: str) -> str:
    cleaned = sanitize_message(text)
    cleaned = _CONNINFO_PASSWORD_RE.sub(r"\1***", cleaned)
    cleaned = _DICT_PASSWORD_RE.sub(r"\1***\3", cleaned)
    for secret in _collect_db_secrets():
        if secret in cleaned:
            cleaned = cleaned.replace(secret, "***")
    return cleaned


def _scrub_reprtraceback(tb: Any) -> None:
    for entry in getattr(tb, "reprentries", ()):
        if getattr(entry, "lines", None):
            entry.lines = [_scrub_db_secrets(line) for line in entry.lines]
        reprlocals = getattr(entry, "reprlocals", None)
        if reprlocals and getattr(reprlocals, "lines", None):
            reprlocals.lines = [_scrub_db_secrets(line) for line in reprlocals.lines]
        reprfuncargs = getattr(entry, "reprfuncargs", None)
        if reprfuncargs and getattr(reprfuncargs, "args", None):
            reprfuncargs.args = [
                (name, _scrub_db_secrets(value) if isinstance(value, str) else value)
                for name, value in reprfuncargs.args
            ]


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]):  # type: ignore[no-untyped-def]
    outcome = yield
    report = outcome.get_result()
    longrepr = getattr(report, "longrepr", None)
    if longrepr is None:
        return
    if isinstance(longrepr, str):
        report.longrepr = _scrub_db_secrets(longrepr)
        return
    if getattr(longrepr, "reprcrash", None) and getattr(longrepr.reprcrash, "message", None):
        longrepr.reprcrash.message = _scrub_db_secrets(longrepr.reprcrash.message)
    if getattr(longrepr, "reprtraceback", None):
        _scrub_reprtraceback(longrepr.reprtraceback)
    for tb, _fileloc, _descr in getattr(longrepr, "chain", ()):
        _scrub_reprtraceback(tb)


class SyncASGITestClient:
    """Synchronous wrapper over httpx.AsyncClient + ASGITransport (avoids TestClient deprecation)."""

    def __init__(self, app: FastAPI) -> None:
        self.app = app
        self.cookies = httpx.Cookies()

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async def _send() -> httpx.Response:
            transport = httpx.ASGITransport(app=self.app, raise_app_exceptions=False)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://testserver",
                cookies=self.cookies,
            ) as async_client:
                resp = await async_client.request(method, url, **kwargs)
                self.cookies = async_client.cookies
                return resp

        return asyncio.run(_send())

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture()
def client() -> SyncASGITestClient:
    get_settings.cache_clear()
    reset_db_engine()
    reset_rate_limiter()
    app = create_app()
    return SyncASGITestClient(app)
