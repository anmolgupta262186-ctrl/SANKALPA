"""Tests for private trackers isolation, default-exclusion, dashboard 422 & log safety (ARD-11)."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_private_tracker_isolation_and_log_redaction(
    migrated_app: FastAPI,
    migrated_client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "priv_a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "priv_b@example.com")

    with caplog.at_level(logging.INFO):
        priv_resp = migrated_client.post(
            "/api/v1/trackers",
            headers=headers_a,
            json={
                "name": "UltraPrivateHabitName",
                "description": "UltraPrivateDescription",
                "visibility": "private",
                "tracking_mode": "yes_no",
                "scoring_enabled": True,  # must be forced False without confirm_private_scoring
                "target_config_json": {
                    "kind": "threshold_condition",
                    "operator": "lt",
                    "target_value": "2",
                    "unit": "count",
                    "condition_label": "UltraPrivateConditionLabel",
                },
            },
        )
    assert priv_resp.status_code == 201
    priv = priv_resp.json()
    assert priv["scoring_enabled"] is False
    pid = priv["id"]

    # Log entry with sensitive note
    with caplog.at_level(logging.INFO):
        migrated_client.post(
            f"/api/v1/trackers/{pid}/entries",
            headers=headers_a,
            json={
                "record_date": "2026-12-21",
                "values_json": {"achieved": True},
                "notes": "UltraPrivateNoteText",
            },
        )

    for secret in (
        "UltraPrivateHabitName",
        "UltraPrivateDescription",
        "UltraPrivateConditionLabel",
        "UltraPrivateNoteText",
    ):
        assert secret not in caplog.text

    # Default GET /trackers excludes private trackers
    assert migrated_client.get("/api/v1/trackers", headers=headers_a).json() == []
    assert (
        len(migrated_client.get("/api/v1/trackers?include_private=true", headers=headers_a).json())
        == 1
    )
    assert (
        len(migrated_client.get("/api/v1/trackers?visibility=private", headers=headers_a).json())
        == 1
    )

    # Overall Calendar and Day Inspector strictly exclude private trackers
    month = migrated_client.get(
        "/api/v1/calendar/month?year=2026&month=12", headers=headers_a
    ).json()
    day21 = next(d for d in month["days"] if d["record_date"] == "2026-12-21")
    assert day21["logged_tracker_count"] == 0
    assert day21["status_kind"] == "unlogged"

    day_sum = migrated_client.get(
        "/api/v1/calendar/day/2026-12-21/summaries", headers=headers_a
    ).json()
    assert day_sum["summaries"] == []

    # Separate per-tracker calendar works for owner only (404 for User B)
    own_cal = migrated_client.get(
        f"/api/v1/trackers/{pid}/calendar/month?year=2026&month=12", headers=headers_a
    )
    assert own_cal.status_code == 200
    d21_priv = next(d for d in own_cal.json()["days"] if d["record_date"] == "2026-12-21")
    assert d21_priv["status_kind"] == "complete"

    assert (
        migrated_client.get(
            f"/api/v1/trackers/{pid}/calendar/month?year=2026&month=12", headers=headers_b
        ).status_code
        == 404
    )
    assert (
        migrated_client.get(
            f"/api/v1/trackers/{pid}/aggregations?period=daily&from=2026-12-21&to=2026-12-21",
            headers=headers_b,
        ).status_code
        == 404
    )

    # Dashboard widgets reject private tracker with 422
    r_wgt = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={"widget_type": "tracker_kpi", "config_json": {"tracker_id": pid}},
    )
    assert r_wgt.status_code == 422
    assert r_wgt.json()["error"]["code"] == "PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD"
