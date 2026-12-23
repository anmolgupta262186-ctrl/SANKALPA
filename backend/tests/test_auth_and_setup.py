import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core import security
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import create_access_token, hash_refresh_token, needs_password_rehash
from app.core.timezones import utc_now
from app.main import create_app
from app.modules.auth import service as auth_service
from app.modules.auth.models import AuthSession, User

CSRF_HEADERS = {"X-Requested-With": "sankalpa-web"}


def _set_refresh_cookie(client: TestClient, token: str) -> None:
    """Place the refresh cookie in the client's cookie jar without per-request cookies=."""
    client.cookies.clear()
    client.cookies.set(
        "sankalpa_refresh",
        token,
        domain="testserver.local",
        path="/api/v1/auth",
    )


def _setup_user(client: TestClient) -> dict[str, object]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": "Owner@Example.com",
            "display_name": "Test Owner",
            "password": "StrongPassword!1234",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
    )
    assert resp.status_code == 201
    return resp.json()  # type: ignore[no-any-return]


def _login_user(client: TestClient) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "StrongPassword!1234"},
    )
    assert resp.status_code == 200
    return str(resp.json()["access_token"]), resp.cookies["sankalpa_refresh"]


def test_setup_wizard_creates_argon2id_user_and_locks_repeat(
    migrated_client: TestClient,
) -> None:
    status_before = migrated_client.get("/api/v1/setup/status")
    assert status_before.status_code == 200
    assert status_before.json() == {"initialized": False}

    setup_resp = migrated_client.post(
        "/api/v1/setup",
        json={
            "email": "Owner@Example.com",
            "display_name": "Test Owner",
            "password": "StrongPassword!1234",
        },
    )
    assert setup_resp.status_code == 201
    body = setup_resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "owner@example.com"
    assert "password_hash" not in body["user"]

    raw_cookie = setup_resp.cookies.get("sankalpa_refresh")
    assert raw_cookie is not None
    set_cookie_header = setup_resp.headers["set-cookie"].lower()
    assert "httponly" in set_cookie_header
    assert "samesite=lax" in set_cookie_header
    assert "path=/api/v1/auth" in set_cookie_header

    # Confirm DB stores Argon2id password hash and SHA-256 refresh token hash only
    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        user = db.scalar(select(User))
        assert user is not None
        assert user.password_hash.startswith("$argon2id$")

        session_row = db.scalar(select(AuthSession))
        assert session_row is not None
        assert session_row.token_hash == hash_refresh_token(raw_cookie)
        assert session_row.token_hash != raw_cookie

    status_after = migrated_client.get("/api/v1/setup/status")
    assert status_after.json() == {"initialized": True}

    repeat_resp = migrated_client.post(
        "/api/v1/setup",
        json={
            "email": "second@example.com",
            "display_name": "Attacker",
            "password": "AnotherStrongPassword!9",
        },
    )
    assert repeat_resp.status_code == 409
    assert repeat_resp.json()["error"]["code"] == "SETUP_ALREADY_COMPLETED"


def test_login_and_auth_guards(migrated_client: TestClient) -> None:
    _setup_user(migrated_client)

    assert migrated_client.get("/api/v1/auth/me").status_code == 401
    assert migrated_client.get("/api/v1/settings").status_code == 401

    bad_pw = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "wrong-password"},
    )
    assert bad_pw.status_code == 401
    assert bad_pw.json()["error"]["code"] == "INVALID_CREDENTIALS"

    bad_email = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "StrongPassword!1234"},
    )
    assert bad_email.status_code == 401

    good = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "OWNER@example.com", "password": "StrongPassword!1234"},
    )
    assert good.status_code == 200
    access_token = good.json()["access_token"]

    me = migrated_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "owner@example.com"


def test_refresh_requires_csrf_header_and_rotates_token(
    migrated_client: TestClient,
) -> None:
    _setup_user(migrated_client)
    access_1, token_1 = _login_user(migrated_client)
    _set_refresh_cookie(migrated_client, token_1)

    # Missing CSRF header rejected
    no_csrf = migrated_client.post("/api/v1/auth/refresh")
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "CSRF_HEADER_MISSING"

    # Valid refresh rotates token and links lineage
    refresh_resp = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert refresh_resp.status_code == 200
    access_2 = refresh_resp.json()["access_token"]
    token_2 = refresh_resp.cookies["sankalpa_refresh"]
    assert token_2 != token_1

    # Normal rotation preserves valid active access tokens (SEC-M1)
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"}
        ).status_code
        == 200
    )
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 200
    )

    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        s1 = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(token_1))
        )
        s2 = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(token_2))
        )
        assert s1 is not None and s2 is not None
        assert s1.revoked_reason == "rotated"
        assert s1.replaced_by_session_id == s2.id
        assert s1.family_id == s2.family_id
        assert s2.revoked_at_utc is None


