"""Settings parsing: blank secrets, CORS list, DSN assembly, overlap guard."""

from __future__ import annotations

import pytest
from app.core.config import Settings
from pydantic import ValidationError

DSN = "postgresql+asyncpg://u:p@localhost:5432/test"


def test_blank_api_key_reads_as_unset() -> None:
    settings = Settings(database_url=DSN, openai_api_key="", anthropic_api_key="   ")
    assert settings.openai_api_key is None
    assert settings.anthropic_api_key is None


def test_cors_origins_split_from_csv() -> None:
    settings = Settings(database_url=DSN, cors_allow_origins="http://a.com, http://b.com")
    assert settings.cors_origins == ["http://a.com", "http://b.com"]


def test_dsn_assembled_from_parts_when_url_absent() -> None:
    settings = Settings(
        database_url=None, postgres_user="cwd", postgres_host="db", postgres_db="docs"
    )
    assert settings.sqlalchemy_dsn.startswith("postgresql+asyncpg://cwd:")
    assert settings.sqlalchemy_dsn.endswith("@db:5432/docs")


def test_overlap_must_be_smaller_than_max() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url=DSN, chunk_max_tokens=100, chunk_overlap_tokens=100)
