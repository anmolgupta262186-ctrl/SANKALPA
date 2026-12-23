"""Integration tests for formula versioning, immutability, recalculation, isolation & dashboard."""

import time
from datetime import date

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_formula_versioning_immutability_and_explicit_recalculation(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "sc_a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "sc_b@example.com")

    # System formulas v1.0.0 (preserved) and v2.0.0 present
    fms = migrated_client.get("/api/v1/scoring/formulas", headers=headers_a)
    assert fms.status_code == 200
    versions = {f["version"] for f in fms.json()}
    assert {"v1.0.0", "v2.0.0"}.issubset(versions)

    # Create two opted-in trackers
    study = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={
            "name": "Study",
            "entry_mode": "single_daily",
            "scoring_enabled": True,
            "scoring_weight": "20.00",
            "scoring_rule_type": "threshold_linear",
            "scoring_config_json": {"field_key": "minutes", "target": "240"},
            "fields": [
                {
                    "field_key": "minutes",
                    "label": "Minutes",
                    "field_type": "duration",
                    "unit": "min",
                    "is_required": True,
                    "is_primary_metric": True,
                    "aggregation_mode": "sum",
                }
            ],
        },
    ).json()
    workout = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={
            "name": "Workout",
            "tracking_mode": "yes_no",
            "entry_mode": "single_daily",
            "scoring_enabled": True,
            "scoring_weight": "20.00",
            "scoring_rule_type": "binary",
            "scoring_config_json": {"field_key": "achieved", "target_value": True},
        },
    ).json()

    # Log 120/240 min (5.00/10) on Study on 2026-12-20; Workout unlogged (50% cov = valid)
    r_ent = migrated_client.post(
        f"/api/v1/trackers/{study['id']}/entries",
        headers=headers_a,
        json={"record_date": "2026-12-20", "values_json": {"minutes": 120}},
    )
    assert r_ent.status_code == 201

    day_score = migrated_client.get("/api/v1/scoring/daily/2026-12-20", headers=headers_a).json()
    assert day_score["persisted"] is True
    assert day_score["formula_version"] == "v2.0.0"
    assert day_score["coverage_pct"] == "50.00"
    assert day_score["is_valid_day"] is True
    assert day_score["total_score"] == "50.00"

    # Unlogged day never invents a persisted score row
    unlogged = migrated_client.get("/api/v1/scoring/daily/2026-12-19", headers=headers_a).json()
    assert unlogged["persisted"] is False
    assert unlogged["total_score"] is None
    assert unlogged["is_valid_day"] is False

    # Create custom immutable formula v2.1.0 with zero_unlogged policy and 70% min coverage
    create_fm = migrated_client.post(
        "/api/v1/scoring/formulas",
        headers=headers_a,
        json={
            "version": "v2.1.0",
            "name": "Strict v2.1",
            "description": "Strict zero_unlogged policy with 70% min coverage.",
            "rubric_definition_json": {
                "missing_policy": "zero_unlogged",
                "min_coverage_pct": "70.00",
                "include_partial": True,
            },
            "activate": True,
        },
    )
    assert create_fm.status_code == 201

    # Duplicate version fails 409 (immutable)
    dup_fm = migrated_client.post(
        "/api/v1/scoring/formulas",
        headers=headers_a,
        json={
            "version": "v2.1.0",
            "name": "Overwrite Attempt",
            "description": "Should fail.",
            "rubric_definition_json": {"missing_policy": "normalize_active"},
        },
    )
    assert dup_fm.status_code == 409

    # User B cannot see or activate User A's custom formula v2.1.0
    fms_b = migrated_client.get("/api/v1/scoring/formulas", headers=headers_b).json()
    assert all(f["version"] != "v2.1.0" for f in fms_b)
    act_b = migrated_client.post("/api/v1/scoring/formulas/v2.1.0/activate", headers=headers_b)
    assert act_b.status_code == 404

    # Historical score on 2026-12-20 MUST stay unchanged after v2.1.0 activation or weight edit!
    migrated_client.patch(
        f"/api/v1/trackers/{study['id']}",
        headers=headers_a,
        json={"version": study["version"], "scoring_weight": "60.00"},
    )
    after_edit = migrated_client.get("/api/v1/scoring/daily/2026-12-20", headers=headers_a).json()
    assert after_edit["formula_version"] == "v2.0.0"
    assert after_edit["total_score"] == "50.00"

    # Explicit safe recalculation appends new snapshot & supersedes prior row (history preserved!)
    recalc = migrated_client.post(
        "/api/v1/scoring/recalculate",
        headers=headers_a,
        json={"from_date": "2026-12-20", "to_date": "2026-12-20", "formula_version": "v2.1.0"},
    )
    assert recalc.status_code == 200
    assert recalc.json()["superseded_count"] == 1
    assert recalc.json()["created_count"] == 1

    history = migrated_client.get(
        "/api/v1/scoring/daily/2026-12-20/history", headers=headers_a
    ).json()
    assert len(history) == 2
    curr = next(h for h in history if h["is_current"])
    prev = next(h for h in history if not h["is_current"])
    assert curr["formula_version"] == "v2.1.0"
    assert curr["coverage_pct"] == "75.00"  # 60 / (60 + 20)
    assert curr["total_score"] == "37.50"  # (5 * 60) / (10 * 80) * 100 under zero_unlogged
    assert prev["formula_version"] == "v2.0.0"
    assert prev["total_score"] == "50.00"

    # Rest day flag updates day score cleanly
    migrated_client.put(
        "/api/v1/calendar/day/2026-12-20/flags",
        headers=headers_a,
        json={"is_rest_day": True, "is_sick_or_travel_day": False, "zero_spend_confirmed": False},
    )
    rest_score = migrated_client.get("/api/v1/scoring/daily/2026-12-20", headers=headers_a).json()
    assert rest_score["total_score"] is None
    assert rest_score["is_valid_day"] is False

    # User B cannot read User A's score history
    b_score = migrated_client.get("/api/v1/scoring/daily/2026-12-20", headers=headers_b).json()
    assert b_score["persisted"] is False
    assert b_score["total_score"] is None

    # Deleting tracker permanently preserves immutable snapshots (tracker_id=None, name retained)
    del_r = migrated_client.delete(f"/api/v1/trackers/{study['id']}", headers=headers_a)
    assert del_r.status_code == 204
    after_del = migrated_client.get(
        "/api/v1/scoring/daily/2026-12-20/history", headers=headers_a
    ).json()
    deleted_snap = next(
        s for s in after_del[0]["tracker_snapshots"] if s["tracker_name_snapshot"] == "Study"
    )
    assert deleted_snap["tracker_id"] is None

    # Overlap warning check for duplicate template_key
    t1 = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={
            "name": "Habit A",
            "template_key": "starter.fitness_activity",
            "tracking_mode": "yes_no",
            "scoring_enabled": True,
        },
    ).json()
    t2 = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={
            "name": "Habit B",
            "template_key": "starter.fitness_activity",
            "tracking_mode": "yes_no",
            "scoring_enabled": False,
        },
    ).json()
    val = migrated_client.post(
        "/api/v1/scoring/validate-rule",
        headers=headers_a,
        json={
            "tracker_id": t2["id"],
            "scoring_rule_type": "binary",
            "scoring_config_json": {"field_key": "achieved", "target_value": True},
            "test_values": {"achieved": True},
        },
    )
    assert val.status_code == 200
    assert val.json()["preview_score"] == "10.00"
    assert len(val.json()["overlap_warnings"]) >= 1
    assert t1["id"] != t2["id"]
    assert workout["id"] is not None


