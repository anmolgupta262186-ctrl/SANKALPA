import logging
import uuid
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.core.logging import redact_sensitive_text, safe_log_extra

logger = logging.getLogger(__name__)

_SENSITIVE_VALIDATION_FIELDS: frozenset[str] = frozenset(
    {
        "notes",
        "values_json",
        "target_config_json",
        "target_snapshot_json",
        "condition_label",
        "password",
        "new_password",
        "current_password",
        "passcode",
        "token",
        "reset_token",
        "password_reset_token",
        "refresh_token",
        "access_token",
        "resend_api_key",
        "api_key",
        "secret",
        "jwt_secret_key",
        "private_tracker_name",
        "private_tracker_description",
    }
)


_SAFE_NON_ECHO_PYDANTIC_TYPES: frozenset[str] = frozenset(
    {
        "missing",
        "string_type",
        "string_too_short",
        "string_too_long",
        "int_type",
        "int_parsing",
        "float_type",
        "float_parsing",
        "decimal_type",
        "decimal_parsing",
        "bool_type",
        "bool_parsing",
        "dict_type",
        "list_type",
        "too_short",
        "too_long",
        "greater_than",
        "greater_than_equal",
        "less_than",
        "less_than_equal",
        "extra_forbidden",
        "none_required",
        "date_type",
        "date_parsing",
        "datetime_type",
        "datetime_parsing",
        "uuid_type",
        "uuid_parsing",
    }
)


class AppError(Exception):
    """Domain/HTTP error mapped to SANKALPA's standardized JSON error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}
        self.headers = headers


def get_request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    if isinstance(rid, str) and rid:
        return rid
    return f"req_{uuid.uuid4().hex[:16]}"


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = get_request_id(request)
    response_headers = {"X-Request-ID": request_id}
    if headers:
        response_headers.update(headers)
    sanitized_message = redact_sensitive_text(message)
    sanitized_details = safe_log_extra(details or {})
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": sanitized_message,
                "details": sanitized_details,
                "request_id": request_id,
            }
        },
        headers=response_headers,
    )


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attach a correlation request_id to every request and response."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming = request.headers.get("X-Request-ID", "").strip()
        if incoming and len(incoming) <= 64 and incoming.isascii():
            request_id = incoming
        else:
            request_id = f"req_{uuid.uuid4().hex[:16]}"
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        if request.url.path in (
            "/api/v1/auth/forgot-password",
            "/api/v1/auth/reset-password",
        ):
            response.headers["Referrer-Policy"] = "no-referrer"
        return response


def _http_status_code_name(status_code: int) -> str:
    mapping = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        422: "VALIDATION_ERROR",
        423: "LOCKED",
        429: "RATE_LIMITED",
        503: "SERVICE_UNAVAILABLE",
    }
    return mapping.get(status_code, f"HTTP_{status_code}")


def register_exception_handlers(app: FastAPI) -> None:
    """Register unified JSON error envelope handlers on the FastAPI app."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(
            request=request,
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        issues: list[dict[str, str]] = []
        for err in exc.errors():
            loc_parts = [str(part) for part in err.get("loc", ()) if part != "body"]
            loc = ".".join(loc_parts)
            err_type = str(err.get("type", "value_error"))
            is_sensitive_field = any(
                part.lower() in _SENSITIVE_VALIDATION_FIELDS for part in loc_parts
            )
            if is_sensitive_field:
                if err_type in _SAFE_NON_ECHO_PYDANTIC_TYPES:
                    msg = redact_sensitive_text(str(err.get("msg", "Invalid value")))
                else:
                    msg = "Invalid value"
            else:
                msg = redact_sensitive_text(str(err.get("msg", "Invalid value")))
            issues.append(
                {
                    "field": loc or "request",
                    "message": msg,
                    "type": err_type,
                }
            )
        first_msg = issues[0]["message"] if issues else "Invalid request payload"
        if issues and issues[0]["field"] != "request":
            first_msg = f"{issues[0]['field']}: {first_msg}"
        return error_response(
            request=request,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=first_msg,
            details={"issues": issues},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return error_response(
            request=request,
            status_code=exc.status_code,
            code=_http_status_code_name(exc.status_code),
            message=redact_sensitive_text(detail),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        request_id = get_request_id(request)
        logger.exception("Unhandled error request_id=%s", request_id, exc_info=exc)
        return error_response(
            request=request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected server error occurred.",
        )
