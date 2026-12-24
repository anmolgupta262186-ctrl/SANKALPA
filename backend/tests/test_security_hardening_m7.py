"""M7 security hardening, headers, rate limiting, multi-user authz & PG DDL tests."""

from __future__ import annotations

import logging
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.dialects.postgresql.base import PGDialect
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateIndex, CreateTable

from app.core.config import Settings
from app.core.logging import SensitiveDataFilter, safe_tracker_log_context
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import hash_password
from app.core.timezones import utc_now
from app.main import create_app
from app.models.registry import Base
from app.modules.auth.models import User
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings
from tests.conftest import TEST_JWT_SECRET, run_migrations_head

CSRF = {"X-Requested-With": "sankalpa-web"}


def _build_prod_app(tmp_path: Path, **overrides: Any) -> tuple[TestClient, Path]:
    db_path = tmp_path / "prod_data" / "sankalpa.db"
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body>SANKALPA</body></html>",
        encoding="utf-8",
    )
    (dist_dir / "assets").mkdir(exist_ok=True)
    backup_dir = tmp_path / "backups"
    db_url = f"sqlite:///{db_path}"
    run_migrations_head(db_url)
    cfg = Settings(
        app_env=overrides.pop("app_env", "production"),
        database_url=db_url,
        jwt_secret_key=TEST_JWT_SECRET,
        serve_frontend_dist=True,
        frontend_dist_dir=str(dist_dir),
        backup_dir=str(backup_dir),
        cookie_secure=overrides.pop("cookie_secure", False),
        rate_limit_enabled=overrides.pop("rate_limit_enabled", True),
        openapi_docs_enabled=overrides.pop("openapi_docs_enabled", None),
        **overrides,
    )
    app = create_app(cfg)
    return TestClient(app), db_path


def _setup_owner(client: TestClient, email: str = "owner@example.com") -> dict[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": email,
            "display_name": "Owner",
            "password": "StrongPassword123!",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
        headers=CSRF,
    )
    assert resp.status_code == 201, resp.text
    token = str(resp.json()["access_token"])
    return {"Authorization": f"Bearer {token}", **CSRF}


def _create_second_user(
    client: TestClient,
    *,
    email: str = "userb@example.com",
    password: str = "SecondUserPass123!",
    role: str = "user",
) -> tuple[dict[str, str], uuid.UUID]:
    sf: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    now = utc_now()
    uid = uuid.uuid4()
    with sf() as db:
        db.add(
            User(
                id=uid,
                email=email,
                display_name="User B",
                password_hash=hash_password(password),
                is_active=True,
                role=role,
                last_login_at_utc=now,
                created_at_utc=now,
                updated_at_utc=now,
            )
        )
        db.add(
            UserSettings(
                user_id=uid,
                timezone="UTC",
                currency="USD",
                week_start_day=1,
                targets_json=build_default_targets().model_dump(mode="json"),
                active_formula_version="v1.0.0",
                scoring_missing_policy="normalize_active",
                scoring_min_coverage_pct=Decimal("50.00"),
                hide_private_mode=False,
                vault_enabled=False,
                vault_autolock_seconds=300,
                vault_include_restraint_signal=False,
                updated_at_utc=now,
                version=1,
            )
        )
        db.commit()
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers=CSRF,
    )
    assert login_resp.status_code == 200, login_resp.text
    token = str(login_resp.json()["access_token"])
    return {"Authorization": f"Bearer {token}", **CSRF}, uid


def test_owasp_security_headers_csp_and_no_hsts_on_http(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path, cookie_secure=False)
    for path in ("/api/v1/health", "/", "/calendar", "/api/v1/nonexistent"):
        resp = client.get(path)
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "DENY"
        assert resp.headers.get("Referrer-Policy") == "no-referrer"
        assert "camera=()" in resp.headers.get("Permissions-Policy", "")
        assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
        csp = resp.headers.get("Content-Security-Policy", "")
        assert "default-src 'self'" in csp
        assert "script-src 'self'" in csp
        assert "object-src 'none'" in csp
        assert "frame-ancestors 'none'" in csp
        assert "unsafe-eval" not in csp
        assert "fonts.googleapis.com" not in csp
        assert "Strict-Transport-Security" not in resp.headers