def test_private_tracker_masking_timezone_and_dashboard_live_score(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "dash_sc@example.com", use_setup=True
    )
    priv = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "UltraPrivateHabitName",
            "visibility": "private",
            "tracking_mode": "yes_no",
            "scoring_enabled": True,
            "confirm_private_scoring": True,
        },
    ).json()

    today_str = migrated_client.get("/api/v1/dashboard/today", headers=headers).json()["today"]
    migrated_client.post(
        f"/api/v1/trackers/{priv['id']}/entries",
        headers=headers,
        json={"record_date": today_str, "values_json": {"achieved": True}},
    )

    # Enable hide_private_mode -> private tracker name & inputs masked in score breakdown
    s_cur = migrated_client.get("/api/v1/settings", headers=headers).json()
    migrated_client.patch(
        "/api/v1/settings",
        headers=headers,
        json={"version": s_cur["version"], "hide_private_mode": True},
    )

    t0 = time.perf_counter()
    dash_res = migrated_client.get("/api/v1/dashboard/today", headers=headers)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert dash_res.status_code == 200
    assert elapsed_ms < 500
    dash = dash_res.json()
    assert dash["today_score"]["total_score"] == "100.00"
    assert dash["today_score"]["coverage_pct"] == "100.00"
    snap = dash["today_score"]["tracker_snapshots"][0]
    assert snap["tracker_name_snapshot"] == "Private Tracker (opted in)"
    assert "UltraPrivateHabitName" not in str(dash)
    assert snap["tracker_id"] is None

    # Verify range endpoint returns valid score
    rng = migrated_client.get(
        f"/api/v1/scoring/range?from={today_str}&to={date.fromisoformat(today_str).isoformat()}",
        headers=headers,
    )
    assert rng.status_code == 200
    assert len(rng.json()) == 1


def test_historical_snapshot_masked_after_flip_to_private_and_half_configured_rule_rejected(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "flip_mask@example.com", use_setup=True
    )

    # Half-configured manual_input rule without scoring_config_json rejected 422
    half_cfg = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "HalfCfg",
            "entry_mode": "single_daily",
            "scoring_enabled": True,
            "scoring_rule_type": "threshold_linear",
            "fields": [
                {
                    "field_key": "minutes",
                    "label": "Minutes",
                    "field_type": "duration",
                    "unit": "min",
                    "is_required": True,
                    "is_primary_metric": True,
                    "aggregation_mode": "sum",
                }
            ],
        },
    )
    assert half_cfg.status_code == 422

    # Create standard opted-in tracker and persist a daily score snapshot
    std = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "LaterTurnedPrivateName",
            "visibility": "standard",
            "tracking_mode": "yes_no",
            "scoring_enabled": True,
        },
    ).json()
    migrated_client.post(
        f"/api/v1/trackers/{std['id']}/entries",
        headers=headers,
        json={"record_date": "2026-12-18", "values_json": {"achieved": True}},
    )

    # Flip tracker to private & enable hide_private_mode
    upd = migrated_client.patch(
        f"/api/v1/trackers/{std['id']}",
        headers=headers,
        json={"version": std["version"], "visibility": "private"},
    )
    assert upd.status_code == 200
    s_cur = migrated_client.get("/api/v1/settings", headers=headers).json()
    migrated_client.patch(
        "/api/v1/settings",
        headers=headers,
        json={"version": s_cur["version"], "hide_private_mode": True},
    )

    # Historical snapshot taken while standard must now be masked!
    hist = migrated_client.get("/api/v1/scoring/daily/2026-12-18", headers=headers).json()
    assert hist["persisted"] is True
    assert "LaterTurnedPrivateName" not in str(hist)
    snap = hist["tracker_snapshots"][0]
    assert snap["tracker_name_snapshot"] == "Private Tracker (opted in)"
    assert snap["tracker_id"] is None
