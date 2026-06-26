"""Request-scoped database session dependency.

Routes declare ``session: AsyncSession = Depends(get_session)``; the session is opened from
the app-state sessionmaker, yielded for the request, and closed afterward. Keeping the
sessionmaker on ``app.state`` (rather than a module global) avoids hidden singletons and
makes the dependency overridable in tests.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import cast

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


def get_sessionmaker(request: Request) -> async_sessionmaker[AsyncSession]:
    """Fetch the sessionmaker created during the lifespan from application state."""
    return cast("async_sessionmaker[AsyncSession]", request.app.state.sessionmaker)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Yield a database session for the duration of a request, then close it."""
    sessionmaker = get_sessionmaker(request)
    async with sessionmaker() as session:
        yield session