def test_hsts_enabled_only_when_cookie_secure(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path, cookie_secure=True)
    resp = client.get("/api/v1/health")
    assert "max-age=31536000" in resp.headers.get("Strict-Transport-Security", "")


def test_sensitive_endpoints_set_cache_control_no_store(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path)
    headers = _setup_owner(client)
    for path in (
        "/api/v1/setup/status",
        "/api/v1/auth/me",
        "/api/v1/auth/sessions",
        "/api/v1/backups",
        "/api/v1/export?format=json",
    ):
        resp = client.get(path, headers=headers)
        assert resp.status_code == 200, (path, resp.text)
        assert "no-store" in resp.headers.get("Cache-Control", "").lower()


def test_request_id_sanitization_rejects_control_and_whitespace(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path)
    ok_resp = client.get("/api/v1/health", headers={"X-Request-ID": "trace_123.abc-9"})
    assert ok_resp.headers["X-Request-ID"] == "trace_123.abc-9"

    bad_resp = client.get("/api/v1/health", headers={"X-Request-ID": "bad id; with spaces"})
    assert bad_resp.headers["X-Request-ID"].startswith("req_")


def test_openapi_docs_disabled_in_production_and_toggleable(tmp_path: Path) -> None:
    prod_client, _ = _build_prod_app(tmp_path / "p1", app_env="production")
    for doc_path in ("/docs", "/redoc", "/openapi.json"):
        r = prod_client.get(doc_path)
        # With SPA mounted, /docs falls back to HTML SPA rather than serving Swagger UI.
        # Verify openapi.json is NOT served as OpenAPI JSON.
        if doc_path == "/openapi.json":
            assert r.status_code == 200
            assert "application/json" not in r.headers.get("content-type", "")
        else:
            assert "swagger-ui" not in r.text.lower()
            assert "redoc" not in r.text.lower()

    # Without SPA serving, production returns strict 404 for OpenAPI routes
    db_path = tmp_path / "p2" / "db.sqlite"
    run_migrations_head(f"sqlite:///{db_path}")
    api_only_prod = TestClient(
        create_app(
            Settings(
                app_env="production",
                database_url=f"sqlite:///{db_path}",
                jwt_secret_key=TEST_JWT_SECRET,
                serve_frontend_dist=False,
            )
        )
    )
    for doc_path in ("/docs", "/redoc", "/openapi.json"):
        assert api_only_prod.get(doc_path).status_code == 404

    api_only_override = TestClient(
        create_app(
            Settings(
                app_env="production",
                openapi_docs_enabled=True,
                database_url=f"sqlite:///{db_path}",
                jwt_secret_key=TEST_JWT_SECRET,
                serve_frontend_dist=False,
            )
        )
    )
    assert api_only_override.get("/openapi.json").status_code == 200


def test_bounded_rate_limiter_eviction_and_retry_after() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60, max_keys=3)
    assert limiter.check_and_record("a")[0] is True
    assert limiter.check_and_record("a")[0] is True
    allowed, retry = limiter.check_and_record("a")
    assert allowed is False
    assert 1 <= retry <= 60

    limiter.check_and_record("b")
    limiter.check_and_record("c")
    limiter.check_and_record("d")
    assert len(limiter._hits) <= 3  # noqa: SLF001


def test_auth_login_and_sensitive_route_rate_limits(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path)
    headers = _setup_owner(client, email="ratelimit@example.com")

    # Failed login attempts trigger 429 with Retry-After after 10 failures
    for _ in range(10):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@example.com", "password": "WrongPassword!"},
            headers=CSRF,
        )
        assert resp.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit@example.com", "password": "StrongPassword123!"},
        headers=CSRF,
    )
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1

    # Clearing failed limiter allows login and resets cleanly
    client.app.state.login_failed_account_limiter.reset()  # type: ignore[attr-defined]
    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit@example.com", "password": "StrongPassword123!"},
        headers=CSRF,
    )
    assert ok.status_code == 200

    # Reset-password rate limiting returns 429 + Retry-After
    for _ in range(10):
        r = client.post(
            "/api/v1/auth/reset-password",
            json={"token": "x" * 32, "new_password": "NewStrongPassword123!"},
            headers=CSRF,
        )
        assert r.status_code == 400
    r_blocked = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "x" * 32, "new_password": "NewStrongPassword123!"},
        headers=CSRF,
    )
    assert r_blocked.status_code == 429
    assert int(r_blocked.headers["Retry-After"]) >= 1

    # Delete account rate limiting returns 429 + Retry-After after 5 attempts
    for _ in range(5):
        r = client.request(
            "DELETE",
            "/api/v1/account",
            json={
                "current_password": "WrongPassword!",
                "confirm_email": "ratelimit@example.com",
                "confirm_phrase": "DELETE MY ACCOUNT",
            },
            headers=headers,
        )
        assert r.status_code == 401
    d_blocked = client.request(
        "DELETE",
        "/api/v1/account",
        json={
            "current_password": "WrongPassword!",
            "confirm_email": "ratelimit@example.com",
            "confirm_phrase": "DELETE MY ACCOUNT",
        },
        headers=headers,
    )
    assert d_blocked.status_code == 429
    assert int(d_blocked.headers["Retry-After"]) >= 1


