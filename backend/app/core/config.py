"""Typed application settings, loaded once from the environment.

All configuration enters the app here; nothing reads ``os.environ`` directly elsewhere.
This keeps the "no hardcoded values" rule enforceable and gives a single typed surface.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed runtime configuration sourced from environment variables / ``.env``."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──
    app_env: str = "local"
    log_level: str = "INFO"

    # ── Database ──
    # Prefer a full DSN (set in docker compose). Outside the container it can be assembled
    # from the discrete POSTGRES_* values below via ``sqlalchemy_dsn``.
    database_url: str | None = None
    postgres_user: str = "cwd"
    postgres_password: SecretStr = SecretStr("change-me-in-local-env")
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "chat_with_docs"

    # ── CORS ──
    # Stored as a raw string (env-friendly) and split into a list via the validator below.
    cors_allow_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    # ── External providers (optional until Milestones 1/3; not needed for /health) ──
    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None

    # ── Model configuration ──
    embedding_model: str = "text-embedding-3-small"
    embedding_dim: int = 1536
    llm_model: str = "claude-sonnet-4-6"

    @field_validator("cors_allow_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        """Allow a comma-separated string (env-friendly) as well as a list."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def sqlalchemy_dsn(self) -> str:
        """Async SQLAlchemy DSN — explicit ``database_url`` wins, else assembled from parts."""
        if self.database_url:
            return self.database_url
        password = self.postgres_password.get_secret_value()
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings singleton (cached; injected via FastAPI ``Depends``)."""
    return Settings()
