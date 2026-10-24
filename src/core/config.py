"""Configuration management for Price Agent."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = "sqlite+aiosqlite:///./shrot47.db"

    # Optional LLM API Keys (not required for core functionality)
    openai_api_key: str | None = None
    gemini_api_key: str | None = None

    # External Market Scraping (optional)
    serpapi_key: str | None = None
    kolesa_api_key: str | None = None
    olx_api_key: str | None = None

    # Application Settings
    log_level: str = "INFO"
    timezone: str = "Asia/Almaty"

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
