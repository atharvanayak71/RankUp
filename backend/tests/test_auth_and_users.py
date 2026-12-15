"""End-to-end authentication, user account, RBAC, CSRF, and rate-limit tests.

Runs ONLY against TEST_DATABASE_URL (isolated test database).
Never uses or modifies DATABASE_URL or DIRECT_DATABASE_URL.
"""

from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from uuid import UUID, uuid4

from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher, Type
import jwt
import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import create_psycopg_engine, normalize_psycopg_url, reset_db_engine
from app.core.rate_limit import reset_rate_limiter
from app.main import create_app
from app.models.identity import AuditLog, RefreshToken, User, UserSetting
from app.models.progress import UserStat
from app.services.admin.service import promote_user_to_admin
from app.services.auth.tokens import JWT_ALGORITHM, REFRESH_COOKIE_NAME
from tests.conftest import SyncASGITestClient
from tests.test_db_schema_and_constraints import MaskedDatabaseUrl

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_JWT_SECRET = "rankup-test-jwt-secret-at-least-32-chars-long-0001"
CSRF_HEADERS = {"X-Requested-With": "rankup"}


def _get_isolated_test_url() -> MaskedDatabaseUrl:
    get_settings.cache_clear()
    settings = get_settings()
    raw_test = settings.get_test_database_url()
    if not raw_test:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping auth DB tests.")

    masked = MaskedDatabaseUrl(raw_test)
    for name, other in (
        ("DATABASE_URL", settings.get_database_url()),
        ("DIRECT_DATABASE_URL", settings.get_direct_or_database_url()),
    ):
        if other and normalize_psycopg_url(other) == normalize_psycopg_url(
            masked.get_secret_value()
        ):
            raise RuntimeError(
                f"SAFETY ABORT: TEST_DATABASE_URL matches {name}."
            )
    return masked


@pytest.fixture(scope="module")
def auth_test_db() -> Generator[MaskedDatabaseUrl, None, None]:
    masked_url = _get_isolated_test_url()
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", normalize_psycopg_url(masked_url.get_secret_value()))
    command.upgrade(cfg, "head")
    yield masked_url


@pytest.fixture()
def auth_env(
    auth_test_db: MaskedDatabaseUrl,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[MaskedDatabaseUrl, None, None]:
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("DATABASE_URL", auth_test_db.get_secret_value())
    monkeypatch.setenv("DIRECT_DATABASE_URL", "")
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://localhost:5173")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("COOKIE_SAMESITE", "lax")
    monkeypatch.setenv("REGISTRATION_ENABLED", "true")
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "false")
    monkeypatch.setenv("RATE_LIMIT_REGISTER_PER_HOUR", "1000")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_IP_PER_15M", "1000")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_IDENTIFIER_PER_15M", "1000")
    monkeypatch.setenv("RATE_LIMIT_REFRESH_PER_HOUR", "1000")
    monkeypatch.setenv("RATE_LIMIT_CHANGE_PASSWORD_PER_HOUR", "1000")
    monkeypatch.setenv("RATE_LIMIT_DELETE_ACCOUNT_PER_HOUR", "1000")

    get_settings.cache_clear()
    reset_db_engine()
    reset_rate_limiter()

    engine = create_psycopg_engine(auth_test_db.get_secret_value(), use_null_pool=True)
    try:
        yield auth_test_db
    finally:
        reset_db_engine()
        with Session(engine) as session:
            session.execute(delete(AuditLog))
            session.execute(delete(RefreshToken))
            session.execute(delete(User))
            session.commit()
        engine.dispose()


@pytest.fixture()
def auth_client(auth_env: MaskedDatabaseUrl) -> SyncASGITestClient:
    return SyncASGITestClient(create_app())


def _register_sample_user(
    client: SyncASGITestClient,
    *,
    username: str | None = None,
    email: str | None = None,
    password: str = "correct-horse-battery-staple",
):
    uname = username or f"u_{uuid4().hex[:10]}"
    mail = email or f"{uname}@example.com"
    resp = client.post(
        "/api/v1/auth/register",
        json={"username": uname, "email": mail, "password": password},
    )
    return resp, uname, mail, password


