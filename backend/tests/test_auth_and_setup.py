from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.security import hash_refresh_token
from app.core.timezones import utc_now
from app.main import create_app
from app.modules.auth.models import AuthSession, User

CSRF_HEADERS = {"X-Requested-With": "sankalpa-web"}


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
    login_resp = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "StrongPassword!1234"},
    )
    token_1 = login_resp.cookies["sankalpa_refresh"]

    # Missing CSRF header rejected
    no_csrf = migrated_client.post("/api/v1/auth/refresh", cookies={"sankalpa_refresh": token_1})
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "CSRF_HEADER_MISSING"

    # Valid refresh rotates token and links lineage
    refresh_resp = migrated_client.post(
        "/api/v1/auth/refresh",
        headers=CSRF_HEADERS,
        cookies={"sankalpa_refresh": token_1},
    )
    assert refresh_resp.status_code == 200
    token_2 = refresh_resp.cookies["sankalpa_refresh"]
    assert token_2 != token_1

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
    login_resp = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "StrongPassword!1234"},
    )
    token_1 = login_resp.cookies["sankalpa_refresh"]

    r1 = migrated_client.post(
        "/api/v1/auth/refresh",
        headers=CSRF_HEADERS,
        cookies={"sankalpa_refresh": token_1},
    )
    assert r1.status_code == 200
    token_2 = r1.cookies["sankalpa_refresh"]

    # Replay already-rotated token_1 -> reuse detected!
    reuse = migrated_client.post(
        "/api/v1/auth/refresh",
        headers=CSRF_HEADERS,
        cookies={"sankalpa_refresh": token_1},
    )
    assert reuse.status_code == 401
    assert reuse.json()["error"]["code"] == "REFRESH_TOKEN_REUSE_DETECTED"

    # Legitimate successor token_2 must now ALSO be rejected (family revoked!)
    after_reuse = migrated_client.post(
        "/api/v1/auth/refresh",
        headers=CSRF_HEADERS,
        cookies={"sankalpa_refresh": token_2},
    )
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
    login_resp = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "StrongPassword!1234"},
    )
    token = login_resp.cookies["sankalpa_refresh"]

    logout_no_csrf = migrated_client.post(
        "/api/v1/auth/logout",
        cookies={"sankalpa_refresh": token},
    )
    assert logout_no_csrf.status_code == 403

    logout_resp = migrated_client.post(
        "/api/v1/auth/logout",
        headers=CSRF_HEADERS,
        cookies={"sankalpa_refresh": token},
    )
    assert logout_resp.status_code == 204

    # Spin up a completely fresh app instance against the same SQLite DB
    restarted_app = create_app(test_settings)
    try:
        with TestClient(restarted_app, raise_server_exceptions=False) as restarted_client:
            replay = restarted_client.post(
                "/api/v1/auth/refresh",
                headers=CSRF_HEADERS,
                cookies={"sankalpa_refresh": token},
            )
            assert replay.status_code == 401
            assert replay.json()["error"]["code"] == "INVALID_REFRESH_TOKEN"
    finally:
        restarted_app.state.engine.dispose()


def test_expired_session_rejected_and_marked_expired(
    migrated_client: TestClient,
) -> None:
    _setup_user(migrated_client)
    login_resp = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "StrongPassword!1234"},
    )
    token = login_resp.cookies["sankalpa_refresh"]

    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        row = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(token))
        )
        assert row is not None
        row.expires_at_utc = utc_now() - timedelta(minutes=5)
        db.commit()

    resp = migrated_client.post(
        "/api/v1/auth/refresh",
        headers=CSRF_HEADERS,
        cookies={"sankalpa_refresh": token},
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "SESSION_EXPIRED"

    with sf() as db:
        row = db.scalar(
            select(AuthSession).where(AuthSession.token_hash == hash_refresh_token(token))
        )
        assert row is not None
        assert row.revoked_reason == "expired"
