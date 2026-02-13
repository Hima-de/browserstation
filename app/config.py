"""
Application configuration using Pydantic settings.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    APP_NAME: str = "BrowserStation"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8050

    # Security
    API_KEY: Optional[str] = Field(None, alias="BROWSERSTATION_API_KEY")
    CORS_ORIGINS: str = "http://localhost:3000"

    # Ray
    RAY_ADDRESS: str = "auto"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./browserstation.db"
    SQL_ECHO: bool = False

    # Logging
    LOG_FILE: Optional[str] = None

    # Metrics
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    DEFAULT_RATE_LIMIT: int = 60

    # Browser Defaults
    DEFAULT_VIEWPORT_WIDTH: int = 1920
    DEFAULT_VIEWPORT_HEIGHT: int = 1080
    DEFAULT_IDLE_TIMEOUT: int = 300

    # Recording
    RECORDING_DIR: str = "/tmp/recordings"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
