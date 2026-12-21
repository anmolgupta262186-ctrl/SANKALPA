from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.cli.recover_account import build_parser, main
from app.core.config import Settings
from app.core.timezones import utc_now
from app.models.daily_record import DailyRecord
from app.modules.auth import repository as auth_repository
from app.modules.auth.models import AuthSession, User
from app.modules.settings.models import UserSettings

CSRF_HEADERS = {"X-Requested-With": "sankalpa-web"}
OLD_PASSWORD = "OldStrongPassword!1234"
NEW_PASSWORD = "NewStrongPassword!5678"


def _prompt_sequence(*values: str) -> Callable[[str], str]:
    items = iter(values)

    def _prompt(_prompt_text: str) -> str:
        return next(items)

    return _prompt


def _set_refresh_cookie(client: TestClient, token: str) -> None:
    client.cookies.clear()
    client.cookies.set(
        "sankalpa_refresh",
        token,
        domain="testserver.local",
        path="/api/v1/auth",
    )


def _setup_owner(client: TestClient) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": "Owner@Example.com",
            "display_name": "Test Owner",
            "password": OLD_PASSWORD,
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
    )
    assert resp.status_code == 201
    body: dict[str, Any] = resp.json()
    return str(body["access_token"]), str(body["user"]["id"])


def _login(client: TestClient, password: str = OLD_PASSWORD) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": password},
    )
    assert resp.status_code == 200
    return str(resp.json()["access_token"]), resp.cookies["sankalpa_refresh"]


