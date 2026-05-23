from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables / .env file."""

    mongodb_uri: str = Field(..., description="MongoDB connection string")
    mongodb_db: str = Field(default="quicklink", description="MongoDB database name")
    frontend_url: str = Field(
        default="http://localhost:3000",
        description="Allowed origin for CORS (the React app)",
    )
    base_url: str = Field(
        default="http://localhost:8000",
        description="Public base URL of this backend (used to build short URLs)",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Cached so the .env file is read once per process, not on every request.
    """
    return Settings()
