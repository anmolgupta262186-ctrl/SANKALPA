"""Tests for zero-tracker overall marks, presets, snapshots & unlogged neutrality (ARD-10)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_zero_tracker_marks_presets_snapshots_and_clear(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "cal@example.com", use_setup=True
    )

    # Lazy-seeds 4 defaults
    presets = migrated_client.get("/api/v1/calendar/status-presets", headers=headers).json()
    assert len(presets) == 4
    assert {p["status_key"] for p in presets} == {"green", "yellow", "red", "neutral"}

    # Create custom preset
    custom = migrated_client.post(
        "/api/v1/calendar/status-presets",
        headers=headers,
        json={
            "status_key": "deep_flow",
            "label": "Deep Flow Day",
            "status_kind": "complete",
            "color_token": "#38bdf8",
            "sort_order": 5,
        },
    )
    assert custom.status_code == 201
    custom_id = custom.json()["id"]

    # Mark date with ZERO trackers created
    mark = migrated_client.put(
        "/api/v1/calendar/marks/2026-12-21",
        headers=headers,
        json={"preset_id": custom_id, "notes": "Best day of the month"},
    )
    assert mark.status_code == 200
    assert mark.json()["status_label_snapshot"] == "Deep Flow Day"
    assert mark.json()["color_token_snapshot"] == "#38bdf8"

    # Edit and archive preset -> historical mark snapshot remains unchanged!
    migrated_client.patch(
        f"/api/v1/calendar/status-presets/{custom_id}",
        headers=headers,
        json={"version": 1, "label": "Renamed Preset", "color_token": "#a855f7"},
    )
    migrated_client.post(f"/api/v1/calendar/status-presets/{custom_id}/archive", headers=headers)

    month = migrated_client.get("/api/v1/calendar/month?year=2026&month=12", headers=headers).json()
    d21 = next(d for d in month["days"] if d["record_date"] == "2026-12-21")
    d22 = next(d for d in month["days"] if d["record_date"] == "2026-12-22")
    assert d21["status_label"] == "Deep Flow Day"
    assert d21["status_color_token"] == "#38bdf8"
    assert d21["status_source"] == "manual_mark"
    assert d21["has_notes"] is True
    # Unmarked date is unlogged (never missed!)
    assert d22["status_kind"] == "unlogged"
    assert d22["status_source"] == "unlogged"

    # Clear mark -> returns date to unlogged
    assert (
        migrated_client.delete("/api/v1/calendar/marks/2026-12-21", headers=headers).status_code
        == 204
    )
    month_after = migrated_client.get(
        "/api/v1/calendar/month?year=2026&month=12", headers=headers
    ).json()
    d21_after = next(d for d in month_after["days"] if d["record_date"] == "2026-12-21")
    assert d21_after["status_kind"] == "unlogged"
    assert d21_after["has_manual_mark"] is False
