"""Comprehensive M3 tests: yearly heatmap, weekly matrix, dashboard today, privacy & perf."""

import time
import uuid
from datetime import date, timedelta
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.calendar.models import TrackerDailySummary
from tests.test_workspaces_and_categories import _create_user_and_login


def test_yearly_heatmap_leap_year_statuses_timezone_and_privacy(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "hm_a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "hm_b@example.com")

    # Standard multi-entry tracker + private tracker
    std = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "Study Hours", "tracking_mode": "yes_no", "entry_mode": "multi_entry"},
    ).json()
    priv = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "SecretHabit", "visibility": "private", "tracking_mode": "yes_no"},
    ).json()

    # Log 2 achieved entries on leap day 2024-02-29, 1 missed on 2024-03-01, mixed on 2024-03-02
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{std['id']}/entries",
            headers=headers_a,
            json={"record_date": "2024-02-29", "values_json": {"achieved": True}},
        ).status_code
        == 201
    )
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{std['id']}/entries",
            headers=headers_a,
            json={"record_date": "2024-02-29", "values_json": {"achieved": True}},
        ).status_code
        == 201
    )
    migrated_client.post(
        f"/api/v1/trackers/{std['id']}/entries",
        headers=headers_a,
        json={"record_date": "2024-03-01", "values_json": {"achieved": False}},
    )
    migrated_client.post(
        f"/api/v1/trackers/{std['id']}/entries",
        headers=headers_a,
        json={"record_date": "2024-03-02", "values_json": {"achieved": True}},
    )
    migrated_client.post(
        f"/api/v1/trackers/{std['id']}/entries",
        headers=headers_a,
        json={"record_date": "2024-03-02", "values_json": {"achieved": False}},
    )

    # Rest exemption on 2024-03-03, manual overall mark on 2024-03-04
    migrated_client.put(
        "/api/v1/calendar/day/2024-03-03/flags",
        headers=headers_a,
        json={"is_rest_day": True, "is_sick_or_travel_day": False, "zero_spend_confirmed": False},
    )
    migrated_client.put(
        "/api/v1/calendar/marks/2024-03-04",
        headers=headers_a,
        json={"status_key": "green", "notes": "Manual overall mark"},
    )

    # Private entry on 2024-03-05 must NEVER appear on overall heatmap
    migrated_client.post(
        f"/api/v1/trackers/{priv['id']}/entries",
        headers=headers_a,
        json={"record_date": "2024-03-05", "values_json": {"achieved": True}},
    )

    # Leap year 2024 = 366 days
    r_2024 = migrated_client.get("/api/v1/calendar/heatmap?year=2024", headers=headers_a)
    assert r_2024.status_code == 200
    data_2024 = r_2024.json()
    assert data_2024["is_leap_year"] is True
    assert data_2024["total_days"] == 366
    assert len(data_2024["days"]) == 366
    assert 2024 in data_2024["available_years"]

    by_date = {d["record_date"]: d for d in data_2024["days"]}
    assert by_date["2024-02-29"]["status_kind"] == "complete"
    assert by_date["2024-02-29"]["entry_count"] == 2
    assert by_date["2024-03-01"]["status_kind"] == "missed"
    assert by_date["2024-03-02"]["status_kind"] == "partial"
    assert by_date["2024-03-03"]["status_kind"] == "neutral"
    assert by_date["2024-03-03"]["status_source"] == "exemption"
    assert by_date["2024-03-04"]["status_source"] == "manual_mark"
    assert by_date["2024-03-04"]["has_notes"] is True
    # Private entry stays unlogged on overall heatmap
    assert by_date["2024-03-05"]["status_kind"] == "unlogged"
    assert by_date["2024-03-05"]["entry_count"] == 0
    # Unlogged days are never treated as missed
    assert by_date["2024-01-15"]["status_kind"] == "unlogged"
    assert by_date["2024-01-15"]["intensity"] == 0

    assert data_2024["stats"]["complete_days"] == 2  # Feb 29 + manual green Mar 4
    assert data_2024["stats"]["partial_days"] == 1
    assert data_2024["stats"]["missed_days"] == 1
    assert data_2024["stats"]["exempt_days"] == 1
    assert data_2024["stats"]["manual_mark_days"] == 1
    assert data_2024["stats"]["total_entries"] == 5

    # Non-leap year 2026 = 365 days
    r_2026 = migrated_client.get("/api/v1/calendar/heatmap?year=2026", headers=headers_a)
    assert r_2026.status_code == 200
    assert r_2026.json()["is_leap_year"] is False
    assert r_2026.json()["total_days"] == 365

    # Private tracker disallowed on general heatmap endpoint (422)
    r_priv_gen = migrated_client.get(
        f"/api/v1/calendar/heatmap?year=2024&tracker_id={priv['id']}",
        headers=headers_a,
    )
    assert r_priv_gen.status_code == 422
    assert r_priv_gen.json()["error"]["code"] == "PRIVATE_TRACKER_DISALLOWED_IN_OVERALL_CALENDAR"

    # Dedicated per-tracker heatmap allowed for owner, 404 for User B
    r_priv_own = migrated_client.get(
        f"/api/v1/trackers/{priv['id']}/calendar/heatmap?year=2024",
        headers=headers_a,
    )
    assert r_priv_own.status_code == 200
    priv_by_date = {d["record_date"]: d for d in r_priv_own.json()["days"]}
    assert priv_by_date["2024-03-05"]["status_kind"] == "complete"
    assert (
        migrated_client.get(
            f"/api/v1/trackers/{priv['id']}/calendar/heatmap?year=2024",
            headers=headers_b,
        ).status_code
        == 404
    )

    # Standard tracker filter on overall heatmap works for owner, 404 for User B
    r_std_own = migrated_client.get(
        f"/api/v1/calendar/heatmap?year=2024&tracker_id={std['id']}",
        headers=headers_a,
    )
    assert r_std_own.status_code == 200
    assert r_std_own.json()["scope"] == "tracker"
    assert (
        migrated_client.get(
            f"/api/v1/calendar/heatmap?year=2024&tracker_id={std['id']}",
            headers=headers_b,
        ).status_code
        == 404
    )


