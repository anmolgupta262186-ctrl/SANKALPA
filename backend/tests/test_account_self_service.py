"""Tests for M6 account self-service: password change, sessions, and hard deletion (Stage 4)."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import hash_refresh_token
from app.main import create_app
from app.modules.auth.models import PasswordResetToken
from tests.conftest import TEST_JWT_SECRET, run_migrations_head

CSRF_HEADERS = {"X-Requested-With": "sankalpa-web"}


def _setup_owner(client: TestClient) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": "owner@example.com",
            "display_name": "Owner",
            "password": "OldPassword123!",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 201
    data = resp.json()
    return str(data["access_token"]), str(data["user"]["id"])


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", **CSRF_HEADERS}


def _login_session(app, email: str, password: str, user_agent: str) -> tuple[str, dict[str, str]]:  # type: ignore[no-untyped-def]
    with TestClient(app) as c:
        resp = c.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
            headers={**CSRF_HEADERS, "User-Agent": user_agent},
        )
        assert resp.status_code == 200
        return str(resp.json()["access_token"]), dict(resp.cookies)


def test_change_password_revokes_others_reset_tokens_and_rotates_family(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "acct.db"
    cfg = Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path}",
        jwt_secret_key=TEST_JWT_SECRET,
        log_level="WARNING",
    )
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            old_token, user_id = _setup_owner(client)

            # Create a second session for the same user
            other_token, _other_cookies = _login_session(
                app, "owner@example.com", "OldPassword123!", "OtherBrowser/1.0"
            )

            # Seed an active password reset token
            with app.state.session_factory() as db:
                now = datetime.now(UTC)
                db.add(
                    PasswordResetToken(
                        id=uuid.uuid4(),
                        user_id=uuid.UUID(user_id),
                        token_hash=hash_refresh_token("raw-reset-token-example"),
                        created_at_utc=now,
                        expires_at_utc=now + timedelta(minutes=30),
                    )
                )
                db.commit()

            # Wrong current password -> 401
            bad_pw = client.post(
                "/api/v1/auth/change-password",
                json={"current_password": "WrongPassword123!", "new_password": "NewPassword456!"},
                headers=_auth_headers(old_token),
            )
            assert bad_pw.status_code == 401
            assert bad_pw.json()["error"]["code"] == "INVALID_CURRENT_PASSWORD"

            # Same password -> 422
            same_pw = client.post(
                "/api/v1/auth/change-password",
                json={"current_password": "OldPassword123!", "new_password": "OldPassword123!"},
                headers=_auth_headers(old_token),
            )
            assert same_pw.status_code == 422
            assert same_pw.json()["error"]["code"] == "SAME_PASSWORD"

            # Valid change succeeds and revokes other sessions
            ok = client.post(
                "/api/v1/auth/change-password",
                json={"current_password": "OldPassword123!", "new_password": "NewPassword456!"},
                headers=_auth_headers(old_token),
            )
            assert ok.status_code == 200
            new_token = ok.json()["access_token"]
            assert ok.json()["revoked_other_sessions"] == 1
            assert new_token != old_token

            # Old access token and other session access token are immediately rejected
            assert (
                client.get("/api/v1/auth/me", headers=_auth_headers(old_token)).status_code == 401
            )
            assert (
                client.get("/api/v1/auth/me", headers=_auth_headers(other_token)).status_code == 401
            )

            # New access token works
            assert (
                client.get("/api/v1/auth/me", headers=_auth_headers(new_token)).status_code == 200
            )

            # Active reset token was revoked
            with app.state.session_factory() as db:
                row = db.query(PasswordResetToken).one()
                assert row.revoked_at_utc is not None
                assert row.revoked_reason == "password_changed"

            # Login works only with new password
            assert (
                client.post(
                    "/api/v1/auth/login",
                    json={"email": "owner@example.com", "password": "OldPassword123!"},
                    headers=CSRF_HEADERS,
                ).status_code
                == 401
            )
            assert (
                client.post(
                    "/api/v1/auth/login",
                    json={"email": "owner@example.com", "password": "NewPassword456!"},
                    headers=CSRF_HEADERS,
                ).status_code
                == 200
            )
    finally:
        app.state.engine.dispose()


def test_session_listing_revoke_single_revoke_others_and_idor(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "sessions.db"
    cfg = Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path}",
        jwt_secret_key=TEST_JWT_SECRET,
        log_level="WARNING",
    )
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            tok_a, _uid = _setup_owner(client)
            tok_b, _ = _login_session(app, "owner@example.com", "OldPassword123!", "BrowserB/1.0")
            tok_c, _ = _login_session(app, "owner@example.com", "OldPassword123!", "BrowserC/1.0")

            listed = client.get("/api/v1/auth/sessions", headers=_auth_headers(tok_a))
            assert listed.status_code == 200
            sessions = listed.json()
            assert len(sessions) == 3
            assert all("token_hash" not in s for s in sessions)
            current = [s for s in sessions if s["is_current"]]
            assert len(current) == 1
            others = [s for s in sessions if not s["is_current"]]
            assert len(others) == 2

            # Revoke one other session
            one_id = others[0]["id"]
            assert (
                client.delete(
                    f"/api/v1/auth/sessions/{one_id}",
                    headers=_auth_headers(tok_a),
                ).status_code
                == 204
            )
            # Re-revoking returns 404
            assert (
                client.delete(
                    f"/api/v1/auth/sessions/{one_id}",
                    headers=_auth_headers(tok_a),
                ).status_code
                == 404
            )
            # Foreign random UUID returns 404
            assert (
                client.delete(
                    f"/api/v1/auth/sessions/{uuid.uuid4()}",
                    headers=_auth_headers(tok_a),
                ).status_code
                == 404
            )

            # Revoke remaining others
            rev_others = client.post(
                "/api/v1/auth/sessions/revoke-others",
                headers=_auth_headers(tok_a),
            )
            assert rev_others.status_code == 200
            assert rev_others.json()["revoked_count"] == 1
            assert client.get("/api/v1/auth/me", headers=_auth_headers(tok_b)).status_code == 401
            assert client.get("/api/v1/auth/me", headers=_auth_headers(tok_c)).status_code == 401
            assert client.get("/api/v1/auth/me", headers=_auth_headers(tok_a)).status_code == 200

            # Revoking current session invalidates it
            cur_id = current[0]["id"]
            assert (
                client.delete(
                    f"/api/v1/auth/sessions/{cur_id}",
                    headers=_auth_headers(tok_a),
                ).status_code
                == 204
            )
            assert client.get("/api/v1/auth/me", headers=_auth_headers(tok_a)).status_code == 401
    finally:
        app.state.engine.dispose()


def test_account_deletion_confirmation_cascade_and_vacuum(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "delete_me.db"
    cfg = Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path}",
        jwt_secret_key=TEST_JWT_SECRET,
        log_level="WARNING",
    )
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            token, _uid = _setup_owner(client)
            headers = _auth_headers(token)

            # Add user-owned workspace, tracker, and reflection
            assert (
                client.post(
                    "/api/v1/workspaces",
                    json={"name": "Owned WS", "slug": "owned-ws"},
                    headers=headers,
                ).status_code
                == 201
            )
            assert (
                client.put(
                    "/api/v1/reflections/daily/2026-12-23",
                    json={"wins_text": "Shipped M6", "mood_rating": 5},
                    headers=headers,
                ).status_code
                == 200
            )

            # Mismatched phrase -> 422
            bad_phrase = client.request(
                "DELETE",
                "/api/v1/account",
                json={
                    "current_password": "OldPassword123!",
                    "confirm_email": "owner@example.com",
                    "confirm_phrase": "delete my account",
                },
                headers=headers,
            )
            assert bad_phrase.status_code == 422
            assert bad_phrase.json()["error"]["code"] == "ACCOUNT_DELETE_CONFIRMATION_MISMATCH"

            # Wrong password -> 401
            bad_pw = client.request(
                "DELETE",
                "/api/v1/account",
                json={
                    "current_password": "WrongPassword!",
                    "confirm_email": "owner@example.com",
                    "confirm_phrase": "DELETE MY ACCOUNT",
                },
                headers=headers,
            )
            assert bad_pw.status_code == 401
            assert bad_pw.json()["error"]["code"] == "INVALID_CURRENT_PASSWORD"

            # Valid hard delete succeeds (204)
            deleted = client.request(
                "DELETE",
                "/api/v1/account",
                json={
                    "current_password": "OldPassword123!",
                    "confirm_email": "OWNER@example.com",
                    "confirm_phrase": "DELETE MY ACCOUNT",
                },
                headers=headers,
            )
            assert deleted.status_code == 204

            # Setup status resets to uninitialized; old token rejected
            assert client.get("/api/v1/setup/status").json()["initialized"] is False
            assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

        # Verify SQLite cascade, intact global rows, and quick_check after VACUUM
        with sqlite3.connect(str(db_path)) as conn:
            assert conn.execute("PRAGMA quick_check;").fetchall() == [("ok",)]
            assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
            assert conn.execute("SELECT COUNT(*) FROM workspaces").fetchone()[0] == 0
            assert conn.execute("SELECT COUNT(*) FROM reflections").fetchone()[0] == 0
            assert conn.execute("SELECT COUNT(*) FROM auth_sessions").fetchone()[0] == 0
            assert conn.execute("SELECT COUNT(*) FROM user_settings").fetchone()[0] == 0
            assert (
                conn.execute(
                    "SELECT COUNT(*) FROM tracker_templates WHERE scope='system_starter'"
                ).fetchone()[0]
                >= 1
            )
            assert conn.execute("SELECT COUNT(*) FROM scoring_formula_versions").fetchone()[0] >= 2
        wal_path = Path(f"{db_path}-wal")
        assert not wal_path.exists() or wal_path.stat().st_size == 0
    finally:
        app.state.engine.dispose()


def test_account_deletion_succeeds_even_if_compaction_fails(
    tmp_path: Path, monkeypatch: object
) -> None:
    """L-3: Post-deletion WAL checkpoint/VACUUM failure must not fail committed deletion."""
    import sqlite3 as _sqlite3

    import pytest

    assert isinstance(monkeypatch, pytest.MonkeyPatch)
    db_path = tmp_path / "data" / "delete_compaction_fail.db"
    cfg = Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path}",
        jwt_secret_key=TEST_JWT_SECRET,
        log_level="WARNING",
    )
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            token, _uid = _setup_owner(client)
            headers = _auth_headers(token)

            def _boom(_url: str, **_kwargs: object) -> object:
                raise _sqlite3.OperationalError("simulated lock during vacuum")

            monkeypatch.setattr(_sqlite3, "connect", _boom)

            deleted = client.request(
                "DELETE",
                "/api/v1/account",
                json={
                    "current_password": "OldPassword123!",
                    "confirm_email": "owner@example.com",
                    "confirm_phrase": "DELETE MY ACCOUNT",
                },
                headers=headers,
            )
            assert deleted.status_code == 204
            assert client.get("/api/v1/setup/status").json()["initialized"] is False
    finally:
        app.state.engine.dispose()
