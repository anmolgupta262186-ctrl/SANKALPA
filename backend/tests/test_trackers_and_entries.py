"""Tests for standalone trackers, single_daily upsert, idempotency, locking & yes_no."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_standalone_tracker_single_daily_upsert_and_idempotency(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "u@example.com", use_setup=True
    )

    # Standalone tracker (workspace_id=None, Q4)
    r_trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Sleep",
            "entry_mode": "single_daily",
            "fields": [
                {
                    "field_key": "minutes",
                    "label": "Sleep Minutes",
                    "field_type": "duration",
                    "unit": "min",
                    "is_required": True,
                    "is_primary_metric": True,
                    "aggregation_mode": "latest",
                }
            ],
        },
    )
    assert r_trk.status_code == 201
    trk = r_trk.json()
    assert trk["workspace_id"] is None
    assert trk["scoring_enabled"] is False
    assert trk["rating_enabled"] is False

    # First POST creates (201)
    e1 = migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"minutes": 420},
            "client_entry_id": "offline-uuid-1",
        },
    )
    assert e1.status_code == 201

    # Duplicate client_entry_id returns existing (200) without creating new row
    e_dup = migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"minutes": 500},
            "client_entry_id": "offline-uuid-1",
        },
    )
    assert e_dup.status_code == 200
    assert e_dup.json()["id"] == e1.json()["id"]
    assert e_dup.json()["values_json"]["minutes"] == 420

    # Duplicate single_daily date upserts atomically and returns 200 OK (Q8)
    e_upsert = migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"minutes": 465}},
    )
    assert e_upsert.status_code == 200
    assert e_upsert.json()["id"] == e1.json()["id"]
    assert e_upsert.json()["values_json"]["minutes"] == 465

    # field_key and tracking_mode locked once entries exist
    field_id = trk["fields"][0]["id"]
    r_key_lock = migrated_client.patch(
        f"/api/v1/trackers/{trk['id']}/fields/{field_id}",
        headers=headers,
        json={"version": 1, "field_key": "renamed_minutes"},
    )
    assert r_key_lock.status_code == 409
    assert r_key_lock.json()["error"]["code"] == "FIELD_KEY_LOCKED"

    r_mode_lock = migrated_client.patch(
        f"/api/v1/trackers/{trk['id']}",
        headers=headers,
        json={"version": 1, "tracking_mode": "yes_no"},
    )
    assert r_mode_lock.status_code == 409
    assert r_mode_lock.json()["error"]["code"] == "TRACKING_MODE_LOCKED"


def test_yes_no_simple_binary_and_threshold_condition_xor_and_frozen_snapshot(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "yn@example.com", use_setup=True
    )

    # simple_binary forbids operator/target_value/unit
    assert (
        migrated_client.post(
            "/api/v1/trackers",
            headers=headers,
            json={
                "name": "Bad",
                "tracking_mode": "yes_no",
                "target_config_json": {"kind": "simple_binary", "operator": "lt"},
            },
        ).status_code
        == 422
    )

    # Valid simple_binary with nullable target_config_json
    sb = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={"name": "Worked Out?", "tracking_mode": "yes_no", "entry_mode": "single_daily"},
    )
    assert sb.status_code == 201
    sb_id = sb.json()["id"]
    assert any(f["field_key"] == "achieved" for f in sb.json()["fields"])

    # Reject observed_value on simple_binary
    r_obs = migrated_client.post(
        f"/api/v1/trackers/{sb_id}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"observed_value": "45"}},
    )
    assert r_obs.status_code == 422
    assert r_obs.json()["error"]["code"] == "OBSERVED_VALUE_UNSUPPORTED"

    # Valid direct answer
    r_sb_ok = migrated_client.post(
        f"/api/v1/trackers/{sb_id}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"achieved": True}},
    )
    assert r_sb_ok.status_code == 201
    assert r_sb_ok.json()["primary_boolean_value"] is True
    assert r_sb_ok.json()["values_json"]["evaluation_source"] == "direct_answer"
    assert "observed_value" not in r_sb_ok.json()["target_snapshot_json"]

    # threshold_condition yes_no
    tc = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Screen Time < 60m",
            "tracking_mode": "yes_no",
            "entry_mode": "multi_entry",
            "rating_enabled": True,
            "rating_config_json": {"rule_type": "binary", "scale_min": "0", "scale_max": "10"},
            "target_config_json": {
                "kind": "threshold_condition",
                "operator": "lt",
                "target_value": "60",
                "unit": "min",
                "condition_label": "Under 60 min",
            },
        },
    )
    assert tc.status_code == 201
    tc_data = tc.json()

    # Reject BOTH achieved & observed_value (XOR rule)
    r_ambig = migrated_client.post(
        f"/api/v1/trackers/{tc_data['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"achieved": True, "observed_value": "45"},
        },
    )
    assert r_ambig.status_code == 422
    assert r_ambig.json()["error"]["code"] == "AMBIGUOUS_TARGET_INPUT"

    # Log observed_value=45 -> achieved=True; storage split verified
    e1 = migrated_client.post(
        f"/api/v1/trackers/{tc_data['id']}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"observed_value": "45"}},
    ).json()
    assert e1["primary_boolean_value"] is True
    assert e1["values_json"]["observed_value"] == "45"
    assert e1["values_json"]["evaluation_source"] == "observed_value"
    assert "observed_value" not in e1["target_snapshot_json"]
    assert e1["target_snapshot_json"]["target_value"] == "60"

    # Log second entry on same day with direct False -> mixed_achieved (partial) day summary
    migrated_client.post(
        f"/api/v1/trackers/{tc_data['id']}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"achieved": False}},
    )
    day_sum = migrated_client.get(
        "/api/v1/calendar/day/2026-12-21/summaries", headers=headers
    ).json()
    tc_sum = next(s for s in day_sum["summaries"] if s["tracker_id"] == tc_data["id"])
    assert tc_sum["status_key"] == "mixed_achieved"
    assert tc_sum["status_kind"] == "partial"
    assert tc_sum["status_source"] == "entry"
    assert tc_sum["completion_ratio"] == "0.5000"
    assert tc_sum["computed_rating"] == "5.00"

    # Edit tracker target forward-only to < 30m, then edit e1.observed_value to 45 ->
    # MUST re-evaluate against FROZEN snapshot (< 60m -> still True!)
    migrated_client.patch(
        f"/api/v1/trackers/{tc_data['id']}",
        headers=headers,
        json={
            "version": 1,
            "target_config_json": {
                "kind": "threshold_condition",
                "operator": "lt",
                "target_value": "30",
                "unit": "min",
            },
        },
    )
    e1_patched = migrated_client.patch(
        f"/api/v1/entries/{e1['id']}",
        headers=headers,
        json={"version": 1, "values_json": {"observed_value": "45"}},
    ).json()
    assert e1_patched["primary_boolean_value"] is True
    assert e1_patched["target_snapshot_json"]["target_value"] == "60"