def test_refresh_token_reuse_revokes_entire_family(
    migrated_client: TestClient,
) -> None:
    _setup_user(migrated_client)
    other_access, _other_token = _login_user(migrated_client)
    access_1, token_1 = _login_user(migrated_client)

    _set_refresh_cookie(migrated_client, token_1)
    r1 = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert r1.status_code == 200
    access_2 = str(r1.json()["access_token"])
    token_2 = r1.cookies["sankalpa_refresh"]

    # Replay already-rotated token_1 -> reuse detected!
    _set_refresh_cookie(migrated_client, token_1)
    reuse = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert reuse.status_code == 401
    assert reuse.json()["error"]["code"] == "REFRESH_TOKEN_REUSE_DETECTED"

    # Both access tokens from the compromised family must fail immediately (SEC-M1)
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"}
        ).status_code
        == 401
    )
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 401
    )

    # An unrelated independent session family for the same user stays valid
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {other_access}"}
        ).status_code
        == 200
    )

    # Legitimate successor token_2 must now ALSO be rejected (family revoked!)
    _set_refresh_cookie(migrated_client, token_2)
    after_reuse = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert after_reuse.status_code == 401

    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        s2 = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(token_2))
        )
        assert s2 is not None
        assert s2.revoked_reason == "reuse_detected"


def test_logout_revocation_persists_across_app_restart(
    migrated_client: TestClient,
    test_settings: Settings,
) -> None:
    _setup_user(migrated_client)
    access_1, token_1 = _login_user(migrated_client)

    _set_refresh_cookie(migrated_client, token_1)
    refresh_resp = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert refresh_resp.status_code == 200
    access_2 = str(refresh_resp.json()["access_token"])
    token_2 = refresh_resp.cookies["sankalpa_refresh"]

    # Access tokens work before logout
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 200
    )
    assert (
        migrated_client.get(
            "/api/v1/settings", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 200
    )

    _set_refresh_cookie(migrated_client, token_2)
    logout_no_csrf = migrated_client.post("/api/v1/auth/logout")
    assert logout_no_csrf.status_code == 403

    logout_resp = migrated_client.post("/api/v1/auth/logout", headers=CSRF_HEADERS)
    assert logout_resp.status_code == 204

    # Both current and pre-rotation access tokens fail immediately with 401 (SEC-M1)
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 401
    )
    assert (
        migrated_client.get(
            "/api/v1/settings", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 401
    )
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"}
        ).status_code
        == 401
    )

    # Spin up a completely fresh app instance against the same SQLite DB
    restarted_app = create_app(test_settings)
    try:
        with TestClient(restarted_app, raise_server_exceptions=False) as restarted_client:
            _set_refresh_cookie(restarted_client, token_2)
            replay = restarted_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
            assert replay.status_code == 401
            assert replay.json()["error"]["code"] == "INVALID_REFRESH_TOKEN"
    finally:
        restarted_app.state.engine.dispose()


def test_expired_session_rejected_and_marked_expired(
    migrated_client: TestClient,
) -> None:
    _setup_user(migrated_client)
    access_token, token = _login_user(migrated_client)

    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        row = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(token))
        )
        assert row is not None
        row.expires_at_utc = utc_now() - timedelta(minutes=5)
        db.commit()

    # Access token backed by an expired session fails immediately (SEC-M1)
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"}
        ).status_code
        == 401
    )

    _set_refresh_cookie(migrated_client, token)
    resp = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "SESSION_EXPIRED"

    with sf() as db:
        row = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(token))
        )
        assert row is not None
        assert row.revoked_reason == "expired"


def test_access_token_with_missing_session_id_is_rejected(
    migrated_client: TestClient,
) -> None:
    setup_data = _setup_user(migrated_client)
    user_id = uuid.UUID(str(setup_data["user"]["id"]))  # type: ignore[index]
    app_settings: Settings = migrated_client.app.state.settings  # type: ignore[attr-defined]

    orphan_token, _ = create_access_token(user_id, uuid.uuid4(), app_settings)
    resp = migrated_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {orphan_token}"},
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "INVALID_ACCESS_TOKEN"