def test_register_success_and_atomic_defaults(
    auth_client: SyncASGITestClient,
    auth_env: MaskedDatabaseUrl,
) -> None:
    resp, uname, mail, _ = _register_sample_user(auth_client, email="Alice.Dev@Example.com")
    assert resp.status_code == 201
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    assert body["access_token"]
    assert body["user"]["username"] == uname
    assert body["user"]["email"] == "Alice.Dev@Example.com"
    assert body["user"]["role"] == "user"
    assert body["user"]["is_email_verified"] is False
    assert "password_hash" not in body["user"]
    assert "refresh_token" not in body

    cookie_header = resp.headers.get("set-cookie", "")
    assert f"{REFRESH_COOKIE_NAME}=" in cookie_header
    assert "HttpOnly" in cookie_header
    assert "Path=/api/v1/auth" in cookie_header

    user_id = UUID(body["user"]["id"])
    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            user = session.get(User, user_id)
            settings_row = session.get(UserSetting, user_id)
            stats_row = session.get(UserStat, user_id)
            assert user is not None
            assert user.password_hash.startswith("$argon2id$")
            assert settings_row is not None
            assert stats_row is not None
    finally:
        engine.dispose()


def test_register_validation_conflicts_reserved_and_kill_switch(
    auth_client: SyncASGITestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    resp, uname, mail, _ = _register_sample_user(
        auth_client, username="CaseUser_1", email="CaseEmail@Example.com"
    )
    assert resp.status_code == 201

    # Duplicate username (different case) -> 409
    dup_user = auth_client.post(
        "/api/v1/auth/register",
        json={
            "username": uname.lower(),
            "email": f"other_{uuid4().hex[:6]}@example.com",
            "password": "correct-horse-battery-staple",
        },
    )
    assert dup_user.status_code == 409
    assert dup_user.json()["error"]["code"] == "CONFLICT_USERNAME"

    # Duplicate email (different case) -> 409
    dup_email = auth_client.post(
        "/api/v1/auth/register",
        json={
            "username": f"other_{uuid4().hex[:6]}",
            "email": mail.lower(),
            "password": "correct-horse-battery-staple",
        },
    )
    assert dup_email.status_code == 409
    assert dup_email.json()["error"]["code"] == "CONFLICT_EMAIL"

    # Short, common, username-containing, email-local-containing passwords -> 422
    for bad_pw in (
        "short1234",
        "password123",
        "my_caseuser_2_pass",
        "my_caseemail2_secret",
    ):
        r = auth_client.post(
            "/api/v1/auth/register",
            json={
                "username": "CaseUser_2",
                "email": "CaseEmail2@Example.com",
                "password": bad_pw,
            },
        )
        assert r.status_code == 422

    # Extra field role=admin -> 422
    extra = auth_client.post(
        "/api/v1/auth/register",
        json={
            "username": f"extra_{uuid4().hex[:6]}",
            "email": f"extra_{uuid4().hex[:6]}@example.com",
            "password": "correct-horse-battery-staple",
            "role": "admin",
        },
    )
    assert extra.status_code == 422

    # Reserved usernames -> 422
    for reserved in ("admin", "Root", "rankup", "deleted_abc12345"):
        r = auth_client.post(
            "/api/v1/auth/register",
            json={
                "username": reserved,
                "email": f"{uuid4().hex[:8]}@example.com",
                "password": "correct-horse-battery-staple",
            },
        )
        assert r.status_code == 422

    # Kill switch -> 403 REGISTRATION_DISABLED
    monkeypatch.setenv("REGISTRATION_ENABLED", "false")
    get_settings.cache_clear()
    disabled = auth_client.post(
        "/api/v1/auth/register",
        json={
            "username": f"new_{uuid4().hex[:8]}",
            "email": f"new_{uuid4().hex[:8]}@example.com",
            "password": "correct-horse-battery-staple",
        },
    )
    assert disabled.status_code == 403
    assert disabled.json()["error"]["code"] == "REGISTRATION_DISABLED"


def test_register_concurrency_same_username(auth_env: MaskedDatabaseUrl) -> None:
    app = create_app()
    shared_username = f"conc_{uuid4().hex[:8]}"

    def _do_register(idx: int) -> int:
        c = SyncASGITestClient(app)
        resp = c.post(
            "/api/v1/auth/register",
            json={
                "username": shared_username,
                "email": f"conc_{idx}_{uuid4().hex[:6]}@example.com",
                "password": "correct-horse-battery-staple",
            },
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(_do_register, (1, 2)))

    assert statuses == [201, 409]


def test_login_modes_cookie_attributes_generic_errors_and_rehash(
    auth_client: SyncASGITestClient,
    auth_env: MaskedDatabaseUrl,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reg, uname, mail, pw = _register_sample_user(auth_client)
    assert reg.status_code == 201
    user_id = UUID(reg.json()["user"]["id"])

    # Login by username (different case)
    by_user = auth_client.post(
        "/api/v1/auth/login",
        json={"identifier": uname.upper(), "password": pw},
    )
    assert by_user.status_code == 200
    assert by_user.json()["access_token"]

    # Login by email (different case)
    by_email = auth_client.post(
        "/api/v1/auth/login",
        json={"identifier": mail.upper(), "password": pw},
    )
    assert by_email.status_code == 200

    # Wrong password vs unknown user return identical status, code, and message
    wrong_pw = auth_client.post(
        "/api/v1/auth/login",
        json={"identifier": uname, "password": "wrong-password-123"},
    )
    unknown_user = auth_client.post(
        "/api/v1/auth/login",
        json={"identifier": "nonexistent_user_999", "password": "wrong-password-123"},
    )
    assert wrong_pw.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_pw.json() == unknown_user.json()
    assert wrong_pw.json()["error"]["code"] == "INVALID_CREDENTIALS"

    # Cookie attributes check with Secure=true and SameSite=none
    monkeypatch.setenv("COOKIE_SECURE", "true")
    monkeypatch.setenv("COOKIE_SAMESITE", "none")
    get_settings.cache_clear()
    prod_cookie_resp = auth_client.post(
        "/api/v1/auth/login",
        json={"identifier": uname, "password": pw},
    )
    assert prod_cookie_resp.status_code == 200
    set_cookie = prod_cookie_resp.headers.get("set-cookie", "")
    assert "HttpOnly" in set_cookie
    assert "Secure" in set_cookie
    assert "SameSite=none" in set_cookie or "SameSite=None" in set_cookie
    assert "Path=/api/v1/auth" in set_cookie

    # Reset cookie settings for remaining checks
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("COOKIE_SAMESITE", "lax")
    get_settings.cache_clear()

    # Hash upgrade path via check_needs_rehash (simulate older weaker Argon2id parameters)
    weak_hasher = PasswordHasher(
        time_cost=1, memory_cost=19456, parallelism=1, hash_len=32, salt_len=16, type=Type.ID
    )
    old_hash = weak_hasher.hash(pw)
    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            user = session.get(User, user_id)
            assert user is not None
            user.password_hash = old_hash
            session.commit()

        rehash_login = auth_client.post(
            "/api/v1/auth/login",
            json={"identifier": uname, "password": pw},
        )
        assert rehash_login.status_code == 200

        with Session(engine) as session:
            user = session.get(User, user_id)
            assert user is not None
            assert user.password_hash != old_hash
            assert "m=65536,t=3,p=1" in user.password_hash
            assert user.last_login_at is not None

            # Inactive user cannot log in (identical error)
            user.is_active = False
            session.commit()

        inactive_login = auth_client.post(
            "/api/v1/auth/login",
            json={"identifier": uname, "password": pw},
        )
        assert inactive_login.status_code == 401
        assert inactive_login.json() == wrong_pw.json()

        with Session(engine) as session:
            user = session.get(User, user_id)
            assert user is not None
            user.is_active = True
            user.deleted_at = datetime.now(timezone.utc)
            session.commit()

        deleted_login = auth_client.post(
            "/api/v1/auth/login",
            json={"identifier": uname, "password": pw},
        )
        assert deleted_login.status_code == 401
        assert deleted_login.json() == wrong_pw.json()
    finally:
        engine.dispose()


def test_access_token_validation_and_role_claim_ignored(
    auth_client: SyncASGITestClient,
    auth_env: MaskedDatabaseUrl,
) -> None:
    reg, _, _, _ = _register_sample_user(auth_client)
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    now = datetime.now(timezone.utc)

    # Expired token -> 401
    expired = jwt.encode(
        {
            "sub": user_id,
            "iat": int((now - timedelta(minutes=20)).timestamp()),
            "exp": int((now - timedelta(minutes=5)).timestamp()),
            "jti": str(uuid4()),
            "typ": "access",
        },
        TEST_JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert auth_client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # Tampered token -> 401
    valid_token = reg.json()["access_token"]
    tampered = valid_token[:-3] + ("AAA" if not valid_token.endswith("AAA") else "BBB")
    assert auth_client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401

    # alg=none -> 401
    alg_none = jwt.encode(
        {
            "sub": user_id,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "jti": str(uuid4()),
            "typ": "access",
        },
        key=None,
        algorithm="none",
    )
    assert auth_client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {alg_none}"}).status_code == 401

    # Wrong typ -> 401
    wrong_typ = jwt.encode(
        {
            "sub": user_id,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "jti": str(uuid4()),
            "typ": "refresh",
        },
        TEST_JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    assert auth_client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {wrong_typ}"}).status_code == 401

    # Role claim inside token is ignored (DB role='user' still gets 403 on /admin/ping)
    forged_role = jwt.encode(
        {
            "sub": user_id,
            "role": "admin",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "jti": str(uuid4()),
            "typ": "access",
        },
        TEST_JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    admin_resp = auth_client.get(
        "/api/v1/admin/ping",
        headers={"Authorization": f"Bearer {forged_role}"},
    )
    assert admin_resp.status_code == 403

    # Token of a deactivated user -> 401
    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            user = session.get(User, UUID(user_id))
            assert user is not None
            user.is_active = False
            session.commit()

        assert (
            auth_client.get(
                "/api/v1/users/me",
                headers={"Authorization": f"Bearer {valid_token}"},
            ).status_code
            == 401
        )
    finally:
        engine.dispose()


def test_refresh_rotation_reuse_detection_csrf_and_concurrency(
    auth_client: SyncASGITestClient,
    auth_env: MaskedDatabaseUrl,
) -> None:
    reg, _, _, _ = _register_sample_user(auth_client)
    assert reg.status_code == 201
    user_id = UUID(reg.json()["user"]["id"])
    old_cookie = auth_client.cookies.get(REFRESH_COOKIE_NAME)
    assert old_cookie

    # Missing X-Requested-With -> 403
    no_csrf = auth_client.post("/api/v1/auth/refresh")
    assert no_csrf.status_code == 403

    # Wrong Origin -> 403
    bad_origin = auth_client.post(
        "/api/v1/auth/refresh",
        headers={**CSRF_HEADERS, "Origin": "https://evil.example.com"},
    )
    assert bad_origin.status_code == 403

    # Valid refresh rotation -> 200, new cookie, old token revoked with replaced_by_id
    r1 = auth_client.post(
        "/api/v1/auth/refresh",
        headers={**CSRF_HEADERS, "Origin": "http://localhost:5173"},
    )
    assert r1.status_code == 200
    assert r1.json()["access_token"]
    new_cookie = auth_client.cookies.get(REFRESH_COOKIE_NAME)
    assert new_cookie and new_cookie != old_cookie

    # Reuse old cookie -> 401 AND revokes entire family + writes audit_logs
    reuse_client = SyncASGITestClient(auth_client.app)
    reuse_client.cookies.set(REFRESH_COOKIE_NAME, old_cookie, path="/api/v1/auth")
    reused = reuse_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert reused.status_code == 401

    # Now the newest valid cookie from the same family must ALSO fail
    after_reuse = auth_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert after_reuse.status_code == 401

    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            audit_rows = session.execute(
                select(AuditLog).where(
                    AuditLog.actor_user_id == user_id,
                    AuditLog.action == "token.reuse_detected",
                )
            ).scalars().all()
            assert len(audit_rows) >= 1
            assert "token" not in str(audit_rows[0].details).lower() or "token_id" in audit_rows[0].details

            # Expired refresh token -> 401
            tokens = session.execute(
                select(RefreshToken).where(RefreshToken.user_id == user_id)
            ).scalars().all()
            assert all(t.revoked_at is not None for t in tokens)
            assert any(t.replaced_by_id is not None for t in tokens)
    finally:
        engine.dispose()

    # Login fresh to test expired token and concurrent refresh
    login_client = SyncASGITestClient(auth_client.app)
    _, uname, _, pw = _register_sample_user(login_client)
    fresh_cookie = login_client.cookies.get(REFRESH_COOKIE_NAME)
    assert fresh_cookie

    # Concurrent refreshes of the exact same token -> exactly one 200 and one 401
    def _do_refresh(_idx: int) -> int:
        c = SyncASGITestClient(auth_client.app)
        c.cookies.set(REFRESH_COOKIE_NAME, fresh_cookie, path="/api/v1/auth")
        return c.post("/api/v1/auth/refresh", headers=CSRF_HEADERS).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(_do_refresh, (1, 2)))
    assert statuses == [200, 401]

    # Expired token test
    exp_client = SyncASGITestClient(auth_client.app)
    exp_login = exp_client.post("/api/v1/auth/login", json={"identifier": uname, "password": pw})
    assert exp_login.status_code == 200
    exp_cookie = exp_client.cookies.get(REFRESH_COOKIE_NAME)
    assert exp_cookie

    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            latest_token = session.execute(
                select(RefreshToken)
                .where(RefreshToken.revoked_at.is_(None))
                .order_by(RefreshToken.created_at.desc())
            ).scalars().first()
            assert latest_token is not None
            latest_token.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            session.commit()
    finally:
        engine.dispose()

    assert exp_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS).status_code == 401


def test_logout_and_change_password(
    auth_client: SyncASGITestClient,
    auth_env: MaskedDatabaseUrl,
) -> None:
    reg, uname, _, pw = _register_sample_user(auth_client)
    assert reg.status_code == 201
    saved_cookie = auth_client.cookies.get(REFRESH_COOKIE_NAME)
    assert saved_cookie

    # Logout without CSRF header -> 403
    assert auth_client.post("/api/v1/auth/logout").status_code == 403

    # Valid logout -> 204, clears cookie, idempotent
    lo1 = auth_client.post("/api/v1/auth/logout", headers=CSRF_HEADERS)
    assert lo1.status_code == 204
    assert "Max-Age=0" in lo1.headers.get("set-cookie", "") or f"{REFRESH_COOKIE_NAME}=\"\"" in lo1.headers.get("set-cookie", "")
    lo2 = auth_client.post("/api/v1/auth/logout", headers=CSRF_HEADERS)
    assert lo2.status_code == 204

    # Old cookie now fails refresh
    replay = SyncASGITestClient(auth_client.app)
    replay.cookies.set(REFRESH_COOKIE_NAME, saved_cookie, path="/api/v1/auth")
    assert replay.post("/api/v1/auth/refresh", headers=CSRF_HEADERS).status_code == 401

    # Login again for change-password
    login_resp = auth_client.post("/api/v1/auth/login", json={"identifier": uname, "password": pw})
    assert login_resp.status_code == 200
    access_token = login_resp.json()["access_token"]
    cookie_before_cp = auth_client.cookies.get(REFRESH_COOKIE_NAME)
    assert cookie_before_cp

    # Wrong current password -> 401
    bad_cp = auth_client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"current_password": "wrong-current-password", "new_password": "brand-new-strong-password"},
    )
    assert bad_cp.status_code == 401

    # Valid change-password -> 204, revokes all refresh tokens, writes audit log
    new_pw = "brand-new-strong-password-2026"
    ok_cp = auth_client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"current_password": pw, "new_password": new_pw},
    )
    assert ok_cp.status_code == 204

    # Refresh token issued before change-password is revoked
    replay2 = SyncASGITestClient(auth_client.app)
    replay2.cookies.set(REFRESH_COOKIE_NAME, cookie_before_cp, path="/api/v1/auth")
    assert replay2.post("/api/v1/auth/refresh", headers=CSRF_HEADERS).status_code == 401

    # Old password fails, new password succeeds
    assert auth_client.post("/api/v1/auth/login", json={"identifier": uname, "password": pw}).status_code == 401
    assert auth_client.post("/api/v1/auth/login", json={"identifier": uname, "password": new_pw}).status_code == 200

    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            audit_rows = session.execute(
                select(AuditLog).where(AuditLog.action == "password.changed")
            ).scalars().all()
            assert len(audit_rows) == 1
    finally:
        engine.dispose()


