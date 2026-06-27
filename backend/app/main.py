"""FastAPI application factory.

Owns process startup/shutdown: configure logging, build the database engine and
sessionmaker, store them on ``app.state`` for dependency injection, wire CORS, exception
handlers, and routers. Using a factory (rather than a module-level ``app``) keeps the app
testable and free of import-time side effects.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.constants import API_DESCRIPTION, API_TITLE, API_VERSION
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import add_request_tracing
from app.db.engine import build_engine, build_sessionmaker
from app.generation.client import build_generation_client
from app.ingestion.embedding import build_embedding_client

logger = get_logger(__name__)


def _build_lifespan(
    settings: Settings,
) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    """Create a lifespan bound to ``settings`` (engine lifecycle = app lifecycle)."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = build_engine(settings.sqlalchemy_dsn)
        app.state.engine = engine
        app.state.sessionmaker = build_sessionmaker(engine)
        app.state.embedding_client = build_embedding_client(settings)
        app.state.generation_client = build_generation_client(settings)
        logger.info("app_startup", app_env=settings.app_env)
        try:
            yield
        finally:
            # engine.dispose() closes the pooled DB connections; without it they leak on reload.
            await engine.dispose()
            logger.info("app_shutdown")

    return lifespan


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = settings or get_settings()
    configure_logging(settings.log_level, json_logs=settings.is_production)

    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        description=API_DESCRIPTION,
        lifespan=_build_lifespan(settings),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    add_request_tracing(app)
    register_exception_handlers(app)
    app.include_router(api_router)
    return app


# ASGI entrypoint used by uvicorn (`uvicorn app.main:app`).
app = create_app()
