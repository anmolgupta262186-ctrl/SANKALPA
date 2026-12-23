"""Tests for deterministic daily summary wipe & rebuild parity (ARD-01, ARD-09, ARD-10, ARD-15)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_wipe_and_deterministic_rebuild_parity(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "reb@example.com", use_setup=True
    )

    trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Study",
            "entry_mode": "multi_entry",
            "rating_enabled": True,
            "rating_config_json": {
                "rule_type": "range_tiers",
                "field_key": "minutes",
                "scale_min": "0",
                "scale_max": "10",
                "tiers": [
                    {
                        "min": "0",
                        "max": "60",
                        "max_inclusive": True,
                        "rating": "5",
                        "label": "Warmup",
                        "status_kind": "partial",
                    },
                    {
                        "min": "61",
                        "max": None,
                        "max_inclusive": True,
                        "rating": "10",
                        "label": "Strong",
                        "status_kind": "complete",
                    },
                ],
            },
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
    tid = trk["id"]

    migrated_client.post(
        f"/api/v1/trackers/{tid}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"minutes": 45}},
    )
    migrated_client.post(
        f"/api/v1/trackers/{tid}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"minutes": 50}},
    )
    migrated_client.put(
        f"/api/v1/trackers/{tid}/calendar/marks/2026-12-22",
        headers=headers,
        json={"status_key": "neutral", "notes": "Break"},
    )
    migrated_client.put(
        "/api/v1/calendar/day/2026-12-23/flags",
        headers=headers,
        json={"is_rest_day": True},
    )

    before_21 = migrated_client.get(
        "/api/v1/calendar/day/2026-12-21/summaries", headers=headers
    ).json()["summaries"][0]
    before_22 = migrated_client.get(
        "/api/v1/calendar/day/2026-12-22/summaries", headers=headers
    ).json()["summaries"][0]
    before_23 = migrated_client.get(
        "/api/v1/calendar/day/2026-12-23/summaries", headers=headers
    ).json()["summaries"][0]
    assert before_21["aggregated_value"] == "95.0000"
    assert before_21["computed_rating"] == "10.00"
    assert before_21["field_aggregates_json"]["minutes"]["unit_snapshot"] == "min"
    assert before_22["status_source"] == "manual_mark"
    assert before_23["status_source"] == "exemption"

    reb = migrated_client.post(
        "/api/v1/calendar/rebuild",
        headers=headers,
        json={"from_date": "2026-12-01", "to_date": "2026-12-31"},
    )
    assert reb.status_code == 200
    assert reb.json()["rebuilt_rows"] == 3

    after_21 = migrated_client.get(
        "/api/v1/calendar/day/2026-12-21/summaries", headers=headers
    ).json()["summaries"][0]
    after_22 = migrated_client.get(
        "/api/v1/calendar/day/2026-12-22/summaries", headers=headers
    ).json()["summaries"][0]
    after_23 = migrated_client.get(
        "/api/v1/calendar/day/2026-12-23/summaries", headers=headers
    ).json()["summaries"][0]

    for field in (
        "aggregated_value",
        "field_aggregates_json",
        "status_key",
        "status_label_snapshot",
        "status_kind",
        "status_source",
        "computed_rating",
    ):
        assert after_21[field] == before_21[field]
        assert after_22[field] == before_22[field]
        assert after_23[field] == before_23[field]

    # Over-window rebuild rejected (> 400 days)
    bad = migrated_client.post(
        "/api/v1/calendar/rebuild",
        headers=headers,
        json={"from_date": "2025-01-01", "to_date": "2026-12-31"},
    )
    assert bad.status_code == 422