def test_multi_user_idor_formula_scoping_and_backup_admin_guard(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path)
    owner_headers = _setup_owner(client, email="owner@example.com")

    # Owner creates a per-user custom scoring formula version (M4 owner_user_id scoping)
    owner_formula = client.post(
        "/api/v1/scoring/formulas",
        json={
            "version": "v2.1.0-owner",
            "name": "Owner Custom Formula",
            "description": "Created by owner and scoped to owner_user_id",
            "rubric_definition_json": {
                "missing_policy": "normalize_active",
                "min_coverage_pct": "50.00",
            },
        },
        headers=owner_headers,
    )
    assert owner_formula.status_code == 201, owner_formula.text

    # Owner creates private workspace + private tracker
    ws_resp = client.post(
        "/api/v1/workspaces",
        json={"name": "Owner WS", "slug": "owner-ws"},
        headers=owner_headers,
    )
    assert ws_resp.status_code == 201
    ws_id = ws_resp.json()["id"]

    tr_resp = client.post(
        "/api/v1/trackers",
        json={
            "name": "UltraPrivateHabitName",
            "description": "UltraPrivateDescription",
            "workspace_id": ws_id,
            "entry_mode": "single_daily",
            "tracking_mode": "yes_no",
            "visibility": "private",
        },
        headers=owner_headers,
    )
    assert tr_resp.status_code == 201, tr_resp.text
    tr_id = tr_resp.json()["id"]

    # Add second non-admin user -> multi-user mode is now active
    user_b_headers, _ = _create_second_user(client, email="b@example.com", role="user")

    # Non-admin user B CANNOT access owner's resources (404)
    assert client.get(f"/api/v1/workspaces/{ws_id}", headers=user_b_headers).status_code == 404
    assert client.get(f"/api/v1/trackers/{tr_id}", headers=user_b_headers).status_code == 404
    assert client.delete(f"/api/v1/trackers/{tr_id}", headers=user_b_headers).status_code == 404

    # Non-admin user B CANNOT see or activate owner's custom formula version
    b_formulas = client.get("/api/v1/scoring/formulas", headers=user_b_headers).json()
    assert all(f["version"] != "v2.1.0-owner" for f in b_formulas)
    assert (
        client.post(
            "/api/v1/scoring/formulas/v2.1.0-owner/activate",
            headers=user_b_headers,
        ).status_code
        == 404
    )

    # Non-admin user B CANNOT access instance-wide backups in multi-user mode
    b_backup = client.get("/api/v1/backups", headers=user_b_headers)
    assert b_backup.status_code == 403
    assert b_backup.json()["error"]["code"] == "BACKUP_ADMIN_REQUIRED"

    # Admin user CAN access instance-wide backups in multi-user mode
    admin_headers, _ = _create_second_user(client, email="admin@example.com", role="admin")
    assert client.get("/api/v1/backups", headers=admin_headers).status_code == 200

    # Private tracker metadata never leaks into default list, overall calendar, or default export
    default_list = client.get("/api/v1/trackers", headers=owner_headers).json()
    assert all(t["id"] != tr_id for t in default_list)
    export_json = client.get("/api/v1/export?format=json", headers=owner_headers).text
    assert "UltraPrivateHabitName" not in export_json
    assert "UltraPrivateDescription" not in export_json

    # Log filter omits/redacts private tracker metadata conservatively
    ctx = safe_tracker_log_context(
        {
            "id": tr_id,
            "visibility": "private",
            "name": "UltraPrivateHabitName",
            "description": "UltraPrivateDescription",
        }
    )
    assert "UltraPrivateHabitName" not in str(ctx)
    assert "UltraPrivateDescription" not in str(ctx)

    ctx_kw = safe_tracker_log_context(
        {"id": tr_id, "visibility": "private"},
        name="UltraPrivateHabitName",
        description="UltraPrivateDescription",
    )
    assert ctx_kw["name"] == "[REDACTED]"
    assert ctx_kw["description"] == "[REDACTED]"

    filt = SensitiveDataFilter()
    rec = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="token=supersecretvalue123 private_tracker_name='UltraPrivateHabitName'",
        args=(),
        exc_info=None,
    )
    filt.filter(rec)
    assert "supersecretvalue123" not in rec.getMessage()
    assert "UltraPrivateHabitName" not in rec.getMessage()


