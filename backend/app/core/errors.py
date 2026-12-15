"""Baseline API error handling using the accepted `{"error": {...}}` envelope."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("skilltrack.errors")

ERROR_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    422: "validation_error",
    429: "rate_limited",
    500: "internal_error",
}

DEFAULT_MESSAGES: dict[str, str] = {
    "bad_request": "The request could not be processed.",
    "unauthorized": "Authentication is required.",
    "forbidden": "You do not have permission to perform this action.",
    "not_found": "The requested resource was not found.",
    "method_not_allowed": "This method is not allowed for the requested resource.",
    "conflict": "The request conflicts with the current state of the resource.",
    "payload_too_large": "The request body is too large.",
    "validation_error": "The request contains invalid fields.",
    "rate_limited": "Too many requests. Please try again later.",
    "internal_error": "An unexpected error occurred.",
}


class ApiError(Exception):
    """Raise from routes or services to return a standard error response."""

    def __init__(
        self,
        status_code: int,
        code: str | None = None,
        message: str | None = None,
        *,
        field_errors: dict[str, list[str]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code or ERROR_CODES.get(status_code, "error")
        self.message = message or DEFAULT_MESSAGES.get(self.code, "The request failed.")
        self.field_errors = field_errors
        self.headers = headers
        super().__init__(self.message)


def error_response(
    status_code: int,
    code: str,
    message: str,
    *,
    field_errors: dict[str, list[str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {"code": code, "message": message}
    if field_errors:
        body["field_errors"] = field_errors
    return JSONResponse({"error": body}, status_code=status_code, headers=headers)


def _field_name(location: tuple[Any, ...], error_type: str) -> str:
    if error_type == "json_invalid":
        return "body"
    # Drop the source prefix ("body", "query", "path", ...) when a field path follows it.
    parts = [str(part) for part in location[1:]] or [str(part) for part in location]
    return ".".join(parts) or "body"


async def _handle_api_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    return error_response(
        exc.status_code,
        exc.code,
        exc.message,
        field_errors=exc.field_errors,
        headers=exc.headers,
    )


async def _handle_http_exception(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = ERROR_CODES.get(exc.status_code, "error")
    # Only reuse `detail` when it is a deliberate string; framework defaults use our messages.
    message = DEFAULT_MESSAGES.get(code) or (exc.detail if isinstance(exc.detail, str) else "")
    return error_response(exc.status_code, code, message, headers=exc.headers)


async def _handle_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    field_errors: dict[str, list[str]] = {}
    for error in exc.errors():
        name = _field_name(tuple(error.get("loc", ())), error.get("type", ""))
        field_errors.setdefault(name, []).append(str(error.get("msg", "Invalid value.")))
    return error_response(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "validation_error",
        DEFAULT_MESSAGES["validation_error"],
        field_errors=field_errors,
    )


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    # Log full details server-side; never return stack traces or internals to clients.
    logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return error_response(500, "internal_error", DEFAULT_MESSAGES["internal_error"])


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _handle_api_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
