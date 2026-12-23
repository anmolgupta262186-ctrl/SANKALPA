"""Tests for permanent tracker delete cascade, widget cleanup & snapshot labels (ARD-14)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.calendar.models import CalendarDayMark, TrackerDailySummary
from app.modules.trackers.models import TrackerEntry, TrackerField
from tests.test_workspaces_and_categories import _create_user_and_login


def test_permanent_tracker_delete_cascades_children_and_cleans_widgets(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "del@example.com", use_setup=True
    )
    trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Temp Habit",
            "tracking_mode": "yes_no",
            "status_config_json": {
                "complete": {
                    "label": "Crushed It",
                    "status_kind": "complete",
                    "color_token": "#10b981",
                }
            },
        },
    ).json()
    tid = trk["id"]

    # Log entry + per-tracker mark + dashboard widget
    migrated_client.post(
        f"/api/v1/trackers/{tid}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"achieved": True}},
    )
    migrated_client.put(
        f"/api/v1/trackers/{tid}/calendar/marks/2026-12-22",
        headers=headers,
        json={"status_key": "yellow", "notes": "Half day"},
    )
    wgt = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers,
        json={"widget_type": "tracker_kpi", "config_json": {"tracker_id": tid}},
    ).json()

    # Verify status_label_snapshot preserves "Crushed It" even after status_config edit
    day21 = migrated_client.get("/api/v1/calendar/day/2026-12-21/summaries", headers=headers).json()
    assert day21["summaries"][0]["status_label_snapshot"] == "Crushed It"
    migrated_client.patch(
        f"/api/v1/trackers/{tid}",
        headers=headers,
        json={
            "version": 1,
            "status_config_json": {
                "complete": {
                    "label": "Done V2",
                    "status_kind": "complete",
                    "color_token": "#10b981",
                }
            },
        },
    )
    day21_after_edit = migrated_client.get(
        "/api/v1/calendar/day/2026-12-21/summaries", headers=headers
    ).json()
    assert day21_after_edit["summaries"][0]["status_label_snapshot"] == "Crushed It"

    # Permanent delete cascades fields/entries/summaries/per-tracker marks and cleans widget
    assert migrated_client.delete(f"/api/v1/trackers/{tid}", headers=headers).status_code == 204
    assert migrated_client.get(f"/api/v1/trackers/{tid}", headers=headers).status_code == 404

    with Session(migrated_app.state.engine) as db:
        assert db.scalars(select(TrackerField)).all() == []
        assert db.scalars(select(TrackerEntry)).all() == []
        assert db.scalars(select(TrackerDailySummary)).all() == []
        assert db.scalars(select(CalendarDayMark)).all() == []

    widgets_after = migrated_client.get("/api/v1/dashboard/widgets", headers=headers).json()
    assert all(w["id"] != wgt["id"] for w in widgets_after)