def test_users_me_patch_delete_and_public_profile(
    auth_client: SyncASGITestClient,
    auth_env: MaskedDatabaseUrl,
) -> None:
    reg, uname, mail, pw = _register_sample_user(auth_client)
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {token}"}

    # GET /users/me
    me = auth_client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["username"] == uname
    assert me_body["email"] == mail
    assert me_body["timezone"] == "UTC"
    assert me_body["settings"] == {"theme": "system", "notification_preferences": {}}
    assert "password_hash" not in me_body

    # PATCH /users/me valid
    patched = auth_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={
            "avatar_url": "https://cdn.example.com/avatar.png",
            "timezone": "Asia/Kolkata",
            "theme": "dark",
            "notification_preferences": {"contest_reminders": True, "weekly_digest": False},
        },
    )
    assert patched.status_code == 200
    assert patched.json()["avatar_url"] == "https://cdn.example.com/avatar.png"
    assert patched.json()["timezone"] == "Asia/Kolkata"
    assert patched.json()["settings"] == {
        "theme": "dark",
        "notification_preferences": {"contest_reminders": True, "weekly_digest": False},
    }

    # PATCH /users/me invalid payloads -> 422
    for invalid_payload in (
        {"timezone": "Mars/Olympus"},
        {"theme": "neon"},
        {"role": "admin"},
        {"avatar_url": "javascript:alert(1)"},
        {"avatar_url": "http://insecure.example.com/a.png"},
        {"notification_preferences": {"flag": 1}},
        {"notification_preferences": {f"k{i}": True for i in range(21)}},
    ):
        r = auth_client.patch("/api/v1/users/me", headers=headers, json=invalid_payload)
        assert r.status_code == 422, f"Expected 422 for {invalid_payload}, got {r.status_code}"

    # Public profile GET /users/{user_id} hides private fields
    pub = auth_client.get(f"/api/v1/users/{user_id}")
    assert pub.status_code == 200
    pub_body = pub.json()
    assert set(pub_body.keys()) == {
        "id",
        "username",
        "avatar_url",
        "created_at",
        "rating",
        "problems_solved",
        "practice_points",
        "current_streak",
    }
    assert "email" not in pub_body
    assert "role" not in pub_body

    # DELETE /users/me wrong password -> 401
    bad_del = auth_client.delete("/api/v1/users/me", headers=headers, json={"password": "wrong-pw"})
    assert bad_del.status_code == 401

    # DELETE /users/me valid -> 204, anonymizes, revokes tokens, frees username/email
    saved_cookie = auth_client.cookies.get(REFRESH_COOKIE_NAME)
    ok_del = auth_client.delete("/api/v1/users/me", headers=headers, json={"password": pw})
    assert ok_del.status_code == 204

    # Subsequent /users/me and refresh fail, public profile 404s
    assert auth_client.get("/api/v1/users/me", headers=headers).status_code == 401
    assert auth_client.get(f"/api/v1/users/{user_id}").status_code == 404
    if saved_cookie:
        c2 = SyncASGITestClient(auth_client.app)
        c2.cookies.set(REFRESH_COOKIE_NAME, saved_cookie, path="/api/v1/auth")
        assert c2.post("/api/v1/auth/refresh", headers=CSRF_HEADERS).status_code == 401

    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            deleted_user = session.get(User, UUID(user_id))
            assert deleted_user is not None
            assert deleted_user.is_active is False
            assert deleted_user.deleted_at is not None
            assert re.match(r"^deleted_[0-9a-f]{8,}$", deleted_user.username)
            assert deleted_user.email.endswith("@deleted.invalid")
            assert deleted_user.avatar_url is None
            assert deleted_user.password_hash == "!deleted!"
    finally:
        engine.dispose()

    # Original username and email are freed for reuse
    re_reg, _, _, _ = _register_sample_user(auth_client, username=uname, email=mail)
    assert re_reg.status_code == 201


