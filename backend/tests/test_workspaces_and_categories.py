"""Tests for workspaces and 1-level categories CRUD, guards & IDOR (ARD-03, 14, Q5)."""

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.timezones import utc_now
from app.modules.auth.models import User
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings


def _create_user_and_login(
    app: FastAPI,
    client: TestClient,
    email: str,
    password: str = "strong-password-123",
    *,
    use_setup: bool = False,
) -> tuple[dict[str, str], str]:
    if use_setup:
        r = client.post(
            "/api/v1/setup",
            json={
                "email": email,
                "display_name": "Primary User",
                "password": password,
                "timezone": "Asia/Kolkata",
                "currency": "INR",
                "week_start_day": 1,
            },
        )
        assert r.status_code == 201
        return {"Authorization": f"Bearer {r.json()['access_token']}"}, str(r.json()["user"]["id"])

    now = utc_now()
    uid = uuid.uuid4()
    with Session(app.state.engine) as db:
        db.add(
            User(
                id=uid,
                email=email.lower(),
                display_name="Other User",
                password_hash=hash_password(password),
                is_active=True,
                role="user",
                created_at_utc=now,
                updated_at_utc=now,
            )
        )
        db.flush()
        db.add(
            UserSettings(
                user_id=uid,
                timezone="Asia/Kolkata",
                currency="INR",
                week_start_day=1,
                targets_json=build_default_targets().model_dump(mode="json"),
                updated_at_utc=now,
                version=1,
            )
        )
        db.commit()
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, str(uid)


def test_workspace_reserved_slugs_crud_archive_and_delete_guard(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _uid = _create_user_and_login(
        migrated_app, migrated_client, "a@example.com", use_setup=True
    )

    # Reserved core slugs including forgot-password / reset-password rejected
    for reserved in ("calendar", "trackers", "forgot-password", "reset-password", "vault", "api"):
        r = migrated_client.post(
            "/api/v1/workspaces",
            headers=headers,
            json={"name": "Bad", "slug": reserved},
        )
        assert r.status_code == 422, reserved
        assert r.json()["error"]["code"] == "RESERVED_SLUG"

    # Invalid icon / color rejected
    assert (
        migrated_client.post(
            "/api/v1/workspaces",
            headers=headers,
            json={"name": "BadIcon", "slug": "bad-icon", "icon": "evil-script"},
        ).status_code
        == 422
    )
    assert (
        migrated_client.post(
            "/api/v1/workspaces",
            headers=headers,
            json={"name": "BadColor", "slug": "bad-color", "color_token": "javascript:x"},
        ).status_code
        == 422
    )

    # Valid create + duplicate slug 409
    r_ws = migrated_client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Health", "slug": "health-hub", "icon": "heart", "color_token": "#10b981"},
    )
    assert r_ws.status_code == 201
    ws = r_ws.json()
    assert (
        migrated_client.post(
            "/api/v1/workspaces",
            headers=headers,
            json={"name": "Health 2", "slug": "health-hub"},
        ).status_code
        == 409
    )

    # Optimistic concurrency update
    assert (
        migrated_client.patch(
            f"/api/v1/workspaces/{ws['id']}",
            headers=headers,
            json={"version": 99, "name": "Stale"},
        ).status_code
        == 409
    )
    r_upd = migrated_client.patch(
        f"/api/v1/workspaces/{ws['id']}",
        headers=headers,
        json={"version": 1, "name": "Health & Fitness"},
    )
    assert r_upd.status_code == 200 and r_upd.json()["version"] == 2

    # Archive & restore
    assert (
        migrated_client.post(f"/api/v1/workspaces/{ws['id']}/archive", headers=headers).json()[
            "is_archived"
        ]
        is True
    )
    assert migrated_client.get("/api/v1/workspaces", headers=headers).json() == []
    assert (
        len(migrated_client.get("/api/v1/workspaces?include_archived=true", headers=headers).json())
        == 1
    )
    assert (
        migrated_client.post(f"/api/v1/workspaces/{ws['id']}/restore", headers=headers).json()[
            "is_archived"
        ]
        is False
    )

    # Assign a tracker and a widget targeting workspace -> delete must return 409 (no force!)
    trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={"workspace_id": ws["id"], "name": "Steps", "entry_mode": "single_daily"},
    )
    assert trk.status_code == 201
    wgt = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers,
        json={"widget_type": "workspace_summary", "config_json": {"workspace_id": ws["id"]}},
    )
    assert wgt.status_code == 201

    del_blocked = migrated_client.delete(
        f"/api/v1/workspaces/{ws['id']}?force=true", headers=headers
    )
    assert del_blocked.status_code == 409
    assert del_blocked.json()["error"]["code"] == "WORKSPACE_NOT_EMPTY"

    # Delete tracker so workspace becomes empty -> delete succeeds and removes targeting widget
    assert (
        migrated_client.delete(f"/api/v1/trackers/{trk.json()['id']}", headers=headers).status_code
        == 204
    )
    assert (
        migrated_client.delete(f"/api/v1/workspaces/{ws['id']}", headers=headers).status_code == 204
    )
    widgets_after = migrated_client.get("/api/v1/dashboard/widgets", headers=headers).json()
    assert all(w["id"] != wgt.json()["id"] for w in widgets_after)


