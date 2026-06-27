"""Logging: colored console in dev, JSON in production, via structlog.

structlog and the stdlib logging used by uvicorn share one renderer through a
ProcessorFormatter, so every log line — app, request tracing, and uvicorn — comes out in a
single consistent format (pretty + colored locally, machine-parseable JSON in production).
"""

from __future__ import annotations

import logging
from typing import cast

import structlog
from structlog.typing import Processor


def configure_logging(log_level: str = "INFO", *, json_logs: bool = False) -> None:
    """Configure structlog + stdlib logging. JSON when ``json_logs``, else colored console."""
    level = getattr(logging, log_level.upper(), logging.INFO)

    shared: list[Processor] = [
        structlog.contextvars.merge_contextvars,  # request-scoped fields (tracing)
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]
    renderer: Processor = (
        structlog.processors.JSONRenderer()
        if json_logs
        else structlog.dev.ConsoleRenderer(colors=True)
    )

    structlog.configure(
        processors=[*shared, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # ConsoleRenderer formats tracebacks itself; JSON needs exceptions flattened to a string.
    formatter_processors: list[Processor] = [
        structlog.stdlib.ProcessorFormatter.remove_processors_meta,
    ]
    if json_logs:
        formatter_processors.append(structlog.processors.format_exc_info)
    formatter_processors.append(renderer)

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared,
        processors=formatter_processors,
    )
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)

    # Route uvicorn through the same handler; our request-tracing middleware is the access log.
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    logging.getLogger("uvicorn.access").disabled = True


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger; prefer a module-level ``__name__``."""
    return cast("structlog.stdlib.BoundLogger", structlog.get_logger(name))
