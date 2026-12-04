"""Global exception handlers: every error leaves the API in the same JSON shape.

    {"error_code": "...", "detail": "...", "message_id": null}

message_id stays null until messages are stored in the database.
"""
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.errors import ConversionError

logger = logging.getLogger(__name__)


def _error_response(
    status_code: int, error_code: str, detail: str, message_id: str | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error_code": error_code, "detail": detail, "message_id": message_id},
    )


async def conversion_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ConversionError)
    return _error_response(status.HTTP_422_UNPROCESSABLE_CONTENT, exc.code, exc.detail)


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Covers FastAPI's own errors too (404 unknown route, 405 wrong method).
    assert isinstance(exc, StarletteHTTPException)
    return _error_response(exc.status_code, "HTTP_ERROR", str(exc.detail))


async def validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Bad query/path/body parameters, caught by FastAPI before the route runs.
    assert isinstance(exc, RequestValidationError)
    first = exc.errors()[0] if exc.errors() else {}
    where = ".".join(str(part) for part in first.get("loc", ()))
    detail = f"{where}: {first.get('msg', 'invalid request')}" if where else "invalid request"
    return _error_response(status.HTTP_422_UNPROCESSABLE_CONTENT, "REQUEST_VALIDATION", detail)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Log the full traceback server-side; never send it to the client.
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return _error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "An unexpected error occurred."
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ConversionError, conversion_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
