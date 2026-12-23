"""Tests for 10 starter templates, instantiation, save-as-template & read-only guard."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_templates_list_instantiate_save_custom_and_readonly_guard(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "tpl@example.com", use_setup=True
    )

    starters = migrated_client.get("/api/v1/templates?scope=system_starter", headers=headers).json()
    assert len(starters) == 10
    nutrition = next(t for t in starters if t["template_key"] == "starter.nutrition")

    # System starters are immutable
    r_arch = migrated_client.post(f"/api/v1/templates/{nutrition['id']}/archive", headers=headers)
    assert r_arch.status_code == 403
    assert r_arch.json()["error"]["code"] == "SYSTEM_TEMPLATE_READONLY"

    # Instantiate with suggested workspace creation
    inst = migrated_client.post(
        f"/api/v1/templates/{nutrition['id']}/instantiate",
        headers=headers,
        json={"create_suggested_workspace": True, "name_override": "My Meals"},
    )
    assert inst.status_code == 201
    trk = inst.json()
    assert trk["name"] == "My Meals"
    assert trk["workspace_id"] is not None
    assert trk["scoring_enabled"] is False
    assert trk["rating_enabled"] is False
    assert len(trk["fields"]) >= 5

    # Log a personal entry, then save tracker as template (zero personal entries copied)
    migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"calories": "650", "meal_type": "lunch"},
        },
    )
    saved = migrated_client.post(
        "/api/v1/templates",
        headers=headers,
        json={"tracker_id": trk["id"], "name": "Meal Plan Template"},
    )
    assert saved.status_code == 201
    tmpl = saved.json()
    assert tmpl["scope"] == "user_custom"
    assert "entries" not in tmpl["definition_json"]

    # User template can be archived
    assert (
        migrated_client.post(f"/api/v1/templates/{tmpl['id']}/archive", headers=headers).json()[
            "is_archived"
        ]
        is True
    )


def test_template_instantiate_rejects_reserved_suggested_workspace_slugs(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "tpl_slug@example.com", use_setup=True
    )
    base_trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Base Tracker",
            "tracking_mode": "manual_input",
            "fields": [
                {
                    "field_key": "minutes",
                    "label": "Minutes",
                    "field_type": "duration",
                    "unit": "min",
                    "is_primary_metric": True,
                    "aggregation_mode": "sum",
                }
            ],
        },
    )
    assert base_trk.status_code == 201
    base_id = base_trk.json()["id"]

    reserved_names = [
        "Settings",
        "SETTINGS",
        "  Calendar  ",
        "Forgot Password",
        "Reset-Password",
        "W",
        "Health",
        "API",
    ]
    for ws_name in reserved_names:
        saved = migrated_client.post(
            "/api/v1/templates",
            headers=headers,
            json={
                "tracker_id": base_id,
                "name": f"Tpl for {ws_name.strip()}",
                "suggested_workspace_name": ws_name,
            },
        )
        assert saved.status_code == 201, ws_name
        tmpl_id = saved.json()["id"]

        before_ws = migrated_client.get("/api/v1/workspaces", headers=headers).json()
        before_trks = migrated_client.get("/api/v1/trackers", headers=headers).json()

        inst = migrated_client.post(
            f"/api/v1/templates/{tmpl_id}/instantiate",
            headers=headers,
            json={"create_suggested_workspace": True},
        )
        assert inst.status_code == 422, f"Expected 422 for {ws_name!r}, got {inst.status_code}"
        assert inst.json()["error"]["code"] == "RESERVED_SLUG", ws_name

        # Neither workspace nor tracker was created on rejection
        after_ws = migrated_client.get("/api/v1/workspaces", headers=headers).json()
        after_trks = migrated_client.get("/api/v1/trackers", headers=headers).json()
        assert len(after_ws) == len(before_ws)
        assert len(after_trks) == len(before_trks)

        # Standalone instantiation (without creating suggested workspace) still succeeds
        standalone = migrated_client.post(
            f"/api/v1/templates/{tmpl_id}/instantiate",
            headers=headers,
            json={"create_suggested_workspace": False},
        )
        assert standalone.status_code == 201, ws_name
        assert standalone.json()["workspace_id"] is None


def test_all_system_starters_instantiate_with_suggested_workspace(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "tpl_all@example.com", use_setup=True
    )
    starters = migrated_client.get("/api/v1/templates?scope=system_starter", headers=headers).json()
    assert len(starters) == 10

    for tmpl in starters:
        resp = migrated_client.post(
            f"/api/v1/templates/{tmpl['id']}/instantiate",
            headers=headers,
            json={"create_suggested_workspace": True},
        )
        assert resp.status_code == 201, (tmpl["template_key"], resp.text)
        assert resp.json()["workspace_id"] is not None

    workspaces = migrated_client.get("/api/v1/workspaces", headers=headers).json()
    slugs = {w["slug"] for w in workspaces}
    assert "health-wellness" in slugs
    assert "health" not in slugs
