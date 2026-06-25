import os
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "AI Generate Video"
    DEBUG: bool = True
    VERSION: str = "0.1.0"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_generate_video"
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5432/ai_generate_video"

    # JWT
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "admin"
    MINIO_SECRET_KEY: str = "admin123"
    MINIO_BUCKET: str = "ai-generate-video"
    MINIO_SECURE: bool = False

    # LLM
    LLM_ENDPOINT: str = "https://api.deepseek.com"
    LLM_MODEL: str = "deepseek-chat"

    # Image Gen
    IMAGE_GEN_ENDPOINT: str = "http://localhost:8001/generate"
    IMAGE_GEN_MODEL: str = "z-image"

    # Video Gen
    VIDEO_GEN_ENDPOINT: str = "http://localhost:8002/generate"
    VIDEO_GEN_MODEL: str = "wan2.2"

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Upload
    MAX_UPLOAD_SIZE_MB: int = 100

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
