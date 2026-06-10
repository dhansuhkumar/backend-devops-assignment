"""
Application settings loaded from environment variables via pydantic-settings.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str
    GEMINI_API_KEY: str

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
