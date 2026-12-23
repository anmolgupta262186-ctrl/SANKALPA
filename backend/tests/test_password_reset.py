"""Tests for optional email password recovery via Resend (ARD-13, Q2, Q3)."""

import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.email import EmailDeliveryError, EmailMessage, ResendEmailProvider
from app.core.timezones import utc_now
from app.main import create_app
from app.modules.auth.models import AuthSession, PasswordResetToken, User
from tests.conftest import TEST_JWT_SECRET, run_migrations_head


class _FakeEmailProvider:
    def __init__(self, *, fail: bool = False) -> None:
        self.sent: list[EmailMessage] = []
        self.fail = fail

    def send(self, message: EmailMessage) -> None:
        if self.fail:
            raise EmailDeliveryError("Email provider rejected request (status=503).")
        self.sent.append(message)


def _setup_user(client: TestClient, email: str = "owner@example.com") -> tuple[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": email,
            "display_name": "Owner",
            "password": "initial-strong-password-123",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return str(data["access_token"]), str(data["user"]["id"])


def _extract_reset_token(message: EmailMessage) -> str:
    for line in message.text.splitlines():
        if line.startswith("http"):
            qs = parse_qs(urlparse(line).query)
            return qs["token"][0]
    raise AssertionError("No reset URL found in email message")


def _enabled_settings(sqlite_db_path: Path, **overrides: object) -> Settings:
    params: dict[str, object] = {
        "app_env": "test",
        "database_url": f"sqlite:///{sqlite_db_path}",
        "jwt_secret_key": TEST_JWT_SECRET,
        "access_token_expire_minutes": 15,
        "refresh_token_expire_days": 14,
        "cookie_secure": False,
        "cors_origins": ["http://127.0.0.1:5173"],
        "log_level": "WARNING",
        "email_recovery_enabled": True,
        "email_provider": "resend",
        "resend_api_key": SecretStr("re_liveTestKey9876543210abcdef"),
        "resend_from_email": "noreply@sankalpa.local",
        "app_public_base_url": "https://app.sankalpa.example",
        "password_reset_token_expire_minutes": 30,
    }
    params.update(overrides)
    return Settings(**params)  # type: ignore[arg-type]


def test_config_rejects_placeholder_resend_key_when_enabled(sqlite_db_path: Path) -> None:
    with pytest.raises(ValidationError):
        _enabled_settings(sqlite_db_path, resend_api_key=SecretStr("re_placeholder_key_123456"))
    with pytest.raises(ValidationError):
        _enabled_settings(sqlite_db_path, resend_from_email="invalid-sender")
    with pytest.raises(ValidationError):
        _enabled_settings(sqlite_db_path, password_reset_token_expire_minutes=5)


def test_resend_provider_posts_expected_payload_and_sanitizes_errors() -> None:
    captured: list[httpx.Request] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={"id": "msg_1"})

    with httpx.Client(transport=httpx.MockTransport(_handler)) as http_client:
        provider = ResendEmailProvider(
            api_key="re_secretTestKey12345678",
            from_email="noreply@sankalpa.local",
            http_client=http_client,
        )
        provider.send(
            EmailMessage(
                to="owner@example.com",
                subject="Reset",
                text="Link here",
            )
        )
    assert len(captured) == 1
    assert str(captured[0].url) == "https://api.resend.com/emails"
    assert captured[0].headers["authorization"] == "Bearer re_secretTestKey12345678"

    def _fail_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="internal error re_secretTestKey12345678")

    with httpx.Client(transport=httpx.MockTransport(_fail_handler)) as http_client:
        provider = ResendEmailProvider(
            api_key="re_secretTestKey12345678",
            from_email="noreply@sankalpa.local",
            http_client=http_client,
        )
        with pytest.raises(EmailDeliveryError) as exc_info:
            provider.send(EmailMessage(to="a@b.com", subject="s", text="t"))
    assert "re_secretTestKey12345678" not in str(exc_info.value)


