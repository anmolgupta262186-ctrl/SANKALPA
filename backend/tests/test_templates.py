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