def test_setup_change_password_login_ip_and_success_reset_rate_limits(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path)

    # /setup rate limit: 10 requests allowed (1x 201 + 9x 409), 11th returns 429 + Retry-After
    first = client.post(
        "/api/v1/setup",
        json={
            "email": "setup-rl@example.com",
            "display_name": "Setup Owner",
            "password": "StrongPassword123!",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
        headers=CSRF,
    )
    assert first.status_code == 201
    owner_headers = {"Authorization": f"Bearer {first.json()['access_token']}", **CSRF}

    for _ in range(9):
        dup = client.post(
            "/api/v1/setup",
            json={
                "email": "setup-rl@example.com",
                "display_name": "Setup Owner",
                "password": "StrongPassword123!",
                "timezone": "Asia/Kolkata",
                "currency": "INR",
                "week_start_day": 1,
            },
            headers=CSRF,
        )
        assert dup.status_code == 409

    setup_blocked = client.post(
        "/api/v1/setup",
        json={
            "email": "setup-rl@example.com",
            "display_name": "Setup Owner",
            "password": "StrongPassword123!",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
        headers=CSRF,
    )
    assert setup_blocked.status_code == 429
    assert setup_blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert int(setup_blocked.headers["Retry-After"]) >= 1

    # /auth/change-password rate limit: 10 attempts allowed (401), 11th returns 429 + Retry-After
    for _ in range(10):
        pw_resp = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "WrongCurrentPassword!",
                "new_password": "NewStrongPassword456!",
            },
            headers=owner_headers,
        )
        assert pw_resp.status_code == 401

    pw_blocked = client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "WrongCurrentPassword!",
            "new_password": "NewStrongPassword456!",
        },
        headers=owner_headers,
    )
    assert pw_blocked.status_code == 429
    assert pw_blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert int(pw_blocked.headers["Retry-After"]) >= 1

    # Successful login clears login_failed_account_limiter without manual reset
    for _ in range(9):
        bad = client.post(
            "/api/v1/auth/login",
            json={"email": "setup-rl@example.com", "password": "WrongPassword!"},
            headers=CSRF,
        )
        assert bad.status_code == 401

    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "setup-rl@example.com", "password": "StrongPassword123!"},
        headers=CSRF,
    )
    assert ok_login.status_code == 200

    # After successful login, 9 more failed attempts still return 401 (counter was cleared)
    for _ in range(9):
        bad_after = client.post(
            "/api/v1/auth/login",
            json={"email": "setup-rl@example.com", "password": "WrongPassword!"},
            headers=CSRF,
        )
        assert bad_after.status_code == 401

    tenth_fail = client.post(
        "/api/v1/auth/login",
        json={"email": "setup-rl@example.com", "password": "WrongPassword!"},
        headers=CSRF,
    )
    assert tenth_fail.status_code == 401

    eleventh_blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "setup-rl@example.com", "password": "WrongPassword!"},
        headers=CSRF,
    )
    assert eleventh_blocked.status_code == 429
    assert int(eleventh_blocked.headers["Retry-After"]) >= 1

    # login_ip_rate_limiter default cap is 60; verify IP limit fires across distinct emails
    ip_limiter: SlidingWindowRateLimiter = client.app.state.login_ip_rate_limiter  # type: ignore[attr-defined]
    assert ip_limiter._max_requests == 60  # noqa: SLF001
    ip_limiter.reset()
    client.app.state.login_failed_account_limiter.reset()  # type: ignore[attr-defined]
    ip_limiter._max_requests = 3  # noqa: SLF001
    for i in range(3):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": f"spray-{i}@example.com", "password": "WrongPassword!"},
            headers=CSRF,
        )
        assert r.status_code == 401
    ip_blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "spray-final@example.com", "password": "WrongPassword!"},
        headers=CSRF,
    )
    assert ip_blocked.status_code == 429
    assert ip_blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert int(ip_blocked.headers["Retry-After"]) >= 1


