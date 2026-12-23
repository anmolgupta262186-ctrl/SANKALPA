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


def test_custom_yes_no_template_round_trip_and_reserved_guard(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    import uuid

    from sqlalchemy.orm import Session

    from app.modules.templates.models import TrackerTemplate

    headers, uid = _create_user_and_login(
        migrated_app, migrated_client, "tpl_yn@example.com", use_setup=True
    )

    # 1. yes_no simple_binary (single_daily) round-trip
    sb_resp = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Morning Stretch",
            "entry_mode": "single_daily",
            "tracking_mode": "yes_no",
            "target_config_json": None,
        },
    )
    assert sb_resp.status_code == 201
    sb = sb_resp.json()
    assert [f["field_key"] for f in sb["fields"]] == ["achieved"]

    sb_tmpl_resp = migrated_client.post(
        "/api/v1/templates",
        headers=headers,
        json={"tracker_id": sb["id"], "name": "Stretch Template"},
    )
    assert sb_tmpl_resp.status_code == 201
    sb_tmpl = sb_tmpl_resp.json()
    # System-managed 'achieved' must NOT be exposed as a user-defined custom field
    assert sb_tmpl["definition_json"]["fields"] == []

    sb_inst_resp = migrated_client.post(
        f"/api/v1/templates/{sb_tmpl['id']}/instantiate",
        headers=headers,
        json={"name_override": "Evening Stretch"},
    )
    assert sb_inst_resp.status_code == 201, sb_inst_resp.text
    sb_inst = sb_inst_resp.json()
    assert sb_inst["tracking_mode"] == "yes_no"
    assert sb_inst["entry_mode"] == "single_daily"
    assert len(sb_inst["fields"]) == 1
    assert sb_inst["fields"][0]["field_key"] == "achieved"
    assert sb_inst["fields"][0]["aggregation_mode"] == "latest"

    sb_entry = migrated_client.post(
        f"/api/v1/trackers/{sb_inst['id']}/entries",
        headers=headers,
        json={"record_date": "2026-12-21", "values_json": {"achieved": True}},
    )
    assert sb_entry.status_code == 201
    assert sb_entry.json()["primary_boolean_value"] is True

    # 2. yes_no threshold_condition (multi_entry) with custom user field round-trip
    th_resp = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Screen Limit",
            "entry_mode": "multi_entry",
            "tracking_mode": "yes_no",
            "target_config_json": {
                "kind": "threshold_condition",
                "operator": "lte",
                "target_value": "60",
                "unit": "min",
                "condition_label": "Under 60 min",
            },
            "fields": [
                {
                    "field_key": "context",
                    "label": "Context",
                    "field_type": "text",
                    "is_required": False,
                    "aggregation_mode": "latest",
                }
            ],
        },
    )
    assert th_resp.status_code == 201, th_resp.text
    th = th_resp.json()

    th_tmpl_resp = migrated_client.post(
        "/api/v1/templates",
        headers=headers,
        json={"tracker_id": th["id"], "name": "Screen Limit Template"},
    )
    assert th_tmpl_resp.status_code == 201
    th_tmpl = th_tmpl_resp.json()
    assert [f["field_key"] for f in th_tmpl["definition_json"]["fields"]] == ["context"]
    assert th_tmpl["definition_json"]["entry_mode"] == "multi_entry"
    assert th_tmpl["definition_json"]["target_config_json"]["operator"] == "lte"
    assert th_tmpl["definition_json"]["target_config_json"]["target_value"] == "60"

    th_inst_resp = migrated_client.post(
        f"/api/v1/templates/{th_tmpl['id']}/instantiate",
        headers=headers,
        json={"name_override": "Weekend Screen Limit"},
    )
    assert th_inst_resp.status_code == 201, th_inst_resp.text
    th_inst = th_inst_resp.json()
    inst_fields = {f["field_key"]: f for f in th_inst["fields"]}
    assert set(inst_fields.keys()) == {"achieved", "context"}
    assert inst_fields["achieved"]["aggregation_mode"] == "count"

    e_pass = migrated_client.post(
        f"/api/v1/trackers/{th_inst['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"observed_value": "45", "context": "Morning"},
        },
    )
    e_fail = migrated_client.post(
        f"/api/v1/trackers/{th_inst['id']}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"observed_value": "90", "context": "Evening"},
        },
    )
    assert e_pass.status_code == 201 and e_pass.json()["primary_boolean_value"] is True
    assert e_fail.status_code == 201 and e_fail.json()["primary_boolean_value"] is False

    day_sum = migrated_client.get(
        "/api/v1/calendar/day/2026-12-21/summaries", headers=headers
    ).json()["summaries"]
    th_summary = next(s for s in day_sum if s["tracker_id"] == th_inst["id"])
    assert th_summary["status_kind"] == "partial"

    # 3. manual_input custom template round-trip remains intact
    mi_resp = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Coffee Spend",
            "entry_mode": "multi_entry",
            "tracking_mode": "manual_input",
            "fields": [
                {
                    "field_key": "amount",
                    "label": "Amount",
                    "field_type": "currency",
                    "unit": "INR",
                    "is_required": True,
                    "is_primary_metric": True,
                    "aggregation_mode": "sum",
                },
                {
                    "field_key": "kind",
                    "label": "Kind",
                    "field_type": "select",
                    "aggregation_mode": "latest",
                    "validation_json": {"options": [{"key": "espresso", "label": "Espresso"}]},
                },
            ],
        },
    )
    assert mi_resp.status_code == 201
    mi_tmpl = migrated_client.post(
        "/api/v1/templates",
        headers=headers,
        json={"tracker_id": mi_resp.json()["id"], "name": "Coffee Template"},
    ).json()
    assert [f["field_key"] for f in mi_tmpl["definition_json"]["fields"]] == ["amount", "kind"]
    mi_inst = migrated_client.post(
        f"/api/v1/templates/{mi_tmpl['id']}/instantiate",
        headers=headers,
        json={"name_override": "Tea Spend"},
    )
    assert mi_inst.status_code == 201
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{mi_inst.json()['id']}/entries",
            headers=headers,
            json={
                "record_date": "2026-12-21",
                "values_json": {"amount": "25.50", "kind": "espresso"},
            },
        ).status_code
        == 201
    )

    # 4. Reserved-field validation is NOT weakened on direct create or tampered template
    for reserved_key in ("achieved", "observed_value", "evaluation_source"):
        bad = migrated_client.post(
            "/api/v1/trackers",
            headers=headers,
            json={
                "name": f"Bad {reserved_key}",
                "tracking_mode": "yes_no",
                "fields": [
                    {
                        "field_key": reserved_key,
                        "label": "Reserved",
                        "field_type": "boolean" if reserved_key == "achieved" else "number",
                    }
                ],
            },
        )
        assert bad.status_code == 422, reserved_key
        assert bad.json()["error"]["code"] == "RESERVED_FIELD_KEY", reserved_key

    for tampered_key in ("observed_value", "evaluation_source"):
        tid = uuid.uuid4()
        with Session(migrated_app.state.engine) as db:
            db.add(
                TrackerTemplate(
                    id=tid,
                    user_id=uuid.UUID(uid),
                    template_key=f"user.tampered_{tampered_key}",
                    scope="user_custom",
                    name=f"Tampered {tampered_key}",
                    icon="activity",
                    definition_json={
                        "entry_mode": "single_daily",
                        "tracking_mode": "yes_no",
                        "fields": [
                            {
                                "field_key": tampered_key,
                                "label": "Tampered",
                                "field_type": "number",
                            }
                        ],
                    },
                )
            )
            db.commit()
        r_tamp = migrated_client.post(
            f"/api/v1/templates/{tid}/instantiate",
            headers=headers,
            json={},
        )
        assert r_tamp.status_code == 422, tampered_key
        assert r_tamp.json()["error"]["code"] == "RESERVED_FIELD_KEY", tampered_key
