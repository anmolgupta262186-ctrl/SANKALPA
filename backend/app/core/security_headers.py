"""Global OWASP security headers, strict CSP, and sensitive cache controls (M7)."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.config import Settings

STRICT_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "worker-src 'self'; "
    "manifest-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)

_DOCS_PATHS: frozenset[str] = frozenset({"/docs", "/docs/oauth2-redirect", "/redoc"})

_NO_STORE_PREFIXES: tuple[str, ...] = (
    "/api/v1/auth/",
    "/api/v1/setup",
    "/api/v1/account",
    "/api/v1/backups",
    "/api/v1/export",
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach OWASP security headers, CSP, conditional HSTS, and no-store directives."""

    def __init__(self, app: ASGIApp, *, settings: Settings) -> None:
        super().__init__(app)
        self._settings = settings

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        headers = response.headers

        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "no-referrer")
        headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        )
        headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")

        path = request.url.path
        skip_csp = self._settings.effective_openapi_docs_enabled and path in _DOCS_PATHS
        if not skip_csp:
            headers.setdefault("Content-Security-Policy", STRICT_CSP)

        if self._settings.cookie_secure:
            headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )

        if path.startswith(_NO_STORE_PREFIXES):
            existing_cc = headers.get("Cache-Control", "").lower()
            if "no-store" not in existing_cc:
                headers["Cache-Control"] = "no-store"
            headers.setdefault("Pragma", "no-cache")

        return response