def test_rate_limit_disabled_allows_repeated_requests_and_skips_recording(tmp_path: Path) -> None:
    client, _ = _build_prod_app(tmp_path, rate_limit_enabled=False)

    # /setup > 10 attempts never 429
    first = client.post(
        "/api/v1/setup",
        json={
            "email": "norl@example.com",
            "display_name": "No RL",
            "password": "StrongPassword123!",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
        headers=CSRF,
    )
    assert first.status_code == 201
    owner_headers = {"Authorization": f"Bearer {first.json()['access_token']}", **CSRF}
    for _ in range(12):
        r = client.post(
            "/api/v1/setup",
            json={
                "email": "norl@example.com",
                "display_name": "No RL",
                "password": "StrongPassword123!",
                "timezone": "Asia/Kolkata",
                "currency": "INR",
                "week_start_day": 1,
            },
            headers=CSRF,
        )
        assert r.status_code == 409

    # /auth/login > 10 failed attempts never 429 and do not record into failed_limiter
    for _ in range(12):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "norl@example.com", "password": "WrongPassword!"},
            headers=CSRF,
        )
        assert r.status_code == 401
    failed_limiter: SlidingWindowRateLimiter = client.app.state.login_failed_account_limiter  # type: ignore[attr-defined]
    assert failed_limiter._hits == {}  # noqa: SLF001

    # /auth/reset-password > 10 attempts never 429
    for _ in range(12):
        r = client.post(
            "/api/v1/auth/reset-password",
            json={"token": "x" * 32, "new_password": "NewStrongPassword123!"},
            headers=CSRF,
        )
        assert r.status_code == 400

    # /auth/change-password > 10 attempts never 429
    for _ in range(12):
        r = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "WrongPassword!",
                "new_password": "NewStrongPassword456!",
            },
            headers=owner_headers,
        )
        assert r.status_code == 401

    # DELETE /account > 5 attempts never 429
    for _ in range(7):
        r = client.request(
            "DELETE",
            "/api/v1/account",
            json={
                "current_password": "WrongPassword!",
                "confirm_email": "norl@example.com",
                "confirm_phrase": "DELETE MY ACCOUNT",
            },
            headers=owner_headers,
        )
        assert r.status_code == 401

    # /auth/forgot-password with email recovery enabled > 10 attempts never 429 and skips recording
    class _NoopEmailProvider:
        def send(self, message: object) -> None:
            return None

    em_client, _ = _build_prod_app(
        tmp_path / "email_no_rl",
        rate_limit_enabled=False,
        email_recovery_enabled=True,
        resend_api_key="re_test_valid_key_1234567890",
        resend_from_email="SANKALPA <noreply@example.com>",
    )
    em_client.app.state.email_provider = _NoopEmailProvider()  # type: ignore[attr-defined]
    for _ in range(12):
        r = em_client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "unknown@example.com"},
            headers=CSRF,
        )
        assert r.status_code == 202
    reset_ip_limiter: SlidingWindowRateLimiter = em_client.app.state.reset_ip_rate_limiter  # type: ignore[attr-defined]
    assert reset_ip_limiter._hits == {}  # noqa: SLF001


def test_postgresql_16_dialect_ddl_dry_run() -> None:
    pg_dialect = PGDialect()  # type: ignore[no-untyped-call]
    tables = list(Base.metadata.sorted_tables)
    assert len(tables) == 20
    for table in tables:
        ddl = str(CreateTable(table).compile(dialect=pg_dialect))
        assert f"CREATE TABLE {table.name}" in ddl
        for index in table.indexes:
            idx_ddl = str(CreateIndex(index).compile(dialect=pg_dialect))
            assert "CREATE " in idx_ddl
