"""
FastAPI application entry point.
Mounts the /jobs router and runs Alembic migrations on startup.
"""
import contextlib
import logging
import subprocess

from fastapi import FastAPI

from app.routers.jobs import router as jobs_router

logger = logging.getLogger(__name__)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    """Run Alembic migrations before accepting traffic."""
    try:
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            logger.error("Alembic migration failed:\n%s", result.stderr)
        else:
            logger.info("Alembic migration complete:\n%s", result.stdout)
    except Exception as exc:
        logger.error("Could not run migrations: %s", exc)
    yield  # application runs here


app = FastAPI(
    title="AI-Powered Transaction Processing Pipeline",
    description="Asynchronous CSV ingestion, cleaning, anomaly detection, and LLM classification.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(jobs_router)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}
