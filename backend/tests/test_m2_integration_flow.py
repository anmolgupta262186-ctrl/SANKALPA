"""End-to-end M2 backend integration flow across workspaces, trackers, marks & rebuild."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_full_m2_platform_lifecycle_integration(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "int@example.com", use_setup=True
    )

    # 1. Zero-tracker manual overall mark works immediately
    assert (
        migrated_client.put(
            "/api/v1/calendar/marks/2026-12-20",
            headers=headers,
            json={"status_key": "green", "notes": "Great start"},
        ).status_code
        == 200
    )

    # 2. Create workspace + category + subcategory
    ws = migrated_client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Growth", "slug": "growth"},
    ).json()
    cat = migrated_client.post(
        f"/api/v1/workspaces/{ws['id']}/categories",
        headers=headers,
        json={"name": "Learning"},
    ).json()
    sub = migrated_client.post(
        f"/api/v1/workspaces/{ws['id']}/categories",
        headers=headers,
        json={"name": "Algorithms", "parent_category_id": cat["id"]},
    ).json()

    # 3. Install starter template into subcategory
    starters = migrated_client.get("/api/v1/templates?scope=system_starter", headers=headers).json()
    study_tpl = next(t for t in starters if t["template_key"] == "starter.study_productivity")
    trk = migrated_client.post(
        f"/api/v1/templates/{study_tpl['id']}/instantiate",
        headers=headers,
        json={"workspace_id": ws["id"], "category_id": sub["id"]},
    ).json()

    # 4. Log multiple entries & verify aggregation + calendar month + daily inspector
    migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"focused_minutes": 90, "session_type": "deep_work", "focus_quality": 4},
        },
    )
    migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"focused_minutes": 60, "session_type": "practice", "focus_quality": 5},
        },
    )

    agg = migrated_client.get(
        f"/api/v1/trackers/{trk['id']}/aggregations?period=daily&from=2026-12-21&to=2026-12-21",
        headers=headers,
    ).json()
    assert agg["totals"]["fields"]["focused_minutes"]["sum"] == "150"
    assert agg["totals"]["fields"]["focus_quality"]["avg"] == "4.50"

    month = migrated_client.get("/api/v1/calendar/month?year=2026&month=12", headers=headers).json()
    d20 = next(d for d in month["days"] if d["record_date"] == "2026-12-20")
    d21 = next(d for d in month["days"] if d["record_date"] == "2026-12-21")
    assert d20["status_source"] == "manual_mark"
    assert d21["logged_tracker_count"] == 1

    # 5. Rebuild preserves exact state
    reb = migrated_client.post(
        "/api/v1/calendar/rebuild",
        headers=headers,
        json={"from_date": "2026-12-01", "to_date": "2026-12-31"},
    )
    assert reb.status_code == 200
    assert reb.json()["rebuilt_rows"] == 1
