"""
Celery application factory.

Configured to use Redis as both the message broker and result backend.
Uses a synchronous PostgreSQL DSN (psycopg2) for the Celery worker's
own DB operations (SQLAlchemy sync session inside the task).
"""
from celery import Celery

from app.config import settings

celery_app = Celery(
    "transaction_pipeline",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.worker.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Prevent tasks from being retried automatically on failure
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)
