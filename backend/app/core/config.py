"""Typed application settings, loaded once from the environment.

All configuration enters the app here; nothing reads ``os.environ`` directly elsewhere.
This keeps the "no hardcoded values" rule enforceable and gives a single typed surface.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import SecretStr, field_validator, model_validator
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
    # Raw comma-separated string from the environment, exposed as a list via `cors_origins`.
    # (pydantic-settings JSON-decodes list-typed env vars, which rejects a plain
    # comma-separated value, so we keep the field a string and split it ourselves.)
    cors_allow_origins: str = "http://localhost:3000"

    # ── External providers (optional until Milestones 1/3; not needed for /health) ──
    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None

    # ── Model configuration (vector dim is fixed in constants.EMBEDDING_DIM) ──
    embedding_model: str = "text-embedding-3-small"
    llm_model: str = "claude-sonnet-4-6"

    # ── Ingestion / chunking ──
    chunk_max_tokens: int = 512
    chunk_overlap_tokens: int = 50
    embedding_batch_size: int = 128
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MiB

    # ── Retrieval ──
    retrieval_top_k: int = 20  # candidates per retriever before fusion
    rrf_k: int = 60  # Reciprocal Rank Fusion constant
    context_max_tokens: int = 2000  # token budget for the assembled context

    # ── Generation ──
    llm_max_tokens: int = 1024
    llm_temperature: float = 0.0  # deterministic, grounded answers

    # ── Cost tracking (USD per 1M tokens; update to current provider pricing) ──
    price_embedding_per_mtok: float = 0.02
    price_llm_input_per_mtok: float = 3.00
    price_llm_output_per_mtok: float = 15.00

    # ── External provider client tuning ──
    openai_timeout_seconds: float = 30.0
    openai_max_retries: int = 3
    anthropic_timeout_seconds: float = 60.0
    anthropic_max_retries: int = 3

    @field_validator("openai_api_key", "anthropic_api_key", mode="before")
    @classmethod
    def _blank_secret_is_unset(cls, value: object) -> object:
        # Empty env vars (e.g. OPENAI_API_KEY=) must read as "not configured", not SecretStr("").
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _check_chunk_overlap(self) -> Settings:
        if self.chunk_overlap_tokens >= self.chunk_max_tokens:
            raise ValueError("chunk_overlap_tokens must be smaller than chunk_max_tokens")
        return self

    @property
    def cors_origins(self) -> list[str]:
        """Allowed CORS origins parsed from the comma-separated ``cors_allow_origins``."""
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]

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