def test_categories_depth_cycles_delete_set_null_and_idor(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "b@example.com")

    ws_a = migrated_client.post(
        "/api/v1/workspaces", headers=headers_a, json={"name": "Work", "slug": "work"}
    ).json()
    ws_b = migrated_client.post(
        "/api/v1/workspaces", headers=headers_b, json={"name": "Work B", "slug": "work"}
    ).json()

    # Cross-user IDOR returns 404
    assert (
        migrated_client.get(f"/api/v1/workspaces/{ws_a['id']}", headers=headers_b).status_code
        == 404
    )
    assert (
        migrated_client.post(
            f"/api/v1/workspaces/{ws_a['id']}/categories",
            headers=headers_b,
            json={"name": "Hijack"},
        ).status_code
        == 404
    )

    cat_parent = migrated_client.post(
        f"/api/v1/workspaces/{ws_a['id']}/categories",
        headers=headers_a,
        json={"name": "Engineering"},
    ).json()
    cat_child = migrated_client.post(
        f"/api/v1/workspaces/{ws_a['id']}/categories",
        headers=headers_a,
        json={"name": "DSA", "parent_category_id": cat_parent["id"]},
    ).json()

    # Depth > 1 rejected
    r_depth = migrated_client.post(
        f"/api/v1/workspaces/{ws_a['id']}/categories",
        headers=headers_a,
        json={"name": "Graphs", "parent_category_id": cat_child["id"]},
    )
    assert r_depth.status_code == 422
    assert r_depth.json()["error"]["code"] == "MAX_CATEGORY_DEPTH"

    # Self-parent cycle rejected
    r_self = migrated_client.patch(
        f"/api/v1/categories/{cat_parent['id']}",
        headers=headers_a,
        json={"version": 1, "parent_category_id": cat_parent["id"]},
    )
    assert r_self.status_code == 422
    assert r_self.json()["error"]["code"] == "CATEGORY_CYCLE"

    # Parent category from another user rejected
    r_idor_cat = migrated_client.post(
        f"/api/v1/workspaces/{ws_b['id']}/categories",
        headers=headers_b,
        json={"name": "Steal", "parent_category_id": cat_parent["id"]},
    )
    assert r_idor_cat.status_code == 404

    # Deleting parent category sets tracker.category_id & child parent_category_id to NULL
    trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"workspace_id": ws_a["id"], "category_id": cat_parent["id"], "name": "LeetCode"},
    ).json()
    assert (
        migrated_client.delete(
            f"/api/v1/categories/{cat_parent['id']}", headers=headers_a
        ).status_code
        == 204
    )
    reloaded_trk = migrated_client.get(f"/api/v1/trackers/{trk['id']}", headers=headers_a).json()
    assert reloaded_trk["category_id"] is None
    cats_after = migrated_client.get(
        f"/api/v1/workspaces/{ws_a['id']}/categories", headers=headers_a
    ).json()
    child_after = next(c for c in cats_after if c["id"] == cat_child["id"])
    assert child_after["parent_category_id"] is None


def test_workspace_tracker_count_consistent_across_all_endpoints(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "ws_count@example.com", use_setup=True
    )
    ws = migrated_client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Count Check", "slug": "count-check"},
    ).json()
    wid = ws["id"]

    # Create all 4 combinations inside the same workspace:
    # 1. Active + standard (ONLY this one should be counted in tracker_count)
    t_std_active = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={"workspace_id": wid, "name": "Std Active", "visibility": "standard"},
    ).json()
    # 2. Archived + standard
    t_std_arch = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={"workspace_id": wid, "name": "Std Archived", "visibility": "standard"},
    ).json()
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{t_std_arch['id']}/archive", headers=headers
        ).status_code
        == 200
    )
    # 3. Active + private
    migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={"workspace_id": wid, "name": "Priv Active", "visibility": "private"},
    )
    # 4. Archived + private
    t_priv_arch = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={"workspace_id": wid, "name": "Priv Archived", "visibility": "private"},
    ).json()
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{t_priv_arch['id']}/archive", headers=headers
        ).status_code
        == 200
    )

    # All 5 workspace endpoints must report tracker_count == 1
    ws_list = migrated_client.get("/api/v1/workspaces", headers=headers).json()
    assert next(w for w in ws_list if w["id"] == wid)["tracker_count"] == 1
    ws_get = migrated_client.get(f"/api/v1/workspaces/{wid}", headers=headers).json()
    assert ws_get["tracker_count"] == 1
    ws_patch = migrated_client.patch(
        f"/api/v1/workspaces/{wid}",
        headers=headers,
        json={"version": ws_get["version"], "name": "Count Check Updated"},
    ).json()
    assert ws_patch["tracker_count"] == 1
    ws_arch = migrated_client.post(f"/api/v1/workspaces/{wid}/archive", headers=headers).json()
    assert ws_arch["tracker_count"] == 1
    ws_rest = migrated_client.post(f"/api/v1/workspaces/{wid}/restore", headers=headers).json()
    assert ws_rest["tracker_count"] == 1

    # Archive the active standard tracker -> tracker_count becomes 0 everywhere,
    # yet DELETE /workspaces/{id} still returns 409 because 4 trackers remain assigned.
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{t_std_active['id']}/archive", headers=headers
        ).status_code
        == 200
    )
    assert (
        next(
            w
            for w in migrated_client.get("/api/v1/workspaces", headers=headers).json()
            if w["id"] == wid
        )["tracker_count"]
        == 0
    )
    assert (
        migrated_client.get(f"/api/v1/workspaces/{wid}", headers=headers).json()["tracker_count"]
        == 0
    )
    del_resp = migrated_client.delete(f"/api/v1/workspaces/{wid}", headers=headers)
    assert del_resp.status_code == 409
    assert del_resp.json()["error"]["code"] == "WORKSPACE_NOT_EMPTY"
    assert del_resp.json()["error"]["details"]["tracker_count"] == 4
