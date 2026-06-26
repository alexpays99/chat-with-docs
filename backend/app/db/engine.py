"""Async database engine and session factory construction.

The engine (a connection pool) and sessionmaker are created once at startup in the FastAPI
lifespan and stored on ``app.state`` — not as import-time module globals — so they are
explicitly owned, injectable, and disposable in tests.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def build_engine(dsn: str) -> AsyncEngine:
    """Create the async engine for ``dsn``.

    ``pool_pre_ping`` guards against stale connections (e.g. Postgres restarts) by
    validating a connection before it is handed out.
    """
    return create_async_engine(dsn, pool_pre_ping=True, future=True)


def build_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create a sessionmaker bound to ``engine``.

    ``expire_on_commit=False`` keeps ORM objects usable after commit, which suits the
    request/response flow where we serialize objects after the unit of work completes.
    """
    return async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
