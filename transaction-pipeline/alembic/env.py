"""
Alembic environment configuration.

Uses a synchronous (psycopg2) URL derived from the async URL in settings
so that Alembic migrations can run without an event loop.
"""
from logging.config import fileConfig

from alembic import context
# pyrefly: ignore [missing-import]
from sqlalchemy import engine_from_config, pool

# ---------------------------------------------------------------------------
# Import all models so Alembic can discover them for autogenerate
# ---------------------------------------------------------------------------
from app.config import settings
from app.database import Base
import app.models.models  # noqa: F401 — register all models

# Alembic Config object
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata for autogenerate
target_metadata = Base.metadata

# Override sqlalchemy.url with the synchronous DSN derived from settings
_SYNC_URL = settings.DATABASE_URL
if "://" in _SYNC_URL:
    scheme, rest = _SYNC_URL.split("://", 1)
    if scheme in ("postgres", "postgresql", "postgresql+asyncpg", "postgresql+psycopg2"):
        _SYNC_URL = f"postgresql+psycopg2://{rest}"

config.set_main_option("sqlalchemy.url", _SYNC_URL)



def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
