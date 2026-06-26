"""Test fixtures, including an optional real-Postgres session for integration tests."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest_asyncio.fixture
async def pg_session() -> AsyncIterator[AsyncSession]:
    """Yield a session bound to a transaction that is rolled back after each test.

    Skips unless TEST_DATABASE_URL points at a migrated Postgres (pgvector + the chunks
    schema). The rollback keeps the database clean, so it is safe against a dev instance.
    """
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL not set; skipping Postgres integration tests")

    engine = create_async_engine(TEST_DATABASE_URL)
    connection = await engine.connect()
    transaction = await connection.begin()
    session = AsyncSession(bind=connection)
    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
