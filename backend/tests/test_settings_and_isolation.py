import uuid
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
)
from app.core.timezones import utc_now
from app.modules.auth.models import AuthSession, User
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings


def _bootstrap_owner(client: TestClient) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": "alice@example.com",
            "display_name": "Alice",
            "password": "StrongPassword!1234",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return str(data["access_token"]), str(data["user"]["id"])


def test_settings_read_excludes_vault_secrets_and_updates_with_version(
    migrated_client: TestClient,
) -> None:
    token, _ = _bootstrap_owner(migrated_client)
    headers = {"Authorization": f"Bearer {token}"}

    read_resp = migrated_client.get("/api/v1/settings", headers=headers)
    assert read_resp.status_code == 200
    settings_data = read_resp.json()
    assert settings_data["version"] == 1
    assert settings_data["active_formula_version"] == "v1.0.0"
    assert settings_data["scoring_missing_policy"] == "normalize_active"
    assert settings_data["vault_include_restraint_signal"] is False
    assert "vault_passcode_hash" not in settings_data
    assert "vault_kdf_salt" not in settings_data
    assert settings_data["targets_json"]["financial_discipline"]["daily_spend_target"] == "300.00"

    updated_targets = settings_data["targets_json"]
    updated_targets["study_productivity"]["study_target_minutes"] = 300
    updated_targets["financial_discipline"]["daily_spend_target"] = "450.50"

    patch_resp = migrated_client.patch(
        "/api/v1/settings",
        headers=headers,
        json={
            "version": 1,
            "display_name": "Alice Updated",
            "timezone": "UTC",
            "currency": "usd",
            "hide_private_mode": True,
            "targets_json": updated_targets,
        },
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["version"] == 2
    assert patched["display_name"] == "Alice Updated"
    assert patched["timezone"] == "UTC"
    assert patched["currency"] == "USD"
    assert patched["hide_private_mode"] is True
    assert patched["targets_json"]["study_productivity"]["study_target_minutes"] == 300
    assert patched["targets_json"]["financial_discipline"]["daily_spend_target"] == "450.50"

    # Stale version must fail with 409 VERSION_CONFLICT
    stale = migrated_client.patch(
        "/api/v1/settings",
        headers=headers,
        json={"version": 1, "currency": "EUR"},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "VERSION_CONFLICT"


def test_settings_validation_rejects_bad_timezone_and_bounds(
    migrated_client: TestClient,
) -> None:
    token, _ = _bootstrap_owner(migrated_client)
    headers = {"Authorization": f"Bearer {token}"}

    bad_tz = migrated_client.patch(
        "/api/v1/settings",
        headers=headers,
        json={"version": 1, "timezone": "Not/A_Real_Zone"},
    )
    assert bad_tz.status_code == 422
    assert bad_tz.json()["error"]["code"] == "VALIDATION_ERROR"

    current = migrated_client.get("/api/v1/settings", headers=headers).json()
    bad_targets = current["targets_json"]
    bad_targets["nutrition"]["calories_target"] = -100
    bad_patch = migrated_client.patch(
        "/api/v1/settings",
        headers=headers,
        json={"version": 1, "targets_json": bad_targets},
    )
    assert bad_patch.status_code == 422


def test_settings_tenant_isolation_between_users(migrated_client: TestClient) -> None:
    alice_token, alice_id = _bootstrap_owner(migrated_client)
    sf: sessionmaker[Session] = migrated_client.app.state.session_factory  # type: ignore[attr-defined]
    app_settings = migrated_client.app.state.settings  # type: ignore[attr-defined]

    bob_id = uuid.uuid4()
    bob_session_id = uuid.uuid4()
    now = utc_now()
    with sf() as db:
        bob = User(
            id=bob_id,
            email="bob@example.com",
            display_name="Bob",
            password_hash=hash_password("BobStrongPassword!99"),
            is_active=True,
            role="user",
            created_at_utc=now,
            updated_at_utc=now,
        )
        bob_settings = UserSettings(
            user_id=bob_id,
            timezone="Europe/London",
            currency="GBP",
            week_start_day=1,
            targets_json=build_default_targets().model_dump(mode="json"),
            active_formula_version="v1.0.0",
            scoring_missing_policy="normalize_active",
            updated_at_utc=now,
            version=1,
        )
        bob_session = AuthSession(
            id=bob_session_id,
            user_id=bob_id,
            family_id=uuid.uuid4(),
            token_hash=hash_refresh_token(generate_refresh_token()),
            created_at_utc=now,
            last_used_at_utc=now,
            expires_at_utc=now + timedelta(days=14),
        )
        db.add(bob)
        db.flush()
        db.add_all([bob_settings, bob_session])
        db.commit()

    bob_token, _ = create_access_token(bob_id, bob_session_id, app_settings)

    alice_resp = migrated_client.get(
        "/api/v1/settings", headers={"Authorization": f"Bearer {alice_token}"}
    )
    bob_resp = migrated_client.get(
        "/api/v1/settings", headers={"Authorization": f"Bearer {bob_token}"}
    )
    assert alice_resp.json()["user_id"] == alice_id
    assert alice_resp.json()["currency"] == "INR"
    assert bob_resp.json()["user_id"] == str(bob_id)
    assert bob_resp.json()["currency"] == "GBP"

    # Mutating Alice must never touch Bob
    patch_alice = migrated_client.patch(
        "/api/v1/settings",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"version": 1, "currency": "JPY"},
    )
    assert patch_alice.status_code == 200
    bob_after = migrated_client.get(
        "/api/v1/settings", headers={"Authorization": f"Bearer {bob_token}"}
    )
    assert bob_after.json()["currency"] == "GBP"
    assert bob_after.json()["version"] == 1