def test_weekly_matrix_mon_sun_archived_and_private_isolation(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "wk_a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "wk_b@example.com")

    active_trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "Workout", "tracking_mode": "yes_no"},
    ).json()
    archived_trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "Old Habit", "tracking_mode": "yes_no"},
    ).json()
    priv_trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "PrivateJournal", "visibility": "private", "tracking_mode": "yes_no"},
    ).json()

    migrated_client.post(f"/api/v1/trackers/{archived_trk['id']}/archive", headers=headers_a)

    # Anchor on Wednesday 2026-12-23 -> week must be Mon 2026-12-21 .. Sun 2026-12-27
    migrated_client.post(
        f"/api/v1/trackers/{active_trk['id']}/entries",
        headers=headers_a,
        json={"record_date": "2026-12-21", "values_json": {"achieved": True}},
    )
    migrated_client.post(
        f"/api/v1/trackers/{active_trk['id']}/entries",
        headers=headers_a,
        json={"record_date": "2026-12-23", "values_json": {"achieved": False}},
    )
    migrated_client.post(
        f"/api/v1/trackers/{priv_trk['id']}/entries",
        headers=headers_a,
        json={"record_date": "2026-12-22", "values_json": {"achieved": True}},
    )

    wk = migrated_client.get("/api/v1/calendar/week?date=2026-12-23", headers=headers_a)
    assert wk.status_code == 200
    body = wk.json()
    assert body["start_date"] == "2026-12-21"
    assert body["end_date"] == "2026-12-27"
    assert [d["day_of_week"] for d in body["days"]] == [0, 1, 2, 3, 4, 5, 6]
    row_ids = [r["tracker_id"] for r in body["rows"]]
    assert active_trk["id"] in row_ids
    assert archived_trk["id"] not in row_ids
    assert priv_trk["id"] not in row_ids

    workout_row = next(r for r in body["rows"] if r["tracker_id"] == active_trk["id"])
    assert workout_row["cells"][0]["status_kind"] == "complete"  # Mon
    assert workout_row["cells"][1]["status_kind"] == "unlogged"  # Tue (not missed)
    assert workout_row["cells"][2]["status_kind"] == "missed"  # Wed (explicitly false)
    assert workout_row["week_logged_days"] == 2
    assert workout_row["week_complete_days"] == 1

    # include_archived=true reveals archived standard tracker, NEVER private tracker
    wk_arch = migrated_client.get(
        "/api/v1/calendar/week?date=2026-12-23&include_archived=true",
        headers=headers_a,
    ).json()
    arch_ids = [r["tracker_id"] for r in wk_arch["rows"]]
    assert archived_trk["id"] in arch_ids
    assert priv_trk["id"] not in arch_ids

    # User B sees empty rows
    wk_b = migrated_client.get("/api/v1/calendar/week?date=2026-12-23", headers=headers_b).json()
    assert wk_b["rows"] == []


