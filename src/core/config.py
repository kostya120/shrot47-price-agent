"""Configuration management for Price Agent."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "shrot47.db"
DATABASE_URI_PATH = DATABASE_PATH.as_posix()
if DATABASE_PATH.drive:
    DATABASE_URI_PATH = "/" + DATABASE_URI_PATH


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = f"sqlite+aiosqlite:///{DATABASE_URI_PATH}"
    demo_mode: bool = False
    parser_snapshots_enabled: bool = False
    live_search_enabled: bool = False
    market_csv_path: Path = PROJECT_ROOT / "data" / "real_market_data.csv"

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

    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), case_sensitive=False)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
