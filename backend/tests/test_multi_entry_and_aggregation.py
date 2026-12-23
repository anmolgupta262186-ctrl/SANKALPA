"""Tests for multi-entry tracking, exact Decimal aggregation, group_by, tz & lifecycle (ARD-15)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.test_workspaces_and_categories import _create_user_and_login


def test_expense_aggregation_exact_decimal_groups_empty_vs_zero_and_mode_conflict(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "agg@example.com", use_setup=True
    )

    # Create Expense tracker with currency INR + select category + multi_select tags
    trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={
            "name": "Expenses",
            "entry_mode": "multi_entry",
            "fields": [
                {
                    "field_key": "amount",
                    "label": "Amount",
                    "field_type": "currency",
                    "unit": "INR",
                    "is_required": True,
                    "is_primary_metric": True,
                    "aggregation_mode": "sum",
                    "validation_json": {"currency_code": "INR", "min": "0", "decimals": 2},
                },
                {
                    "field_key": "category",
                    "label": "Category",
                    "field_type": "select",
                    "aggregation_mode": "count",
                    "validation_json": {
                        "options": [
                            {"key": "food", "label": "Food"},
                            {"key": "transport", "label": "Transport"},
                        ]
                    },
                },
                {
                    "field_key": "tags",
                    "label": "Tags",
                    "field_type": "multi_select",
                    "aggregation_mode": "count",
                    "validation_json": {
                        "options": [
                            {"key": "essential", "label": "Essential"},
                            {"key": "work", "label": "Work"},
                        ]
                    },
                },
            ],
        },
    ).json()
    tid = trk["id"]

    # Classic float drift check: 0.10 + 0.20 == "0.30" exactly
    e1 = migrated_client.post(
        f"/api/v1/trackers/{tid}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"amount": "0.10", "category": "food", "tags": ["essential", "work"]},
        },
    ).json()
    migrated_client.post(
        f"/api/v1/trackers/{tid}/entries",
        headers=headers,
        json={
            "record_date": "2026-12-21",
            "values_json": {"amount": "0.20", "category": "transport", "tags": ["essential"]},
        },
    )
    # Explicit zero on 2026-12-22 (Q12: distinct from empty 2026-12-23!)
    migrated_client.post(
        f"/api/v1/trackers/{tid}/entries",
        headers=headers,
        json={"record_date": "2026-12-22", "values_json": {"amount": "0.00"}},
    )

    # Disjoint select grouping
    agg_select = migrated_client.get(
        f"/api/v1/trackers/{tid}/aggregations?period=daily&from=2026-12-21&to=2026-12-23&group_by_field_key=category",
        headers=headers,
    ).json()
    assert agg_select["totals"]["fields"]["amount"]["sum"] == "0.30"
    assert agg_select["totals"]["fields"]["amount"]["avg"] == "0.10"
    assert agg_select["totals"]["fields"]["amount"]["min"] == "0.00"
    assert agg_select["totals"]["fields"]["amount"]["max"] == "0.20"
    assert agg_select["is_disjoint_partition"] is True
    assert agg_select["overlap_notice"] is None

    # Q12: Explicit 0.00 vs empty period
    buckets = {b["period_key"]: b for b in agg_select["buckets"]}
    assert buckets["2026-12-22"]["has_entries"] is True
    assert buckets["2026-12-22"]["fields"]["amount"]["sum"] == "0.00"
    assert buckets["2026-12-23"]["has_entries"] is False
    assert buckets["2026-12-23"]["entry_count"] == 0
    assert buckets["2026-12-23"]["fields"]["amount"]["sum"] is None

    # Disjoint groups: food, transport, uncategorized (None)
    grp_map = {g["group_key"]: g for g in agg_select["groups"]}
    assert grp_map["food"]["share_pct"] == "33.33"
    assert grp_map["transport"]["share_pct"] == "66.67"
    assert grp_map[None]["label"] == "Uncategorized"

    # Q11: Non-disjoint multi_select grouping -> share_pct=None + overlap_notice
    agg_tags = migrated_client.get(
        f"/api/v1/trackers/{tid}/aggregations?period=custom&from=2026-12-21&to=2026-12-23&group_by_field_key=tags",
        headers=headers,
    ).json()
    assert agg_tags["is_disjoint_partition"] is False
    assert agg_tags["overlap_notice"] is not None
    assert all(g["share_pct"] is None for g in agg_tags["groups"])

    # Incompatible aggregation mode rejected
    bad_agg = migrated_client.get(
        f"/api/v1/trackers/{tid}/aggregations?period=daily&from=2026-12-21&to=2026-12-23&fields=category&aggregation=sum",
        headers=headers,
    )
    assert bad_agg.status_code == 422
    assert bad_agg.json()["error"]["code"] == "INCOMPATIBLE_AGGREGATION_MODE"

    # Q10: multi_entry -> single_daily rejected while 2026-12-21 has 2 entries
    downgrade = migrated_client.patch(
        f"/api/v1/trackers/{tid}",
        headers=headers,
        json={"version": 1, "entry_mode": "single_daily"},
    )
    assert downgrade.status_code == 409
    assert downgrade.json()["error"]["code"] == "ENTRY_MODE_CONFLICT"

    # Cross-date PATCH dual recompute (move e1 to 2026-12-23)
    moved = migrated_client.patch(
        f"/api/v1/entries/{e1['id']}",
        headers=headers,
        json={"version": 1, "record_date": "2026-12-23"},
    )
    assert moved.status_code == 200
    day21 = migrated_client.get("/api/v1/calendar/day/2026-12-21/summaries", headers=headers).json()
    day23 = migrated_client.get("/api/v1/calendar/day/2026-12-23/summaries", headers=headers).json()
    assert next(s for s in day21["summaries"] if s["tracker_id"] == tid)["entry_count"] == 1
    assert (
        next(s for s in day23["summaries"] if s["tracker_id"] == tid)["aggregated_value"]
        == "0.1000"
    )

    # Deleting final entry on 2026-12-23 resets summary to unlogged / empty
    assert migrated_client.delete(f"/api/v1/entries/{e1['id']}", headers=headers).status_code == 204
    day23_after = migrated_client.get(
        "/api/v1/calendar/day/2026-12-23/summaries", headers=headers
    ).json()
    s23 = next(s for s in day23_after["summaries"] if s["tracker_id"] == tid)
    assert s23["entry_count"] == 0
    assert s23["aggregated_value"] is None
    assert s23["field_aggregates_json"] == {}
    assert s23["status_kind"] == "unlogged"


def test_omitted_record_date_derives_from_user_timezone_and_rejects_naive(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers, _ = _create_user_and_login(
        migrated_app, migrated_client, "tz@example.com", use_setup=True
    )
    # User timezone is Asia/Kolkata (UTC+5:30). 2026-12-20T20:00:00Z == 2026-12-21 01:30 IST.
    trk = migrated_client.post(
        "/api/v1/trackers",
        headers=headers,
        json={"name": "Water", "tracking_mode": "yes_no"},
    ).json()
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{trk['id']}/entries",
            headers=headers,
            json={"occurred_at_utc": "2026-12-20T20:00:00", "values_json": {"achieved": True}},
        ).status_code
        == 422
    )
    ok = migrated_client.post(
        f"/api/v1/trackers/{trk['id']}/entries",
        headers=headers,
        json={"occurred_at_utc": "2026-12-20T20:00:00Z", "values_json": {"achieved": True}},
    )
    assert ok.status_code == 201
    assert ok.json()["record_date"] == "2026-12-21"
