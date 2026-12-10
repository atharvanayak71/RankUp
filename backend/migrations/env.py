from logging.config import fileConfig

from alembic import context

from app.core.config import get_settings
from app.core.database import create_psycopg_engine, normalize_psycopg_url
from app.models import Base

# Alembic Config object providing access to values within alembic.ini
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _resolve_migration_url() -> str:
    """
    Resolve the PostgreSQL connection string for Alembic.
    If sqlalchemy.url was explicitly set programmatically (e.g. TEST_DATABASE_URL in tests),
    use it; otherwise prefer DIRECT_DATABASE_URL and fall back to DATABASE_URL.
    """
    explicit_url = (config.get_main_option("sqlalchemy.url") or "").strip()
    if explicit_url:
        return explicit_url

    settings = get_settings()
    raw_database_url = settings.get_direct_or_database_url()
    if not raw_database_url:
        raise RuntimeError(
            "Database URL is not configured. Set DIRECT_DATABASE_URL or DATABASE_URL "
            "in backend/.env or the environment before running Alembic."
        )
    return raw_database_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = normalize_psycopg_url(_resolve_migration_url())
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode using psycopg v3 with prepare_threshold=None."""
    raw_url = _resolve_migration_url()
    connectable = create_psycopg_engine(raw_url, use_null_pool=True)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
