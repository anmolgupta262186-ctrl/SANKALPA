"""Safe single-origin static SPA serving for production/desktop mode (M6)."""

from __future__ import annotations

import re
from collections.abc import MutableMapping
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import FileResponse, Response
from starlette.routing import Match, Route
from starlette.types import Scope

from app.core.errors import AppError

_ALLOWLISTED_ROOT_FILE_RE = re.compile(
    r"^(?:favicon\.svg|manifest\.webmanifest|sw\.js|registerSW\.js|"
    r"workbox-[A-Za-z0-9._-]+\.js|pwa-[A-Za-z0-9._-]+\.png|apple-touch-icon\.png)$"
)

_MEDIA_TYPES: dict[str, str] = {
    ".webmanifest": "application/manifest+json",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".json": "application/json; charset=utf-8",
    ".html": "text/html; charset=utf-8",
}

_NO_CACHE_ROOT_FILES: frozenset[str] = frozenset({"sw.js", "registerSW.js", "manifest.webmanifest"})


def _is_unsafe_path(raw_path: str, decoded_path: str) -> bool:
    for candidate in (raw_path, decoded_path):
        if "\x00" in candidate or "\\" in candidate or ".." in candidate:
            return True
        lower = candidate.lower()
        if "%2e%2e" in lower or "%5c" in lower or "%00" in lower:
            return True
    return False


def _media_type_for(path: Path) -> str | None:
    return _MEDIA_TYPES.get(path.suffix.lower())


class _NonApiSpaRoute(Route):
    """Route that explicitly refuses /api and /api/* so API 404/405 semantics stay intact."""

    def matches(self, scope: Scope) -> tuple[Match, MutableMapping[str, Any]]:
        if scope.get("type") == "http":
            path = str(scope.get("path", ""))
            if path == "/api" or path.startswith("/api/"):
                return Match.NONE, {}
        return super().matches(scope)


def mount_frontend_spa(app: FastAPI, dist_dir: str) -> None:
    """Mount built frontend/dist safely behind strict /api boundaries."""
    dist_root = Path(dist_dir).expanduser().resolve()
    index_path = dist_root / "index.html"
    if not dist_root.is_dir() or not index_path.is_file():
        raise RuntimeError(
            f"Frontend dist directory is invalid or missing index.html: {dist_root}. "
            "Run 'cd frontend && npm run build' before enabling SERVE_FRONTEND_DIST=true."
        )
    if not index_path.resolve().is_relative_to(dist_root):
        raise RuntimeError("Frontend index.html must reside inside FRONTEND_DIST_DIR.")

    assets_root = (dist_root / "assets").resolve()

    async def serve_spa(request: Request) -> Response:
        raw_bytes = request.scope.get("raw_path", b"")
        raw_path = (
            raw_bytes.decode("latin-1", errors="ignore")
            if isinstance(raw_bytes, bytes)
            else str(raw_bytes)
        )
        full_path = str(request.path_params.get("full_path", "")).lstrip("/")

        if _is_unsafe_path(raw_path, full_path):
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="NOT_FOUND",
                message="Resource not found.",
            )

        # Hashed build assets under /assets/
        if full_path.startswith("assets/"):
            rel = full_path[len("assets/") :]
            if not rel or not assets_root.is_dir():
                raise AppError(
                    status_code=status.HTTP_404_NOT_FOUND,
                    code="NOT_FOUND",
                    message="Asset not found.",
                )
            candidate = assets_root / rel
            try:
                resolved = candidate.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise AppError(
                    status_code=status.HTTP_404_NOT_FOUND,
                    code="NOT_FOUND",
                    message="Asset not found.",
                ) from exc
            if not resolved.is_relative_to(assets_root) or not resolved.is_file():
                raise AppError(
                    status_code=status.HTTP_404_NOT_FOUND,
                    code="NOT_FOUND",
                    message="Asset not found.",
                )
            return FileResponse(
                resolved,
                media_type=_media_type_for(resolved),
                headers={"Cache-Control": "public, max-age=31536000, immutable"},
            )

        # Allowlisted top-level PWA/static files
        if _ALLOWLISTED_ROOT_FILE_RE.match(full_path):
            candidate = dist_root / full_path
            try:
                resolved = candidate.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise AppError(
                    status_code=status.HTTP_404_NOT_FOUND,
                    code="NOT_FOUND",
                    message="Resource not found.",
                ) from exc
            if not resolved.is_relative_to(dist_root) or not resolved.is_file():
                raise AppError(
                    status_code=status.HTTP_404_NOT_FOUND,
                    code="NOT_FOUND",
                    message="Resource not found.",
                )
            cache_control = (
                "no-cache" if full_path in _NO_CACHE_ROOT_FILES else "public, max-age=86400"
            )
            return FileResponse(
                resolved,
                media_type=_media_type_for(resolved),
                headers={"Cache-Control": cache_control},
            )

        # SPA history fallback for client-side routes
        return FileResponse(
            index_path,
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-cache"},
        )

    app.router.routes.append(
        _NonApiSpaRoute("/", endpoint=serve_spa, methods=["GET", "HEAD"], include_in_schema=False)
    )
    app.router.routes.append(
        _NonApiSpaRoute(
            "/{full_path:path}",
            endpoint=serve_spa,
            methods=["GET", "HEAD"],
            include_in_schema=False,
        )
    )
