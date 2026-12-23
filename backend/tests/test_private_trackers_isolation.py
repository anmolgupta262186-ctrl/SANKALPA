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


def test_standard_to_private_transition_scoring_widgets_and_isolation(
    migrated_app: FastAPI,
    migrated_client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "flip_a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "flip_b@example.com")

    # Seed the 3 default starter widgets first so we verify they are untouched on flip
    assert len(migrated_client.get("/api/v1/dashboard/widgets", headers=headers_a).json()) == 3

    # Standard tracker with scoring enabled + custom config + entry + widget
    std_resp = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={
            "name": "SensitiveFlipTrackerName",
            "visibility": "standard",
            "tracking_mode": "yes_no",
            "scoring_enabled": True,
            "scoring_weight": "25.00",
            "scoring_rule_type": "binary",
            "scoring_config_json": {"points": "10"},
        },
    )
    assert std_resp.status_code == 201
    trk = std_resp.json()
    tid = trk["id"]

    # Second standard tracker with its own widget (must remain untouched)
    other = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "PublicStudyTracker", "visibility": "standard", "tracking_mode": "yes_no"},
    ).json()
    other_wgt = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={"widget_type": "tracker_kpi", "config_json": {"tracker_id": other["id"]}},
    ).json()

    # Log entry and overall/per-tracker marks
    entry = migrated_client.post(
        f"/api/v1/trackers/{tid}/entries",
        headers=headers_a,
        json={"record_date": "2026-12-21", "values_json": {"achieved": True}},
    )
    assert entry.status_code == 201
    mark = migrated_client.put(
        f"/api/v1/trackers/{tid}/calendar/marks/2026-12-22",
        headers=headers_a,
        json={"status_key": "green", "notes": "tracker mark"},
    )
    assert mark.status_code == 200

    # Create dashboard widget referencing tracker while still standard
    target_wgt = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={"widget_type": "tracker_kpi", "config_json": {"tracker_id": tid}},
    )
    assert target_wgt.status_code == 201
    target_wgt_id = target_wgt.json()["id"]

    # 1. Transactional abort on explicit scoring_enabled=True without confirmation
    r_abort = migrated_client.patch(
        f"/api/v1/trackers/{tid}",
        headers=headers_a,
        json={
            "version": trk["version"],
            "visibility": "private",
            "scoring_enabled": True,
            "confirm_private_scoring": False,
        },
    )
    assert r_abort.status_code == 422
    assert r_abort.json()["error"]["code"] == "PRIVATE_SCORING_CONFIRMATION_REQUIRED"

    still_std = migrated_client.get(f"/api/v1/trackers/{tid}", headers=headers_a).json()
    assert still_std["visibility"] == "standard"
    assert still_std["scoring_enabled"] is True
    assert any(
        w["id"] == target_wgt_id
        for w in migrated_client.get("/api/v1/dashboard/widgets", headers=headers_a).json()
    )

    # 2. Safe transition without confirmation: auto-disables scoring, keeps config, drops widget
    with caplog.at_level(logging.INFO):
        r_flip = migrated_client.patch(
            f"/api/v1/trackers/{tid}",
            headers=headers_a,
            json={"version": still_std["version"], "visibility": "private"},
        )
    assert r_flip.status_code == 200
    flipped = r_flip.json()
    assert flipped["visibility"] == "private"
    assert flipped["scoring_enabled"] is False
    assert flipped["scoring_weight"] == "25.00"
    assert flipped["scoring_rule_type"] == "binary"
    assert flipped["scoring_config_json"] == {"field_key": "achieved", "target_value": True}
    assert "SensitiveFlipTrackerName" not in caplog.text

    # Target widget removed; starter widgets and unrelated tracker widget preserved
    widgets_after = migrated_client.get("/api/v1/dashboard/widgets", headers=headers_a).json()
    widget_ids_after = {w["id"] for w in widgets_after}
    assert target_wgt_id not in widget_ids_after
    assert other_wgt["id"] in widget_ids_after
    assert len(widgets_after) == 4  # 3 defaults + other_wgt

    # Excluded from default trackers, overall calendar, day summaries, and general marks
    default_ids = {
        t["id"] for t in migrated_client.get("/api/v1/trackers", headers=headers_a).json()
    }
    assert tid not in default_ids
    month = migrated_client.get(
        "/api/v1/calendar/month?year=2026&month=12", headers=headers_a
    ).json()
    day21 = next(d for d in month["days"] if d["record_date"] == "2026-12-21")
    assert day21["logged_tracker_count"] == 0
    assert (
        migrated_client.get("/api/v1/calendar/day/2026-12-21/summaries", headers=headers_a).json()[
            "summaries"
        ]
        == []
    )
    marks_all = migrated_client.get("/api/v1/calendar/marks", headers=headers_a).json()
    assert all(m["tracker_id"] != tid for m in marks_all)

    # New dashboard widget targeting now-private tracker is rejected
    assert (
        migrated_client.post(
            "/api/v1/dashboard/widgets",
            headers=headers_a,
            json={"widget_type": "tracker_kpi", "config_json": {"tracker_id": tid}},
        ).status_code
        == 422
    )

    # Owner retains access via explicit private endpoints; User B gets 404
    assert any(
        t["id"] == tid
        for t in migrated_client.get(
            "/api/v1/trackers?visibility=private", headers=headers_a
        ).json()
    )
    assert migrated_client.get(f"/api/v1/trackers/{tid}", headers=headers_a).status_code == 200
    assert (
        migrated_client.get(
            f"/api/v1/trackers/{tid}/calendar/month?year=2026&month=12", headers=headers_a
        ).status_code
        == 200
    )
    assert migrated_client.get(f"/api/v1/trackers/{tid}", headers=headers_b).status_code == 404
    assert (
        migrated_client.get(
            f"/api/v1/trackers/{tid}/calendar/month?year=2026&month=12", headers=headers_b
        ).status_code
        == 404
    )

    # 3. Flipping back to standard preserves scoring config & historical entries cleanly
    r_back = migrated_client.patch(
        f"/api/v1/trackers/{tid}",
        headers=headers_a,
        json={"version": flipped["version"], "visibility": "standard"},
    )
    assert r_back.status_code == 200
    restored = r_back.json()
    assert restored["visibility"] == "standard"
    assert restored["scoring_weight"] == "25.00"
    assert restored["scoring_rule_type"] == "binary"
    assert restored["scoring_config_json"] == {"field_key": "achieved", "target_value": True}
    assert restored["entry_count"] == 1

    # 4. Transition with explicit confirm_private_scoring=True keeps scoring_enabled=True
    #    while still removing dashboard widget references
    confirmed_trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={
            "name": "ConfirmedPrivateTransition",
            "visibility": "standard",
            "tracking_mode": "yes_no",
            "scoring_enabled": True,
        },
    ).json()
    cw = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={
            "widget_type": "tracker_quick_log",
            "config_json": {"tracker_id": confirmed_trk["id"]},
        },
    ).json()
    r_conf = migrated_client.patch(
        f"/api/v1/trackers/{confirmed_trk['id']}",
        headers=headers_a,
        json={
            "version": confirmed_trk["version"],
            "visibility": "private",
            "confirm_private_scoring": True,
        },
    )
    assert r_conf.status_code == 200
    assert r_conf.json()["visibility"] == "private"
    assert r_conf.json()["scoring_enabled"] is True
    assert all(
        w["id"] != cw["id"]
        for w in migrated_client.get("/api/v1/dashboard/widgets", headers=headers_a).json()
    )


def test_dashboard_list_widgets_defense_in_depth_hides_private_tracker_widget(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    import uuid

    from sqlalchemy.orm import Session

    from app.modules.dashboard.models import DashboardWidget

    headers_a, uid_a = _create_user_and_login(
        migrated_app, migrated_client, "legacy_wgt@example.com", use_setup=True
    )
    priv = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "PrivateLegacyRef", "visibility": "private", "tracking_mode": "yes_no"},
    ).json()

    # Simulate a legacy DB row referencing a private tracker directly
    with Session(migrated_app.state.engine) as db:
        db.add(
            DashboardWidget(
                id=uuid.uuid4(),
                user_id=uuid.UUID(uid_a),
                widget_type="tracker_kpi",
                config_json={"tracker_id": priv["id"]},
                size="sm",
                sort_order=99,
            )
        )
        db.commit()

    widgets = migrated_client.get("/api/v1/dashboard/widgets", headers=headers_a).json()
    assert all(str(w["config_json"].get("tracker_id", "")) != priv["id"] for w in widgets)
