"""Application exception hierarchy and centralized handlers.

Domain code raises typed :class:`AppError` subclasses; the registered handlers convert them
to consistent JSON responses and log them. We never swallow errors silently or leak raw
internals (stack traces, DSNs) to clients.
"""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger(__name__)


class AppError(Exception):
    """Base class for expected, handled application errors.

    :param message: Safe, client-facing summary.
    :param status_code: HTTP status to return.
    """

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code: str = "app_error"

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class ExternalServiceError(AppError):
    """A dependency we call (OpenAI, Anthropic) failed or timed out."""

    status_code = status.HTTP_502_BAD_GATEWAY
    error_code = "external_service_error"


class ServiceUnavailableError(AppError):
    """A required dependency (e.g. the database) is not reachable."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "service_unavailable"


class ConfigurationError(AppError):
    """A required configuration value (e.g. an API key) is missing."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "configuration_error"


class NotFoundError(AppError):
    """A requested resource does not exist."""

    status_code = status.HTTP_404_NOT_FOUND
    error_code = "not_found"


class UnsupportedFileTypeError(AppError):
    """An uploaded file has an extension the ingestion pipeline cannot parse."""

    status_code = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
    error_code = "unsupported_file_type"


class FileTooLargeError(AppError):
    """An uploaded file exceeds the configured size limit."""

    status_code = status.HTTP_413_CONTENT_TOO_LARGE
    error_code = "file_too_large"


class EmptyDocumentError(AppError):
    """An uploaded file yielded no extractable text to index."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    error_code = "empty_document"


def _error_response(error_code: str, message: str, status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": error_code, "message": message}},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Wire centralized handlers so every error path returns a consistent JSON shape."""

    @app.exception_handler(AppError)
    async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        # Expected errors: log at warning, return the safe message verbatim.
        logger.warning("app_error", code=exc.error_code, message=exc.message)
        return _error_response(exc.error_code, exc.message, exc.status_code)

    @app.exception_handler(Exception)
    async def _handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        # Unexpected errors: log with stack info, but never leak internals to the client.
        logger.error("unhandled_exception", error=str(exc), exc_info=True)
        return _error_response(
            "internal_error",
            "An unexpected error occurred.",
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