def test_recover_account_updates_argon2id_preserves_data_and_revokes_all_sessions(
    migrated_client: TestClient,
    test_settings: Settings,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    setup_access, original_user_id = _setup_owner(migrated_client)
    patch_resp = migrated_client.patch(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {setup_access}"},
        json={"version": 1, "display_name": "Owner Kept", "currency": "USD"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["version"] == 2

    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    now = utc_now()
    with sf() as db:
        user_before = db.scalar(select(User))
        assert user_before is not None
        original_password_hash = user_before.password_hash
        before_updated_at = user_before.updated_at_utc

        daily = DailyRecord(
            user_id=user_before.id,
            record_date=date(2026, 12, 20),
            day_timezone="Asia/Kolkata",
            is_rest_day=True,
            created_at_utc=now,
            updated_at_utc=now,
            version=1,
        )
        db.add(daily)
        db.commit()
        daily_id = daily.id

    # Family 1 (setup session) + Family 2 (login + rotate) + Family 3 (independent login)
    access_fam2_old, refresh_fam2_old = _login(migrated_client)
    _set_refresh_cookie(migrated_client, refresh_fam2_old)
    rot_resp = migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS)
    assert rot_resp.status_code == 200
    access_fam2_new = str(rot_resp.json()["access_token"])
    refresh_fam2_new = rot_resp.cookies["sankalpa_refresh"]

    access_fam3, refresh_fam3 = _login(migrated_client)

    with caplog.at_level("DEBUG"):
        exit_code = main(
            ["--email", "  OWNER@Example.com  "],
            settings=test_settings,
            prompt_fn=_prompt_sequence(NEW_PASSWORD, NEW_PASSWORD),
        )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.err == ""
    assert "Revoked active sessions: 3" in captured.out
    assert "Restart SANKALPA" in captured.out
    assert "/login" in captured.out

    # Ensure secrets never appear in stdout, stderr, or logs
    combined_output = f"{captured.out}\n{captured.err}\n{caplog.text}"
    assert OLD_PASSWORD not in combined_output
    assert NEW_PASSWORD not in combined_output
    assert "$argon2id$" not in combined_output
    assert original_password_hash not in combined_output

    with sf() as db:
        users = db.scalars(select(User)).all()
        assert len(users) == 1
        user_after = users[0]
        assert str(user_after.id) == original_user_id
        assert user_after.email == "owner@example.com"
        assert user_after.display_name == "Owner Kept"
        assert user_after.password_hash != original_password_hash
        assert user_after.password_hash.startswith("$argon2id$")
        assert user_after.password_hash not in combined_output
        assert user_after.updated_at_utc >= before_updated_at

        settings_after = db.scalar(
            select(UserSettings).where(UserSettings.user_id == user_after.id)
        )
        assert settings_after is not None
        assert settings_after.version == 2
        assert settings_after.currency == "USD"

        daily_after = db.scalar(select(DailyRecord).where(DailyRecord.id == daily_id))
        assert daily_after is not None
        assert daily_after.user_id == user_after.id
        assert daily_after.record_date == date(2026, 12, 20)
        assert daily_after.is_rest_day is True

        sessions = db.scalars(select(AuthSession).where(AuthSession.user_id == user_after.id)).all()
        assert len(sessions) == 4  # 3 active + 1 previously rotated
        for sess in sessions:
            assert sess.revoked_at_utc is not None
        assert sum(1 for s in sessions if s.revoked_reason == "password_changed") == 3
        assert sum(1 for s in sessions if s.revoked_reason == "rotated") == 1

    # Every previously issued access token (pre- and post-rotation, all families) is rejected
    for old_access in (setup_access, access_fam2_old, access_fam2_new, access_fam3):
        assert (
            migrated_client.get(
                "/api/v1/auth/me", headers={"Authorization": f"Bearer {old_access}"}
            ).status_code
            == 401
        )
        assert (
            migrated_client.get(
                "/api/v1/settings", headers={"Authorization": f"Bearer {old_access}"}
            ).status_code
            == 401
        )

    # Every previously issued refresh token is rejected
    for old_refresh in (refresh_fam2_new, refresh_fam3):
        _set_refresh_cookie(migrated_client, old_refresh)
        assert migrated_client.post("/api/v1/auth/refresh", headers=CSRF_HEADERS).status_code == 401

    # Old password fails; new password logs in cleanly
    old_login = migrated_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": OLD_PASSWORD},
    )
    assert old_login.status_code == 401
    assert old_login.json()["error"]["code"] == "INVALID_CREDENTIALS"

    new_access, _new_refresh = _login(migrated_client, password=NEW_PASSWORD)
    me_resp = migrated_client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"}
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == original_user_id


def test_recover_account_unknown_email_exits_without_changes(
    migrated_client: TestClient,
    test_settings: Settings,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _setup_owner(migrated_client)
    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        user_before = db.scalar(select(User))
        assert user_before is not None
        original_hash = user_before.password_hash

    exit_code = main(
        ["--email", "unknown@example.com"],
        settings=test_settings,
        prompt_fn=lambda _prompt: pytest.fail("Should not prompt for unknown account"),
    )
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "No account found" in captured.err

    with sf() as db:
        users = db.scalars(select(User)).all()
        assert len(users) == 1
        assert users[0].password_hash == original_hash
        active = db.scalars(select(AuthSession).where(AuthSession.revoked_at_utc.is_(None))).all()
        assert len(active) == 1


def test_recover_account_inactive_user_rejected_without_changes(
    migrated_client: TestClient,
    test_settings: Settings,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _setup_owner(migrated_client)
    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        user = db.scalar(select(User))
        assert user is not None
        user.is_active = False
        original_hash = user.password_hash
        db.commit()

    exit_code = main(
        ["--email", "owner@example.com"],
        settings=test_settings,
        prompt_fn=lambda _prompt: pytest.fail("Should not prompt for inactive account"),
    )
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "inactive" in captured.err.lower()

    with sf() as db:
        user_after = db.scalar(select(User))
        assert user_after is not None
        assert user_after.password_hash == original_hash
        active = db.scalars(select(AuthSession).where(AuthSession.revoked_at_utc.is_(None))).all()
        assert len(active) == 1


@pytest.mark.parametrize(
    ("first_pw", "second_pw"),
    [
        ("ValidPassword!1234", "DifferentPassword!5"),
        ("", ""),
        ("", "ValidPassword!1234"),
        ("ValidPassword!1234", ""),
        ("Short!123", "Short!123"),
        ("A" * 129, "A" * 129),
    ],
)
def test_recover_account_rejects_mismatch_empty_and_length_bounds(
    migrated_client: TestClient,
    test_settings: Settings,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
    first_pw: str,
    second_pw: str,
) -> None:
    _setup_owner(migrated_client)
    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        user_before = db.scalar(select(User))
        assert user_before is not None
        original_hash = user_before.password_hash

    with caplog.at_level("DEBUG"):
        exit_code = main(
            ["--email", "owner@example.com"],
            settings=test_settings,
            prompt_fn=_prompt_sequence(first_pw, second_pw),
        )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    combined = f"{captured.out}\n{captured.err}\n{caplog.text}"
    if first_pw:
        assert first_pw not in combined
    if second_pw:
        assert second_pw not in combined

    with sf() as db:
        user_after = db.scalar(select(User))
        assert user_after is not None
        assert user_after.password_hash == original_hash
        active = db.scalars(select(AuthSession).where(AuthSession.revoked_at_utc.is_(None))).all()
        assert len(active) == 1


def test_recover_account_cli_rejects_password_argument() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--email", "owner@example.com", "--password", "secret"])
    assert exc_info.value.code == 2


def test_recover_account_rolls_back_transaction_when_session_revocation_fails(
    migrated_client: TestClient,
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _setup_owner(migrated_client)
    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    with sf() as db:
        user_before = db.scalar(select(User))
        assert user_before is not None
        original_hash = user_before.password_hash

    def _boom(*_args: object, **_kwargs: object) -> int:
        raise RuntimeError("simulated revocation failure")

    monkeypatch.setattr(auth_repository, "revoke_all_user_sessions", _boom)

    exit_code = main(
        ["--email", "owner@example.com"],
        settings=test_settings,
        prompt_fn=_prompt_sequence(NEW_PASSWORD, NEW_PASSWORD),
    )
    captured = capsys.readouterr()
    assert exit_code == 1
    assert NEW_PASSWORD not in captured.err
    assert "simulated revocation failure" not in captured.err
    assert "No changes were saved" in captured.err

    with sf() as db:
        user_after = db.scalar(select(User))
        assert user_after is not None
        assert user_after.password_hash == original_hash
        active = db.scalars(select(AuthSession).where(AuthSession.revoked_at_utc.is_(None))).all()
        assert len(active) == 1

    # Old password still logs in; new password does not
    assert (
        migrated_client.post(
            "/api/v1/auth/login",
            json={"email": "owner@example.com", "password": OLD_PASSWORD},
        ).status_code
        == 200
    )
    assert (
        migrated_client.post(
            "/api/v1/auth/login",
            json={"email": "owner@example.com", "password": NEW_PASSWORD},
        ).status_code
        == 401
    )


def test_no_http_recovery_endpoint_or_new_migration_introduced(
    migrated_client: TestClient,
) -> None:
    api_paths = [
        route.path
        for route in migrated_client.app.routes  # type: ignore[attr-defined]
        if isinstance(route, APIRoute)
    ]
    for forbidden in ("recover", "reset", "forgot"):
        assert not any(forbidden in path.lower() for path in api_paths)

    resp = migrated_client.post(
        "/api/v1/auth/recover",
        json={"email": "owner@example.com", "password": NEW_PASSWORD},
    )
    assert resp.status_code == 404

    versions_dir = Path(__file__).resolve().parent.parent / "alembic" / "versions"
    migration_files = sorted(
        p.name for p in versions_dir.iterdir() if p.is_file() and p.name != "__init__.py"
    )
    assert migration_files == [
        "0001_initial_core_tables.py",
        "0002a_password_reset_tokens.py",
        "0002b_configurable_platform_core.py",
    ]
