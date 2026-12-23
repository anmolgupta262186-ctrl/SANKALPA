"""Tests for safe single-origin SPA static serving and /api boundary (M6 Stage 1)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.conftest import TEST_JWT_SECRET, run_migrations_head


def _make_fake_dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!doctype html><html><body>SANKALPA_SPA_SHELL</body></html>",
        encoding="utf-8",
    )
    (assets / "app-abc123.js").write_text("console.log('ok');", encoding="utf-8")
    (assets / "style-def456.css").write_text("body{background:#0b0d10}", encoding="utf-8")
    (dist / "favicon.svg").write_text(
        "<svg xmlns='http://www.w3.org/2000/svg'></svg>",
        encoding="utf-8",
    )
    (dist / "manifest.webmanifest").write_text('{"name":"SANKALPA"}', encoding="utf-8")
    (dist / "sw.js").write_text("// sw", encoding="utf-8")
    (dist / "registerSW.js").write_text("// register", encoding="utf-8")
    (dist / "workbox-9f8e7d.js").write_text("// workbox", encoding="utf-8")
    (dist / "pwa-192.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (dist / "apple-touch-icon.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (dist / "secret.txt").write_text("NOT_ALLOWLISTED", encoding="utf-8")
    return dist


def _make_settings(tmp_path: Path, dist_dir: Path) -> Settings:
    db_path = tmp_path / "data" / "spa_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path}",
        jwt_secret_key=TEST_JWT_SECRET,
        serve_frontend_dist=True,
        frontend_dist_dir=str(dist_dir),
        log_level="WARNING",
    )


def test_startup_fails_fast_when_dist_missing(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist"
    cfg = _make_settings(tmp_path, missing)
    with pytest.raises(RuntimeError, match="Frontend dist directory is invalid"):
        create_app(cfg)


def test_startup_fails_fast_when_index_html_missing(tmp_path: Path) -> None:
    empty_dist = tmp_path / "empty_dist"
    empty_dist.mkdir()
    cfg = _make_settings(tmp_path, empty_dist)
    with pytest.raises(RuntimeError, match="missing index.html"):
        create_app(cfg)


def test_spa_deep_links_assets_root_files_and_api_boundaries(tmp_path: Path) -> None:
    dist = _make_fake_dist(tmp_path)
    secret_outside = tmp_path / "host_secret.txt"
    secret_outside.write_text("TOP_SECRET", encoding="utf-8")
    (dist / "assets" / "escape.js").symlink_to(secret_outside)

    cfg = _make_settings(tmp_path, dist)
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            # Root and deep client routes return index.html with no-cache
            for spa_path in ("/", "/calendar", "/analytics", "/w/study", "/daily/2026-12-23"):
                resp = client.get(spa_path)
                assert resp.status_code == 200, spa_path
                assert "text/html" in resp.headers["content-type"]
                assert resp.headers["cache-control"] == "no-cache"
                assert "SANKALPA_SPA_SHELL" in resp.text

            # Hashed assets served with immutable caching
            js = client.get("/assets/app-abc123.js")
            assert js.status_code == 200
            assert "immutable" in js.headers["cache-control"]
            assert "console.log('ok');" in js.text

            # Missing asset returns JSON 404 (never index.html)
            missing_asset = client.get("/assets/missing-999.js")
            assert missing_asset.status_code == 404
            assert missing_asset.json()["error"]["code"] == "NOT_FOUND"

            # Allowlisted top-level files
            manifest = client.get("/manifest.webmanifest")
            assert manifest.status_code == 200
            assert "application/manifest+json" in manifest.headers["content-type"]
            assert manifest.headers["cache-control"] == "no-cache"

            sw = client.get("/sw.js")
            assert sw.status_code == 200
            assert sw.headers["cache-control"] == "no-cache"

            assert client.get("/registerSW.js").status_code == 200
            assert client.get("/workbox-9f8e7d.js").status_code == 200
            assert client.get("/favicon.svg").status_code == 200
            assert client.get("/pwa-192.png").status_code == 200
            assert client.get("/apple-touch-icon.png").status_code == 200

            # Non-allowlisted file in dist is NOT directly served
            non_allowlisted = client.get("/secret.txt")
            assert "NOT_ALLOWLISTED" not in non_allowlisted.text
            assert "SANKALPA_SPA_SHELL" in non_allowlisted.text

            # Symlink escaping dist_root blocked
            symlink_resp = client.get("/assets/escape.js")
            assert symlink_resp.status_code == 404
            assert "TOP_SECRET" not in symlink_resp.text

            # Encoded traversal attempts sent literally by httpx blocked with 404
            for bad_path in (
                "/%2e%2e/host_secret.txt",
                "/assets/%2e%2e/secret.txt",
                "/assets/..%5csecret.txt",
                "/assets/%2e%2e/%2e%2e/host_secret.txt",
            ):
                bad_resp = client.get(bad_path)
                assert bad_resp.status_code == 404, f"{bad_path} -> {bad_resp.status_code}"
                assert "TOP_SECRET" not in bad_resp.text
                assert "NOT_ALLOWLISTED" not in bad_resp.text

            # Verify direct raw ASGI path containing ".." is also blocked with 404
            import asyncio
            from collections.abc import MutableMapping
            from typing import Any

            async def _raw_get(raw_path: str) -> int:
                status_codes: list[int] = []
                scope: MutableMapping[str, Any] = {
                    "type": "http",
                    "asgi": {"version": "3.0"},
                    "http_version": "1.1",
                    "method": "GET",
                    "scheme": "http",
                    "path": raw_path,
                    "raw_path": raw_path.encode("latin-1"),
                    "query_string": b"",
                    "headers": [],
                    "client": ("127.0.0.1", 12345),
                    "server": ("127.0.0.1", 8000),
                }

                async def receive() -> MutableMapping[str, Any]:
                    return {"type": "http.request", "body": b"", "more_body": False}

                async def send(message: MutableMapping[str, Any]) -> None:
                    if message["type"] == "http.response.start":
                        status_codes.append(int(message["status"]))

                await app(scope, receive, send)
                return status_codes[0]

            assert asyncio.run(_raw_get("/assets/../secret.txt")) == 404
            assert asyncio.run(_raw_get("/assets/../../host_secret.txt")) == 404
            assert asyncio.run(_raw_get("/assets/bad\\file.js")) == 404
            assert asyncio.run(_raw_get("/assets/bad\x00file.js")) == 404

            # Strict /api boundary: 404 JSON for unknown routes, 405 for wrong method
            for api_path in ("/api", "/api/v1/nonexistent", "/api/other"):
                api_resp = client.get(api_path)
                assert api_resp.status_code == 404, api_path
                assert api_resp.json()["error"]["code"] == "NOT_FOUND"
                assert "SANKALPA_SPA_SHELL" not in api_resp.text

            post_resp = client.post("/api/v1/nonexistent")
            assert post_resp.status_code == 404
            assert post_resp.json()["error"]["code"] == "NOT_FOUND"

            method_resp = client.delete("/api/v1/health")
            assert method_resp.status_code == 405
            assert method_resp.json()["error"]["code"] == "METHOD_NOT_ALLOWED"
    finally:
        app.state.engine.dispose()
