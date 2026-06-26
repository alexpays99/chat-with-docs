"""Milestone 0 smoke tests: the app assembles and wires its routes.

Deterministic and offline — no database or network. Real integration tests (upload ->
embed -> hybrid query -> grounded answer) arrive with the milestones that add that logic.
"""

from __future__ import annotations

from fastapi import FastAPI

from app.core.config import Settings
from app.main import create_app


def _test_settings() -> Settings:
    # A syntactically valid DSN is enough; the lifespan (which would connect) is not entered here.
    return Settings(database_url="postgresql+asyncpg://u:p@localhost:5432/test")


def test_create_app_returns_configured_instance() -> None:
    app = create_app(_test_settings())
    assert isinstance(app, FastAPI)
    assert app.title


def test_health_route_is_registered() -> None:
    app = create_app(_test_settings())
    paths = {getattr(route, "path", None) for route in app.routes}
    assert "/health" in paths
