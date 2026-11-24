"""The error envelope (X-ERR-01): every error answers `{"error": {"code", "message", "details?"}}`.

Routes and services raise the domain exceptions below; one handler renders them, and the framework's own errors
(routing 404/405, 422 validation, unhandled 500) are mapped onto the same exceptions. `code` is a closed enum the
clients map to their own user messages (X-ERR-02/04), so `message` is for developers and never carries internals
(FA-ERR-05): no exception text, no SQL, no input values.
"""

import logging
from enum import StrEnum
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class ErrorCode(StrEnum):
    """Closed list; each code means one thing. Adding one is a contract change (clients must map it)."""

    UNAUTHENTICATED = "unauthenticated"  # 401: no valid token
    FORBIDDEN = "forbidden"  # 403: authenticated, but the role may not do this
    NOT_FOUND = "not_found"  # 404: missing, or not the caller's (tenant isolation)
    METHOD_NOT_ALLOWED = "method_not_allowed"  # 405: the path exists, the HTTP method does not
    VALIDATION_ERROR = "validation_error"  # 422: the request does not match the schema
    CONFLICT = "conflict"  # 409: a concurrent request created the same resource first
    BAD_REQUEST = "bad_request"  # any other 4xx the framework raises (e.g. 413); our own 4xx get their own code
    INTERNAL_ERROR = "internal_error"  # 5xx: our bug; details only in the logs


class ErrorDetail(BaseModel):
    """One invalid input. `field` is its location (`body.name`, `query.limit`); the input value is never echoed."""

    field: str
    message: str


class ErrorBody(BaseModel):
    code: ErrorCode
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody


# On every operation (set on the app): FastAPI then skips its own 422 schema, and the TS client types errors as this.
DEFAULT_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    "default": {"model": ErrorResponse, "description": "Error: the envelope, with a code from `ErrorCode`"}
}


class AppError(Exception):
    """Base domain exception. Subclasses fix the status, code and developer message."""

    status_code: int
    code: ErrorCode
    message: str
    headers: dict[str, str] | None = None


class InternalError(AppError):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    code = ErrorCode.INTERNAL_ERROR
    message = "Internal server error"


class NotAuthenticated(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = ErrorCode.UNAUTHENTICATED
    message = "Not authenticated"
    headers = {"WWW-Authenticate": "Bearer"}  # FA-ERR-03


class Forbidden(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    code = ErrorCode.FORBIDDEN
    message = "Forbidden"


class NotFound(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = ErrorCode.NOT_FOUND
    message = "Not found"


class MethodNotAllowed(AppError):
    status_code = status.HTTP_405_METHOD_NOT_ALLOWED
    code = ErrorCode.METHOD_NOT_ALLOWED
    message = "Method not allowed"


class InvalidRequest(AppError):
    """Raised by FastAPI's request validation, not by our code; a service rejecting input defines its own code."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = ErrorCode.VALIDATION_ERROR
    message = "Request validation failed"


class Conflict(AppError):
    status_code = status.HTTP_409_CONFLICT
    code = ErrorCode.CONFLICT
    message = "Conflict"


class BadRequest(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = ErrorCode.BAD_REQUEST
    message = "Bad request"


# Framework errors (routing 404/405, a stray HTTPException) map by status onto the same domain exceptions.
_ERROR_FOR_STATUS: dict[int, type[AppError]] = {
    status.HTTP_401_UNAUTHORIZED: NotAuthenticated,
    status.HTTP_403_FORBIDDEN: Forbidden,
    status.HTTP_404_NOT_FOUND: NotFound,
    status.HTTP_405_METHOD_NOT_ALLOWED: MethodNotAllowed,
}


def _error_response(
    error: type[AppError] | AppError,
    *,
    details: list[ErrorDetail] | None = None,
    status_code: int | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """`status_code` and `headers` only for framework errors, which keep their own status (413) and headers (Allow)."""
    body = ErrorBody(code=error.code, message=error.message, details=details)
    content = ErrorResponse(error=body).model_dump(mode="json", exclude_none=True)
    merged_headers = {**(headers or {}), **(error.headers or {})}
    return JSONResponse(status_code=status_code or error.status_code, content=content, headers=merged_headers or None)


# The handlers' `exc: Exception` is what Starlette's signature demands; the asserts only narrow the type.
async def _handle_app_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return _error_response(exc)


async def _handle_http_exception(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    # Keep the framework's status and headers, but never its `detail`, which is free text.
    fallback = InternalError if exc.status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR else BadRequest
    error = _ERROR_FOR_STATUS.get(exc.status_code, fallback)
    return _error_response(error, status_code=exc.status_code, headers=exc.headers)


async def _handle_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    # Location and pydantic's built-in message only, never `input`. A custom validator must not put the value in its
    # error text, or it would be echoed here.
    details = [
        ErrorDetail(field=".".join(str(part) for part in error["loc"]), message=error["msg"]) for error in exc.errors()
    ]
    return _error_response(InvalidRequest, details=details)


async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    # The traceback goes to the logs only; the response says nothing about it.
    logger.exception("unhandled error", extra={"method": request.method, "path": request.url.path})
    return _error_response(InternalError)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
