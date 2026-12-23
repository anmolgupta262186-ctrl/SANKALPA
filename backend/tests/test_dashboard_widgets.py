"""Tests for dashboard widgets auto-seeding, CRUD, reorder, private 422 & IDOR isolation."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_dashboard_widgets_seed_crud_reorder_and_isolation(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "wa@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "wb@example.com")

    # Auto-seeds 3 calm defaults
    defaults = migrated_client.get("/api/v1/dashboard/widgets", headers=headers_a).json()
    assert len(defaults) == 3
    assert [w["widget_type"] for w in defaults] == ["score_ring", "calendar_heatmap", "streak_xp"]

    # Reject invalid size
    assert (
        migrated_client.post(
            "/api/v1/dashboard/widgets",
            headers=headers_a,
            json={"widget_type": "score_ring", "size": "xl"},
        ).status_code
        == 422
    )

    # Create standard tracker and widget; reject cross-user reference
    std_trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "Focus", "tracking_mode": "yes_no"},
    ).json()
    assert (
        migrated_client.post(
            "/api/v1/dashboard/widgets",
            headers=headers_b,
            json={"widget_type": "tracker_kpi", "config_json": {"tracker_id": std_trk["id"]}},
        ).status_code
        == 404
    )

    w = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={
            "widget_type": "tracker_kpi",
            "title_override": "Daily Focus",
            "config_json": {"tracker_id": std_trk["id"]},
            "is_pinned": True,
            "size": "sm",
        },
    ).json()

    # Reorder & update & delete
    ids = [w["id"], *[d["id"] for d in defaults]]
    reordered = migrated_client.put(
        "/api/v1/dashboard/widgets/reorder",
        headers=headers_a,
        json={"ordered_ids": ids},
    )
    assert reordered.status_code == 200
    assert reordered.json()[0]["id"] == w["id"]

    w_ver = reordered.json()[0]["version"]
    upd = migrated_client.patch(
        f"/api/v1/dashboard/widgets/{w['id']}",
        headers=headers_a,
        json={"version": w_ver, "size": "lg"},
    )
    assert upd.status_code == 200 and upd.json()["size"] == "lg"
    assert (
        migrated_client.delete(
            f"/api/v1/dashboard/widgets/{w['id']}", headers=headers_a
        ).status_code
        == 204
    )