def test_disabled_email_recovery_returns_503_before_db_and_cli_hint(
    migrated_client: TestClient,
) -> None:
    status_resp = migrated_client.get("/api/v1/auth/recovery-status")
    assert status_resp.status_code == 200
    assert status_resp.json() == {"email_recovery_enabled": False}

    resp = migrated_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "anyone@example.com"},
    )
    assert resp.status_code == 503
    assert resp.headers.get("referrer-policy") == "no-referrer"
    body = resp.json()
    assert body["error"]["code"] == "EMAIL_RECOVERY_UNAVAILABLE"
    assert "recover_account" in body["error"]["message"]


def test_enabled_reset_lifecycle_hash_only_30m_ttl_host_safety_and_session_revocation(
    sqlite_db_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    settings = _enabled_settings(sqlite_db_path)
    run_migrations_head(settings.database_url)
    app = create_app(settings)
    fake_provider = _FakeEmailProvider()
    app.state.email_provider = fake_provider
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            access_token, _user_id = _setup_user(client, "owner@example.com")
            assert client.get("/api/v1/auth/recovery-status").json() == {
                "email_recovery_enabled": True
            }

            # Unknown email returns uniform 202 and sends nothing
            unknown_resp = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "nobody@example.com"},
            )
            assert unknown_resp.status_code == 202
            assert len(fake_provider.sent) == 0

            # Request with poisoned Host/Origin/X-Forwarded-Host headers
            with caplog.at_level(logging.INFO):
                ok_resp = client.post(
                    "/api/v1/auth/forgot-password",
                    json={"email": "owner@example.com"},
                    headers={
                        "Host": "evil.example.com",
                        "Origin": "https://evil.example.com",
                        "X-Forwarded-Host": "evil.example.com",
                    },
                )
            assert ok_resp.status_code == 202
            assert ok_resp.json()["message"] == unknown_resp.json()["message"]
            assert ok_resp.headers.get("referrer-policy") == "no-referrer"
            assert len(fake_provider.sent) == 1
            msg = fake_provider.sent[0]
            assert "https://app.sankalpa.example/reset-password?token=" in msg.text
            assert "evil.example.com" not in msg.text
            raw_token = _extract_reset_token(msg)
            assert raw_token not in caplog.text
            assert "re_liveTestKey9876543210abcdef" not in caplog.text

            # Verify DB stores SHA-256 hash only & 30-min TTL
            expected_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
            with Session(app.state.engine) as db:
                row = db.scalar(
                    select(PasswordResetToken).where(PasswordResetToken.token_hash == expected_hash)
                )
                assert row is not None
                assert row.token_hash != raw_token
                ttl_seconds = (row.expires_at_utc - row.created_at_utc).total_seconds()
                assert 1790 <= ttl_seconds <= 1810

            # Second request supersedes first token
            ok2 = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "owner@example.com"},
            )
            assert ok2.status_code == 202
            assert len(fake_provider.sent) == 2
            new_token = _extract_reset_token(fake_provider.sent[1])

            old_try = client.post(
                "/api/v1/auth/reset-password",
                json={"token": raw_token, "new_password": "new-strong-password-456"},
            )
            assert old_try.status_code == 400
            assert old_try.json()["error"]["code"] == "INVALID_OR_EXPIRED_RESET_TOKEN"

            # Consume valid token -> revokes all auth_sessions (access JWT & refresh cookie)
            reset_resp = client.post(
                "/api/v1/auth/reset-password",
                json={"token": new_token, "new_password": "new-strong-password-456"},
            )
            assert reset_resp.status_code == 200
            assert reset_resp.headers.get("referrer-policy") == "no-referrer"

            # Replay returns uniform 400
            replay_resp = client.post(
                "/api/v1/auth/reset-password",
                json={"token": new_token, "new_password": "another-strong-password-789"},
            )
            assert replay_resp.status_code == 400
            assert replay_resp.json()["error"]["code"] == "INVALID_OR_EXPIRED_RESET_TOKEN"

            # Old access JWT is immediately rejected
            me_resp = client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert me_resp.status_code == 401

            # Old refresh cookie cannot refresh
            with Session(app.state.engine) as db:
                sessions = db.scalars(select(AuthSession)).all()
                assert all(s.revoked_reason == "password_changed" for s in sessions)

            # New password logs in cleanly
            login_resp = client.post(
                "/api/v1/auth/login",
                json={"email": "owner@example.com", "password": "new-strong-password-456"},
            )
            assert login_resp.status_code == 200
    finally:
        app.state.engine.dispose()