def test_day_summaries_include_entries_batched(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "ent_a@example.com", use_setup=True
    )
    trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "Water", "tracking_mode": "yes_no", "entry_mode": "multi_entry"},
    ).json()
    migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers_a,
        json={"record_date": "2026-12-20", "values_json": {"achieved": True}, "notes": "Morning"},
    )
    migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers_a,
        json={"record_date": "2026-12-20", "values_json": {"achieved": False}, "notes": "Evening"},
    )
    res = migrated_client.get(
        "/api/v1/calendar/day/2026-12-20/summaries?include_entries=true",
        headers=headers_a,
    )
    assert res.status_code == 200
    sums = res.json()["summaries"]
    assert len(sums) == 1
    assert sums[0]["entry_count"] == 2
    assert sums[0]["status_kind"] == "partial"
    assert len(sums[0]["entries"]) == 2
    assert [e["notes"] for e in sums[0]["entries"]] == ["Morning", "Evening"]


def test_dashboard_today_batched_reset_and_private_exclusion(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "db_a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "db_b@example.com")

    ws = migrated_client.post(
        "/api/v1/workspaces",
        headers=headers_a,
        json={"name": "Growth", "slug": "growth"},
    ).json()
    std = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "Reading", "workspace_id": ws["id"], "tracking_mode": "yes_no"},
    ).json()
    priv = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "PrivateNoteTracker", "visibility": "private", "tracking_mode": "yes_no"},
    ).json()

    # Log private mark + overall note
    migrated_client.put(
        f"/api/v1/trackers/{priv['id']}/calendar/marks/2026-12-20",
        headers=headers_a,
        json={"status_key": "green", "notes": "SUPER_SECRET_PRIVATE_NOTE"},
    )
    migrated_client.put(
        "/api/v1/calendar/marks/2026-12-20",
        headers=headers_a,
        json={"status_key": "green", "notes": "Public overall reflection"},
    )

    # Create tracker_kpi widget and tracker-scoped calendar_heatmap widget
    w1 = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={"widget_type": "tracker_kpi", "config_json": {"tracker_id": std["id"]}},
    )
    assert w1.status_code == 201
    w2 = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={"widget_type": "calendar_heatmap", "config_json": {"tracker_id": std["id"]}},
    )
    assert w2.status_code == 201

    # Invalid window config rejected
    assert (
        migrated_client.post(
            "/api/v1/dashboard/widgets",
            headers=headers_a,
            json={"widget_type": "tracker_kpi", "config_json": {"window": "99y"}},
        ).status_code
        == 422
    )

    # Batched GET /dashboard/today
    dt = migrated_client.get("/api/v1/dashboard/today", headers=headers_a)
    assert dt.status_code == 200
    body = dt.json()
    assert std["id"] in body["tracker_snapshots"]
    assert priv["id"] not in body["tracker_snapshots"]
    assert ws["id"] in body["workspace_snapshots"]
    assert std["id"] in body["tracker_heatmaps"]
    assert len(body["recent_heatmap"]) == 91
    assert any(n["notes"] == "Public overall reflection" for n in body["recent_notes"])
    assert all("SUPER_SECRET_PRIVATE_NOTE" not in n["notes"] for n in body["recent_notes"])

    # Reset restores 3 calm defaults atomically
    rst = migrated_client.post("/api/v1/dashboard/widgets/reset", headers=headers_a)
    assert rst.status_code == 200
    assert [w["widget_type"] for w in rst.json()] == [
        "score_ring",
        "calendar_heatmap",
        "streak_xp",
    ]

    # User B does not see User A's tracker/notes
    dt_b = migrated_client.get("/api/v1/dashboard/today", headers=headers_b).json()
    assert std["id"] not in dt_b["tracker_snapshots"]
    assert dt_b["recent_notes"] == []


