"""Health endpoint: reports liveness plus database and pgvector readiness.

Used by container orchestration and by the frontend shell to confirm the
web -> api -> db path end to end. Returns 503 when the database is unreachable so
healthchecks can act on it.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    PGVECTOR_EXTENSION,
    STATUS_DEGRADED,
    STATUS_ERROR,
    STATUS_HEALTHY,
    STATUS_OK,
)
from app.core.logging import get_logger
from app.db.session import get_session

logger = get_logger(__name__)

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Aggregate service health and the status of each checked dependency."""

    status: str  # healthy | degraded
    database: str  # ok | error
    pgvector: str  # ok | error


async def _check_pgvector(session: AsyncSession) -> str:
    """Return ``ok`` if the pgvector extension is installed, else ``error``."""
    result = await session.execute(
        text("SELECT 1 FROM pg_extension WHERE extname = :name"),
        {"name": PGVECTOR_EXTENSION},
    )
    return STATUS_OK if result.first() is not None else STATUS_ERROR


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service, database, and pgvector readiness",
)
async def health(
    response: Response,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> HealthResponse:
    """Probe the database connection and the pgvector extension."""
    database_status = STATUS_OK
    pgvector_status = STATUS_ERROR

    try:
        await session.execute(text("SELECT 1"))
        pgvector_status = await _check_pgvector(session)
    except SQLAlchemyError as exc:
        # Don't raise: a health endpoint should report failure as data, not a 500.
        database_status = STATUS_ERROR
        logger.warning("health_db_unreachable", error=str(exc))

    healthy = database_status == STATUS_OK and pgvector_status == STATUS_OK
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthResponse(
        status=STATUS_HEALTHY if healthy else STATUS_DEGRADED,
        database=database_status,
        pgvector=pgvector_status,
    )