def test_delivery_failure_still_returns_202_and_revokes_token(sqlite_db_path: Path) -> None:
    settings = _enabled_settings(sqlite_db_path)
    run_migrations_head(settings.database_url)
    app = create_app(settings)
    app.state.email_provider = _FakeEmailProvider(fail=True)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            _setup_user(client, "owner@example.com")
            resp = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "owner@example.com"},
            )
            assert resp.status_code == 202
            with Session(app.state.engine) as db:
                tokens = db.scalars(select(PasswordResetToken)).all()
                assert len(tokens) == 1
                assert tokens[0].revoked_reason == "delivery_failed"
                assert tokens[0].revoked_at_utc is not None
    finally:
        app.state.engine.dispose()


def test_concurrent_reset_replay_allows_only_one_success(sqlite_db_path: Path) -> None:
    settings = _enabled_settings(sqlite_db_path)
    run_migrations_head(settings.database_url)
    app = create_app(settings)
    fake_provider = _FakeEmailProvider()
    app.state.email_provider = fake_provider
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            _setup_user(client, "race@example.com")
            client.post("/api/v1/auth/forgot-password", json={"email": "race@example.com"})
            raw_token = _extract_reset_token(fake_provider.sent[0])

            def _attempt(_idx: int) -> int:
                with TestClient(app, raise_server_exceptions=False) as c:
                    r = c.post(
                        "/api/v1/auth/reset-password",
                        json={"token": raw_token, "new_password": "winner-password-12345"},
                    )
                    return int(r.status_code)

            with ThreadPoolExecutor(max_workers=2) as pool:
                codes = sorted(pool.map(_attempt, range(2)))
            assert codes == [200, 400]
    finally:
        app.state.engine.dispose()


def test_expired_token_inactive_user_and_rate_limit(sqlite_db_path: Path) -> None:
    settings = _enabled_settings(sqlite_db_path)
    run_migrations_head(settings.database_url)
    app = create_app(settings)
    fake_provider = _FakeEmailProvider()
    app.state.email_provider = fake_provider
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            _setup_user(client, "owner@example.com")
            client.post("/api/v1/auth/forgot-password", json={"email": "owner@example.com"})
            tok = _extract_reset_token(fake_provider.sent[0])
            th = hashlib.sha256(tok.encode("utf-8")).hexdigest()
            with Session(app.state.engine) as db:
                row = db.scalar(
                    select(PasswordResetToken).where(PasswordResetToken.token_hash == th)
                )
                assert row is not None
                row.expires_at_utc = utc_now() - timedelta(minutes=1)
                db.commit()
            assert (
                client.post(
                    "/api/v1/auth/reset-password",
                    json={"token": tok, "new_password": "new-strong-password-999"},
                ).status_code
                == 400
            )

            # Inactive user returns uniform 202 and sends zero emails
            with Session(app.state.engine) as db:
                u = db.scalar(select(User).where(User.email == "owner@example.com"))
                assert u is not None
                u.is_active = False
                db.commit()
            before = len(fake_provider.sent)
            r_inact = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "owner@example.com"},
            )
            assert r_inact.status_code == 202
            assert len(fake_provider.sent) == before

            # IP rate limit triggers 429 after 10 requests in window
            app.state.reset_ip_rate_limiter.reset()
            for _ in range(10):
                assert (
                    client.post(
                        "/api/v1/auth/forgot-password",
                        json={"email": "unknown@example.com"},
                    ).status_code
                    == 202
                )
            r_429 = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "unknown@example.com"},
            )
            assert r_429.status_code == 429
            assert r_429.json()["error"]["code"] == "RATE_LIMITED"
    finally:
        app.state.engine.dispose()