def test_m3_calendar_and_dashboard_performance_realistic_dataset(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    """Seed 10 standard trackers x 365 days and verify fast local response times."""
    headers, uid_str = _create_user_and_login(
        migrated_app, migrated_client, "perf@example.com", use_setup=True
    )
    uid = uuid.UUID(uid_str)

    tracker_ids: list[uuid.UUID] = []
    for i in range(10):
        t = migrated_client.post(
            "/api/v1/trackers",
            headers=headers,
            json={"name": f"Perf Tracker {i}", "tracking_mode": "yes_no"},
        ).json()
        tracker_ids.append(uuid.UUID(t["id"]))

    # Bulk-insert 3,650 TrackerDailySummary rows directly for fast setup
    start = date(2026, 1, 1)
    rows: list[TrackerDailySummary] = []
    for offset in range(365):
        d = start + timedelta(days=offset)
        for idx, tid in enumerate(tracker_ids):
            kind = "complete" if (offset + idx) % 3 != 0 else "partial"
            rows.append(
                TrackerDailySummary(
                    id=uuid.uuid4(),
                    user_id=uid,
                    tracker_id=tid,
                    record_date=d,
                    is_scheduled=True,
                    is_exempt=False,
                    entry_count=1,
                    aggregated_value=None,
                    field_aggregates_json={},
                    target_value=None,
                    completion_ratio=Decimal("1.0000") if kind == "complete" else Decimal("0.5000"),
                    status_key="achieved" if kind == "complete" else "mixed_achieved",
                    status_label_snapshot="On Track" if kind == "complete" else "Mixed",
                    status_kind=kind,
                    status_source="entry",
                    status_color_token="#10b981" if kind == "complete" else "#f59e0b",
                )
            )
    with Session(migrated_app.state.engine) as db:
        db.add_all(rows)
        db.commit()

    t0 = time.perf_counter()
    r_hm = migrated_client.get("/api/v1/calendar/heatmap?year=2026", headers=headers)
    hm_ms = (time.perf_counter() - t0) * 1000
    assert r_hm.status_code == 200 and r_hm.json()["total_days"] == 365

    t1 = time.perf_counter()
    r_wk = migrated_client.get("/api/v1/calendar/week?date=2026-06-15", headers=headers)
    wk_ms = (time.perf_counter() - t1) * 1000
    assert r_wk.status_code == 200 and len(r_wk.json()["rows"]) == 10

    t2 = time.perf_counter()
    r_db = migrated_client.get("/api/v1/dashboard/today", headers=headers)
    db_ms = (time.perf_counter() - t2) * 1000
    assert r_db.status_code == 200 and len(r_db.json()["tracker_snapshots"]) == 10

    # Generous CI headroom; typical local latency is well under 150ms
    assert hm_ms < 500, f"Heatmap took {hm_ms:.1f}ms"
    assert wk_ms < 500, f"Week matrix took {wk_ms:.1f}ms"
    assert db_ms < 500, f"Dashboard today took {db_ms:.1f}ms"
