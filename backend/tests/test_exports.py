"""Tests for portable Decimal-exact JSON and formula-safe CSV ZIP export (M6 Stage 3)."""

from __future__ import annotations

import csv
import io
import json
import uuid
import zipfile
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import hash_password
from app.main import create_app
from app.modules.auth.models import User
from app.modules.exports.service import sanitize_csv_cell
from app.modules.scoring.models import DailyScore, TrackerScoreSnapshot
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings
from tests.conftest import TEST_JWT_SECRET, run_migrations_head

CSRF_HEADERS = {"X-Requested-With": "sankalpa-web"}


def _setup_owner(client: TestClient) -> tuple[dict[str, str], str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": "export-owner@example.com",
            "display_name": "Export Owner",
            "password": "StrongPassword123!",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 201
    data = resp.json()
    return (
        {"Authorization": f"Bearer {data['access_token']}", **CSRF_HEADERS},
        str(data["user"]["id"]),
    )


def _create_second_user(app_engine_session_factory, email: str) -> str:  # type: ignore[no-untyped-def]
    now = datetime.now(UTC)
    uid = uuid.uuid4()
    with app_engine_session_factory() as db:
        db.add(
            User(
                id=uid,
                email=email,
                display_name="Other User",
                password_hash=hash_password("OtherStrongPass123!"),
                is_active=True,
                role="user",
                created_at_utc=now,
                updated_at_utc=now,
            )
        )
        db.flush()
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
    return str(uid)


def test_csv_formula_injection_sanitization_and_negative_decimals() -> None:
    assert sanitize_csv_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert sanitize_csv_cell("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert sanitize_csv_cell("-1+1") == "'-1+1"
    assert sanitize_csv_cell("@SUM(1,2)") == "'@SUM(1,2)"
    assert sanitize_csv_cell("  =1+1") == "'  =1+1"
    assert sanitize_csv_cell("\t=1+1") == "'\t=1+1"
    assert sanitize_csv_cell("\r=1+1") == "'\r=1+1"
    assert sanitize_csv_cell("\n=1+1") == "'\n=1+1"
    assert sanitize_csv_cell(" \n=1+1") == "' \n=1+1"
    assert sanitize_csv_cell("\n+cmd") == "'\n+cmd"
    assert sanitize_csv_cell("normal text") == "normal text"
    assert sanitize_csv_cell(None) == ""

    # Pure negative decimal preserved on numeric columns, quoted on text columns
    assert sanitize_csv_cell("-42.50", is_numeric_column=True) == "-42.50"
    assert sanitize_csv_cell(Decimal("-12.3456"), is_numeric_column=True) == "-12.3456"
    assert sanitize_csv_cell("-42.50", is_numeric_column=False) == "'-42.50"


def test_export_json_csv_privacy_decimals_and_user_isolation(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "export_test.db"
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
            headers, owner_id = _setup_owner(client)

            # Standard tracker with exact Decimal & formula-injection note
            std_tr = client.post(
                "/api/v1/trackers",
                json={
                    "name": "Expenses",
                    "entry_mode": "multi_entry",
                    "tracking_mode": "manual_input",
                    "visibility": "standard",
                    "schedule_json": {"type": "daily"},
                    "status_config_json": {"mode": "any_entry"},
                },
                headers=headers,
            )
            assert std_tr.status_code == 201
            std_id = std_tr.json()["id"]
            assert (
                client.post(
                    f"/api/v1/trackers/{std_id}/fields",
                    json={
                        "field_key": "amount",
                        "label": "Amount",
                        "field_type": "currency",
                        "is_primary_metric": True,
                        "aggregation_mode": "sum",
                        "validation_json": {"currency_code": "INR", "decimal_places": 2},
                    },
                    headers=headers,
                ).status_code
                == 201
            )
            assert (
                client.post(
                    f"/api/v1/trackers/{std_id}/entries",
                    json={
                        "record_date": "2026-12-20",
                        "values_json": {"amount": "1234.56"},
                        "notes": '=HYPERLINK("http://evil")',
                    },
                    headers=headers,
                ).status_code
                == 201
            )

            # Private tracker + entry + deleted private tracker snapshot (is_private=True)
            priv_tr = client.post(
                "/api/v1/trackers",
                json={
                    "name": "SECRET_PRIVATE_HABIT",
                    "entry_mode": "single_daily",
                    "tracking_mode": "yes_no",
                    "visibility": "private",
                    "schedule_json": {"type": "daily"},
                    "status_config_json": {"mode": "boolean"},
                },
                headers=headers,
            )
            assert priv_tr.status_code == 201
            priv_id = priv_tr.json()["id"]
            assert (
                client.post(
                    f"/api/v1/trackers/{priv_id}/entries",
                    json={
                        "record_date": "2026-12-20",
                        "values_json": {"achieved": True},
                        "notes": "PRIVATE_NOTE_DO_NOT_LEAK",
                    },
                    headers=headers,
                ).status_code
                == 201
            )

            # Seed an orphaned private snapshot (tracker_id=None, is_private=True)
            # and a second user's data
            with app.state.session_factory() as db:
                ds_id = uuid.uuid4()
                db.add(
                    DailyScore(
                        id=ds_id,
                        user_id=uuid.UUID(owner_id),
                        record_date=date(2026, 12, 20),
                        formula_version="v2.0.0",
                        total_score=Decimal("82.50"),
                        coverage_pct=Decimal("100.00"),
                        min_coverage_pct_snapshot=Decimal("50.00"),
                        active_trackers_count=1,
                        scheduled_scored_count=1,
                        is_valid_day=True,
                        missing_policy_used="normalize_active",
                        config_snapshot_json={},
                        is_current=True,
                        computed_at_utc=datetime.now(UTC),
                    )
                )
                db.flush()
                db.add(
                    TrackerScoreSnapshot(
                        id=uuid.uuid4(),
                        daily_score_id=ds_id,
                        user_id=uuid.UUID(owner_id),
                        tracker_id=None,
                        tracker_name_snapshot="DELETED_PRIVATE_TRACKER",
                        weight_snapshot=Decimal("10.00"),
                        rule_type_snapshot="binary",
                        score=Decimal("10.00"),
                        data_status="logged",
                        inputs_snapshot_json={"is_private": True},
                    )
                )
                db.commit()

            other_id = _create_second_user(app.state.session_factory, "other@example.com")

            # 1) include_private=true without confirm_private=true -> 422
            unconfirmed = client.get(
                "/api/v1/export?format=json&include_private=true",
                headers=headers,
            )
            assert unconfirmed.status_code == 422
            assert unconfirmed.json()["error"]["code"] == "PRIVATE_EXPORT_CONFIRMATION_REQUIRED"

            # 2) Default JSON export excludes credentials, private trackers & other users
            json_resp = client.get("/api/v1/export?format=json", headers=headers)
            assert json_resp.status_code == 200
            assert json_resp.headers["cache-control"] == "no-store"
            assert "attachment;" in json_resp.headers["content-disposition"]
            assert ".json" in json_resp.headers["content-disposition"]
            raw_json = json_resp.text
            assert "password_hash" not in raw_json or "always_excluded" in raw_json
            data = json_resp.json()
            assert "password_hash" not in data["profile"]
            assert "vault_passcode_hash" not in data["settings"]
            assert "vault_kdf_salt" not in data["settings"]
            assert "auth_sessions" not in data
            assert "password_reset_tokens" not in data
            assert other_id not in raw_json
            assert "SECRET_PRIVATE_HABIT" not in raw_json
            assert "PRIVATE_NOTE_DO_NOT_LEAK" not in raw_json
            assert "DELETED_PRIVATE_TRACKER" not in raw_json
            assert data["export_metadata"]["include_private"] is False
            assert data["tracker_entries"][0]["primary_numeric_value"] == "1234.5600"
            assert data["daily_scores"][0]["total_score"] == "82.50"

            # L-2: Legacy float settings remain JSON numbers while Decimal stays exact string
            targets = data["settings"]["targets_json"]
            assert isinstance(targets["study_productivity"]["deep_work_ratio_target"], float)
            assert targets["study_productivity"]["deep_work_ratio_target"] == 0.7
            assert isinstance(targets["nutrition"]["calories_tolerance_pct"], float)
            assert targets["nutrition"]["calories_tolerance_pct"] == 0.1
            assert isinstance(targets["personal_habits"]["core_habit_weight"], float)
            assert targets["personal_habits"]["core_habit_weight"] == 1.5
            assert targets["financial_discipline"]["daily_spend_target"] == "300.00"

            # 3) Explicit opt-in includes private trackers & private snapshots
            optin_resp = client.get(
                "/api/v1/export?format=json&include_private=true&confirm_private=true",
                headers=headers,
            )
            assert optin_resp.status_code == 200
            assert "SECRET_PRIVATE_HABIT" in optin_resp.text
            assert "PRIVATE_NOTE_DO_NOT_LEAK" in optin_resp.text
            assert "DELETED_PRIVATE_TRACKER" in optin_resp.text

            # 4) CSV ZIP export verifies metadata, exact decimal, and formula neutralization
            csv_resp = client.get("/api/v1/export?format=csv", headers=headers)
            assert csv_resp.status_code == 200
            assert csv_resp.headers["cache-control"] == "no-store"
            assert csv_resp.headers["content-type"] == "application/zip"
            with zipfile.ZipFile(io.BytesIO(csv_resp.content)) as zf:
                names = set(zf.namelist())
                assert "export_metadata.json" in names
                assert "tracker_entries.csv" in names
                assert "trackers.csv" in names
                assert "auth_sessions.csv" not in names
                meta = json.loads(zf.read("export_metadata.json").decode("utf-8"))
                assert meta["csv_formula_protection"] == "leading_quote_neutralization"
                entries_csv = zf.read("tracker_entries.csv").decode("utf-8")
                rows = list(csv.DictReader(io.StringIO(entries_csv)))
                assert len(rows) == 1
                assert rows[0]["primary_numeric_value"] == "1234.5600"
                assert rows[0]["notes"].startswith("'=HYPERLINK")
                assert "PRIVATE_NOTE_DO_NOT_LEAK" not in entries_csv
    finally:
        app.state.engine.dispose()