def test_admin_ping_and_make_admin_service(
    auth_client: SyncASGITestClient,
    auth_env: MaskedDatabaseUrl,
) -> None:
    # Anonymous -> 401
    assert auth_client.get("/api/v1/admin/ping").status_code == 401

    reg, uname, _, _ = _register_sample_user(auth_client)
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    # Normal user -> 403
    assert (
        auth_client.get("/api/v1/admin/ping", headers={"Authorization": f"Bearer {token}"}).status_code
        == 403
    )

    # Promote via script service function
    engine = create_psycopg_engine(auth_env.get_secret_value(), use_null_pool=True)
    try:
        with Session(engine) as session:
            promoted = promote_user_to_admin(session, uname)
            assert promoted.role == "admin"
    finally:
        engine.dispose()

    # Same user now gets 200 (role checked from DB on every request)
    ok = auth_client.get("/api/v1/admin/ping", headers={"Authorization": f"Bearer {token}"})
    assert ok.status_code == 200
    assert ok.json() == {"status": "ok", "role": "admin"}


def test_rate_limits_and_trusted_proxy_headers(
    auth_client: SyncASGITestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RATE_LIMIT_REGISTER_PER_HOUR", "2")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_IP_PER_15M", "100")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_IDENTIFIER_PER_15M", "2")
    get_settings.cache_clear()
    reset_rate_limiter()

    # Register limit = 2
    r1, uname, _, pw = _register_sample_user(auth_client)
    r2, _, _, _ = _register_sample_user(auth_client)
    r3, _, _, _ = _register_sample_user(auth_client)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r3.status_code == 429
    assert r3.json()["error"]["code"] == "RATE_LIMITED"
    assert int(r3.headers["retry-after"]) >= 1

    # TRUST_PROXY_HEADERS=false ignores X-Forwarded-For (bucketed by socket IP)
    # Login identifier limit = 2
    l1 = auth_client.post("/api/v1/auth/login", json={"identifier": uname, "password": "bad-password"})
    l2 = auth_client.post("/api/v1/auth/login", json={"identifier": uname, "password": "bad-password"})
    l3 = auth_client.post("/api/v1/auth/login", json={"identifier": uname, "password": pw})
    assert l1.status_code == 401
    assert l2.status_code == 401
    assert l3.status_code == 429
    assert int(l3.headers["retry-after"]) >= 1

    # TRUST_PROXY_HEADERS=true honors X-Forwarded-For for IP buckets
    monkeypatch.setenv("RATE_LIMIT_REGISTER_PER_HOUR", "1")
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    get_settings.cache_clear()
    reset_rate_limiter()

    ip1_a = auth_client.post(
        "/api/v1/auth/register",
        headers={"X-Forwarded-For": "203.0.113.10"},
        json={
            "username": f"ip1a_{uuid4().hex[:6]}",
            "email": f"ip1a_{uuid4().hex[:6]}@example.com",
            "password": "correct-horse-battery-staple",
        },
    )
    ip1_b = auth_client.post(
        "/api/v1/auth/register",
        headers={"X-Forwarded-For": "203.0.113.10"},
        json={
            "username": f"ip1b_{uuid4().hex[:6]}",
            "email": f"ip1b_{uuid4().hex[:6]}@example.com",
            "password": "correct-horse-battery-staple",
        },
    )
    ip2_a = auth_client.post(
        "/api/v1/auth/register",
        headers={"X-Forwarded-For": "203.0.113.20"},
        json={
            "username": f"ip2a_{uuid4().hex[:6]}",
            "email": f"ip2a_{uuid4().hex[:6]}@example.com",
            "password": "correct-horse-battery-staple",
        },
    )
    assert ip1_a.status_code == 201
    assert ip1_b.status_code == 429
    assert ip2_a.status_code == 201


def test_jwt_secret_minimum_32_chars_and_openapi_safety(auth_client: SyncASGITestClient) -> None:
    with pytest.raises(ValueError, match="at least 32"):
        from app.core.config import Settings

        Settings(_env_file=None, JWT_SECRET="too-short-secret")

    openapi = auth_client.get("/openapi.json").json()
    schemas_text = str(openapi.get("components", {}).get("schemas", {}))
    assert "password_hash" not in schemas_text
    assert "rankup_refresh" not in schemas_text
    assert "refresh_token" not in schemas_text
