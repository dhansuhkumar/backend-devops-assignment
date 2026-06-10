"""
SQLAlchemy async engine and session factory.
Alembic uses a separate synchronous engine (psycopg2) for migrations.
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


# ---------------------------------------------------------------------------
# Async engine used by FastAPI endpoints
# We initialize these lazily or catch Import/ModuleNotFound errors so that
# Alembic (which uses psycopg2 synchronously) can import Base from here
# without requiring asyncpg or a working async DSN to be present.
# ---------------------------------------------------------------------------
engine = None
AsyncSessionLocal = None


def get_async_engine():
    global engine
    if engine is None:
        db_url = settings.DATABASE_URL
        if "://" in db_url:
            scheme, rest = db_url.split("://", 1)
            if scheme in ("postgres", "postgresql", "postgresql+asyncpg", "postgresql+psycopg2"):
                db_url = f"postgresql+asyncpg://{rest}"
        engine = create_async_engine(
            db_url,
            pool_pre_ping=True,
            echo=False,
        )
    return engine


def get_async_sessionmaker():
    global AsyncSessionLocal
    if AsyncSessionLocal is None:
        _engine = get_async_engine()
        AsyncSessionLocal = async_sessionmaker(
            bind=_engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return AsyncSessionLocal


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


# ---------------------------------------------------------------------------
# Dependency for FastAPI route handlers
# ---------------------------------------------------------------------------
async def get_db() -> AsyncSession:
    sessionmaker_local = get_async_sessionmaker()
    async with sessionmaker_local() as session:
        try:
            yield session
        finally:
            await session.close()


