from collections.abc import Generator

from fastapi import status
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import get_logger

logger = get_logger("rankup.database")

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def normalize_psycopg_url(raw_url: str) -> str:
    """
    Ensure PostgreSQL URLs use the SQLAlchemy psycopg v3 driver prefix:
    postgresql+psycopg://user:password@host:port/dbname?sslmode=require
    """
    if raw_url.startswith("postgres://"):
        return "postgresql+psycopg://" + raw_url[len("postgres://") :]
    if raw_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + raw_url[len("postgresql://") :]
    return raw_url


def create_psycopg_engine(raw_url: str, *, use_null_pool: bool = False) -> Engine:
    """
    Build a SQLAlchemy Engine for Neon PostgreSQL using psycopg v3.
    Sets prepare_threshold=None defensively for PgBouncer transaction pooling
    (-pooler endpoint) and connect_timeout=10 to tolerate Neon scale-to-zero cold starts.
    """
    db_url = normalize_psycopg_url(raw_url)
    connect_args = {"connect_timeout": 10, "prepare_threshold": None}
    if use_null_pool:
        return create_engine(
            db_url,
            poolclass=NullPool,
            pool_pre_ping=True,
            connect_args=connect_args,
        )
    return create_engine(
        db_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_recycle=300,
        connect_args=connect_args,
    )


def reset_db_engine() -> None:
    """Dispose cached engine/sessionmaker (useful in tests when env changes)."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


def get_engine() -> Engine | None:
    """Lazily initialize and return the SQLAlchemy Engine configured for Neon."""
    global _engine, _session_factory
    if _engine is not None:
        return _engine

    settings = get_settings()
    raw_url = settings.get_database_url()
    if not raw_url:
        return None

    _engine = create_psycopg_engine(raw_url)
    _session_factory = sessionmaker(
        bind=_engine,
        autocommit=False,
        autoflush=False,
        class_=Session,
    )
    return _engine


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a SQLAlchemy Session."""
    engine = get_engine()
    if engine is None or _session_factory is None:
        raise AppError(
            code="DATABASE_UNAVAILABLE",
            message="Database is not configured or unavailable.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    db = _session_factory()
    try:
        yield db
    finally:
        db.close()


def check_db_health() -> None:
    """Execute SELECT 1 against PostgreSQL; raise safe AppError(503) on any failure."""
    engine = get_engine()
    if engine is None:
        raise AppError(
            code="DATABASE_UNAVAILABLE",
            message="Database is unavailable.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning(
            "Database health probe failed",
            extra={"context": {"error_type": type(exc).__name__}},
        )
        raise AppError(
            code="DATABASE_UNAVAILABLE",
            message="Database is unavailable.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc
