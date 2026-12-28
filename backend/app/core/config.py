from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ProcureAI"
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database: PostgreSQL 16 + pgvector in Docker/prod; SQLite for zero-config local dev
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'procureai.db').as_posix()}"

    # Redis / Celery (optional in local dev)
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_TASK_ALWAYS_EAGER: bool = True

    # Storage (local or S3/MinIO)
    STORAGE_BACKEND: str = "local"  # "local" | "s3"
    STORAGE_LOCAL_DIR: str = str(BASE_DIR / "storage")
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET: str = "procureai-docs"
    MAX_UPLOAD_SIZE_MB: int = 25

    # Security / JWT
    JWT_SECRET_KEY: str = os.environ.get(
        "PROCUREAI_JWT_SECRET", "procureai-dev-secret-change-in-production-kshitij-2027-key"
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    COOKIE_SECURE: bool = False  # Set True in HTTPS production
    COOKIE_SAMESITE: str = "lax"
    ENABLE_DEMO_LOGIN: bool = True

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Configurable AI Provider (none | gemini | openai | ollama)
    AI_PROVIDER: str = "none"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 240

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")

    @property
    def uploads_dir(self) -> Path:
        path = Path(self.STORAGE_LOCAL_DIR) / "uploads"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def generated_dir(self) -> Path:
        path = Path(self.STORAGE_LOCAL_DIR) / "generated"
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
