from functools import lru_cache

from fastapi import Request
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings, read from env vars (or `.env`). Defaults are safe for local dev."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./brigade.db"
    # Fail closed: demo-only shortcuts stay off unless explicitly enabled.
    demo_mode: bool = False
    # JSON list in env, e.g. CORS_ORIGINS='["http://localhost:3000"]'
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()


def app_settings(request: Request) -> Settings:
    """FastAPI dependency: the settings `create_app` was built with (not the env's), so a test app is self-contained."""
    return request.app.state.settings
