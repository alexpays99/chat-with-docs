"""Structured (JSON) logging via structlog.

Healthcare context: an auditable, machine-parseable log trail matters. We configure JSON
output with ISO timestamps and log levels so every request/query can later carry tracing
and cost fields (added in Milestone 5) without changing the logging surface.
"""

from __future__ import annotations

import logging
from typing import cast

import structlog


def configure_logging(log_level: str = "INFO") -> None:
    """Configure stdlib logging + structlog to emit JSON lines at ``log_level``.

    Idempotent enough for app startup; safe to call once in the FastAPI lifespan.
    """
    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(format="%(message)s", level=level)

    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(level),
        processors=[
            structlog.contextvars.merge_contextvars,  # carries request-scoped fields (tracing)
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger; prefer a module-level ``__name__``."""
    return cast("structlog.stdlib.BoundLogger", structlog.get_logger(name))