@pytest.mark.parametrize(
    "bad_secret",
    [
        "REPLACE_WITH_AT_LEAST_32_CHARS_GENERATED_VIA_PYTHON_SECRETS",
        "changeme-please-rotate-this-token-0123456789",
        "change-me-development-jwt-secret-key-987654",
        "placeholder-secret-value-for-local-dev-1234",
        "your-secret-key-must-be-set-in-env-12345678",
        "a" * 40,
        "  " + "k9!zQ2#mL5$pR8@vT1&wX4^yB7*nD0" + "  ",
        "too-short-secret",
    ],
)
def test_rejects_placeholder_and_weak_jwt_secrets_without_leaking(
    bad_secret: str,
) -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(jwt_secret_key=bad_secret)
    error_text = str(exc_info.value)
    assert bad_secret.strip() not in error_text


def test_create_app_fails_startup_on_placeholder_jwt_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    placeholder = "REPLACE_WITH_AT_LEAST_32_CHARS_GENERATED_VIA_PYTHON_SECRETS"
    monkeypatch.setenv("JWT_SECRET_KEY", placeholder)
    get_settings.cache_clear()
    try:
        with pytest.raises(ValidationError) as exc_info:
            create_app()
        assert placeholder not in str(exc_info.value)
    finally:
        get_settings.cache_clear()


def test_login_unknown_email_runs_dummy_argon2id_verification(
    migrated_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert not needs_password_rehash(security._DUMMY_PASSWORD_HASH)
    _setup_user(migrated_client)

    calls: list[str] = []
    real_dummy = security.verify_dummy_password

    def _spy_dummy(plain_password: str) -> None:
        calls.append(plain_password)
        real_dummy(plain_password)

    monkeypatch.setattr(auth_service, "verify_dummy_password", _spy_dummy)

    bad_pw = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "wrong-password"},
    )
    bad_email = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.com", "password": "wrong-password"},
    )

    assert len(calls) == 1
    assert bad_pw.status_code == 401
    assert bad_email.status_code == 401
    assert bad_pw.json()["error"]["code"] == bad_email.json()["error"]["code"]
    assert bad_pw.json()["error"]["message"] == bad_email.json()["error"]["message"]


def test_concurrent_refresh_allows_exactly_one_success_and_revokes_family(
    migrated_client: TestClient,
) -> None:
    _setup_user(migrated_client)
    _access_1, raw_refresh = _login_user(migrated_client)
    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    app_settings: Settings = migrated_client.app.state.settings  # type: ignore[attr-defined]

    worker_count = 5
    barrier = threading.Barrier(worker_count)

    def _attempt_refresh(_idx: int) -> tuple[str, str | None, str | None]:
        barrier.wait()
        with sf() as db:
            try:
                tok_resp, new_refresh = auth_service.refresh_session(
                    db,
                    raw_refresh,
                    app_settings,
                    user_agent="concurrent-test",
                    ip_address="127.0.0.1",
                )
                return ("ok", tok_resp.access_token, new_refresh)
            except AppError as exc:
                return (exc.code, None, None)

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        results = list(executor.map(_attempt_refresh, range(worker_count)))

    successes = [r for r in results if r[0] == "ok"]
    reuses = [r for r in results if r[0] == "REFRESH_TOKEN_REUSE_DETECTED"]
    assert len(successes) == 1
    assert len(reuses) == worker_count - 1

    _, winner_access, winner_refresh = successes[0]
    assert winner_access is not None and winner_refresh is not None

    # Original rotated token has exactly one successor, which is revoked by reuse_detected
    with sf() as db:
        s1 = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(raw_refresh))
        )
        assert s1 is not None
        assert s1.revoked_reason == "rotated"
        family_rows = db.scalars(
            select(AuthSession).where(AuthSession.family_id == s1.family_id)
        ).all()
        assert len(family_rows) == 2
        successors = [r for r in family_rows if r.id != s1.id]
        assert len(successors) == 1
        assert s1.replaced_by_session_id == successors[0].id
        assert successors[0].revoked_reason == "reuse_detected"

    # Winner's access and refresh tokens are both rejected due to family revocation
    assert (
        migrated_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {winner_access}"}
        ).status_code
        == 401
    )
    _set_refresh_cookie(migrated_client, winner_refresh)
    replay_winner = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert replay_winner.status_code == 401
