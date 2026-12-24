"""Configuration management for Price Agent."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = f"sqlite+aiosqlite:///{PROJECT_ROOT / 'shrot47.db'}"
    demo_mode: bool = False
    market_csv_path: Path = PROJECT_ROOT / "data" / "real_market_data.csv"

    # Optional LLM API Keys (not required for core functionality)
    openai_api_key: str | None = None
    gemini_api_key: str | None = None

    # Required for any client that is not on this machine.
    # Leave unset for local use at 127.0.0.1. Set before binding a network interface.
    price_agent_api_key: str | None = None

    # External Market Scraping (optional)
    serpapi_key: str | None = None
    kolesa_api_key: str | None = None
    olx_api_key: str | None = None

    # Application Settings
    log_level: str = "INFO"
    timezone: str = "Asia/Almaty"

    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), case_sensitive=False)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
