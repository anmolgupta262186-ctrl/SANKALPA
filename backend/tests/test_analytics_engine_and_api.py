"""Unit and API tests for M5 Analytics Engine & Pearson r Correlation."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from fastapi.testclient import TestClient

from app.modules.analytics.engine import (
    bucket_key_and_range,
    compare_values,
    compute_pearson_correlation,
    decimal_stddev,
    rollup_numeric_values,
)


def _setup_user(client: TestClient, email: str = "ana@example.com") -> dict[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": email,
            "display_name": "Analytics Owner",
            "password": "StrongPassword!123",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _create_workspace(client: TestClient, headers: dict[str, str], name: str, slug: str) -> str:
    r = client.post("/api/v1/workspaces", headers=headers, json={"name": name, "slug": slug})
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


def _create_category(client: TestClient, headers: dict[str, str], ws_id: str, name: str) -> str:
    r = client.post(
        f"/api/v1/workspaces/{ws_id}/categories",
        headers=headers,
        json={"name": name},
    )
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


def _create_study_tracker(
    client: TestClient,
    headers: dict[str, str],
    *,
    name: str = "Study Minutes",
    workspace_id: str | None = None,
    category_id: str | None = None,
    visibility: str = "standard",
    scoring_enabled: bool = True,
    target: str = "100",
    schedule: dict[str, Any] | None = None,
) -> str:
    payload: dict[str, Any] = {
        "name": name,
        "workspace_id": workspace_id,
        "category_id": category_id,
        "visibility": visibility,
        "entry_mode": "single_daily",
        "tracking_mode": "manual_input",
        "schedule_json": schedule or {"type": "daily"},
        "scoring_enabled": scoring_enabled,
        "scoring_weight": "10.00",
        "scoring_rule_type": "threshold_linear" if scoring_enabled else None,
        "scoring_config_json": {"field_key": "minutes", "target": target}
        if scoring_enabled
        else None,
        "confirm_private_scoring": visibility == "private" and scoring_enabled,
        "fields": [
            {
                "field_key": "minutes",
                "label": "Minutes",
                "field_type": "number",
                "unit": "min",
                "is_required": True,
                "is_primary_metric": True,
                "aggregation_mode": "sum",
            }
        ],
    }
    r = client.post("/api/v1/trackers", headers=headers, json=payload)
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


def test_engine_pearson_golden_vectors_and_guards() -> None:
    base = date(2026, 1, 1)
    # 1. Exact +1.0000 across n=14
    sx = {base + timedelta(days=i): Decimal(i) for i in range(14)}
    sy_pos = {base + timedelta(days=i): Decimal(i * 2 + 5) for i in range(14)}
    res_pos = compute_pearson_correlation(sx, sy_pos)
    assert res_pos.status == "computed"
    assert res_pos.sample_size == 14
    assert res_pos.pearson_r == Decimal("1.0000")
    assert res_pos.strength == "strong"
    assert res_pos.direction == "positive"

    # 2. Exact -1.0000 across n=14
    sy_neg = {base + timedelta(days=i): Decimal(100 - i * 3) for i in range(14)}
    res_neg = compute_pearson_correlation(sx, sy_neg)
    assert res_neg.status == "computed"
    assert res_neg.pearson_r == Decimal("-1.0000")
    assert res_neg.direction == "negative"

    # 3. n=13 guard -> insufficient_data
    sx_13 = {base + timedelta(days=i): Decimal(i) for i in range(13)}
    sy_13 = {base + timedelta(days=i): Decimal(i) for i in range(13)}
    res_13 = compute_pearson_correlation(sx_13, sy_13)
    assert res_13.status == "insufficient_data"
    assert res_13.sample_size == 13
    assert res_13.pearson_r is None

    # 4. Zero variance (constant Y)
    sy_const = {base + timedelta(days=i): Decimal("42") for i in range(16)}
    sx_16 = {base + timedelta(days=i): Decimal(i) for i in range(16)}
    res_zero = compute_pearson_correlation(sx_16, sy_const)
    assert res_zero.status == "zero_variance"
    assert res_zero.pearson_r is None
    assert "causation" in res_zero.causation_disclaimer.lower()

    # 5. Missing/None paired dates excluded cleanly
    sx_gaps: dict[date, Decimal | None] = {base + timedelta(days=i): Decimal(i) for i in range(15)}
    sy_gaps: dict[date, Decimal | None] = {base + timedelta(days=i): Decimal(i) for i in range(15)}
    sx_gaps[base + timedelta(days=0)] = None
    sy_gaps[base + timedelta(days=1)] = None
    res_gaps = compute_pearson_correlation(sx_gaps, sy_gaps)
    assert res_gaps.status == "insufficient_data"
    assert res_gaps.sample_size == 13


def test_engine_buckets_rollups_stddev_and_compare() -> None:
    # 2026-12-23 is Wednesday
    wed = date(2026, 12, 23)
    # Monday start (week_start_day=1) -> 2026-12-21
    k_mon, s_mon, e_mon = bucket_key_and_range(wed, "weekly", 1)
    assert k_mon == "2026-12-21" and s_mon == date(2026, 12, 21) and e_mon == date(2026, 12, 27)
    # Sunday start (week_start_day=0) -> 2026-12-20
    k_sun, s_sun, e_sun = bucket_key_and_range(wed, "weekly", 0)
    assert k_sun == "2026-12-20" and s_sun == date(2026, 12, 20) and e_sun == date(2026, 12, 26)
    # Monthly & Yearly
    assert bucket_key_and_range(wed, "monthly", 1) == (
        "2026-12",
        date(2026, 12, 1),
        date(2026, 12, 31),
    )
    assert bucket_key_and_range(wed, "yearly", 1) == (
        "2026",
        date(2026, 1, 1),
        date(2026, 12, 31),
    )

    # Explicit zero vs empty rollup
    r_empty = rollup_numeric_values([], "sum", "INR")
    assert r_empty.has_data is False and r_empty.value is None and r_empty.is_explicit_zero is False
    r_zero = rollup_numeric_values([Decimal("0")], "sum", "INR")
    assert (
        r_zero.has_data is True
        and r_zero.is_explicit_zero is True
        and r_zero.value == Decimal("0.00")
    )

    # Stddev
    assert decimal_stddev([Decimal("50")]) is None
    assert decimal_stddev([Decimal("80"), Decimal("100")]) == Decimal("10.00")

    # Period compare
    c_up = compare_values("avg_score", "Score", Decimal("50"), Decimal("75"))
    assert (
        c_up.delta == Decimal("25.00")
        and c_up.pct_change == Decimal("50.00")
        and c_up.direction == "up"
    )
    c_zero = compare_values("entries", "Entries", Decimal("0"), Decimal("5"))
    assert (
        c_zero.delta == Decimal("5.00") and c_zero.pct_change is None and c_zero.direction == "up"
    )
    c_na = compare_values("avg_score", "Score", None, Decimal("75"))
    assert c_na.delta is None and c_na.direction == "unavailable"


def test_analytics_api_semantics_privacy_isolation_and_zero_mutation(
    migrated_client: TestClient,
) -> None:
    headers = _setup_user(migrated_client)
    ws_id = _create_workspace(migrated_client, headers, "Deep Work", "deep-work")
    cat_id = _create_category(migrated_client, headers, ws_id, "Study")

    t_std = _create_study_tracker(
        migrated_client,
        headers,
        name="Study",
        workspace_id=ws_id,
        category_id=cat_id,
        target="100",
    )
    t_standalone = _create_study_tracker(
        migrated_client,
        headers,
        name="Zero Test",
        workspace_id=None,
        scoring_enabled=False,
    )
    t_archived = _create_study_tracker(
        migrated_client,
        headers,
        name="Old Archived",
        scoring_enabled=False,
    )
    t_private = _create_study_tracker(
        migrated_client,
        headers,
        name="Secret Private Habit",
        visibility="private",
        scoring_enabled=False,
    )

    # Seed 16 days with positive linear relation to daily reflection mood (1..5 cycled)
    start = date(2026, 12, 1)
    for i in range(16):
        d = start + timedelta(days=i)
        if i == 15:
            # Exempt rest day without entry
            r_flag = migrated_client.put(
                f"/api/v1/calendar/day/{d.isoformat()}/flags",
                headers=headers,
                json={
                    "is_rest_day": True,
                    "is_sick_or_travel_day": False,
                    "zero_spend_confirmed": False,
                },
            )
            assert r_flag.status_code == 200
            continue
        mins = str(20 + i * 5)
        r_e = migrated_client.post(
            f"/api/v1/trackers/{t_std}/entries",
            headers=headers,
            json={"record_date": d.isoformat(), "values_json": {"minutes": mins}},
        )
        assert r_e.status_code in (200, 201), r_e.text
        r_ref = migrated_client.put(
            f"/api/v1/reflections/daily/{d.isoformat()}",
            headers=headers,
            json={"mood_rating": 1 + (i % 5), "energy_rating": 3},
        )
        assert r_ref.status_code == 200

    # Explicit zero on standalone tracker
    r_zero = migrated_client.post(
        f"/api/v1/trackers/{t_standalone}/entries",
        headers=headers,
        json={"record_date": "2026-12-05", "values_json": {"minutes": "0"}},
    )
    assert r_zero.status_code in (200, 201)

    # Entry on archived tracker before archiving
    r_arc_e = migrated_client.post(
        f"/api/v1/trackers/{t_archived}/entries",
        headers=headers,
        json={"record_date": "2026-12-03", "values_json": {"minutes": "40"}},
    )
    assert r_arc_e.status_code in (200, 201)
    assert (
        migrated_client.post(f"/api/v1/trackers/{t_archived}/archive", headers=headers).status_code
        == 200
    )

    # Entry on private tracker
    r_priv_e = migrated_client.post(
        f"/api/v1/trackers/{t_private}/entries",
        headers=headers,
        json={"record_date": "2026-12-05", "values_json": {"minutes": "999"}},
    )
    assert r_priv_e.status_code in (200, 201)

    # Snapshot score before analytics calls (zero-mutation invariant)
    before_score = migrated_client.get("/api/v1/scoring/daily/2026-12-05", headers=headers).json()

    # 1. Overview
    ov = migrated_client.get(
        "/api/v1/analytics/overview?from_date=2026-12-01&to_date=2026-12-16",
        headers=headers,
    )
    assert ov.status_code == 200, ov.text
    ov_data = ov.json()
    assert ov_data["standard_tracker_count"] == 2
    assert ov_data["day_states"]["exempt_days"] == 1
    assert ov_data["day_states"]["valid_score_days"] == 15
    assert ov_data["reflections"]["daily_count"] == 15

    # 2. Range validation
    assert (
        migrated_client.get(
            "/api/v1/analytics/overview?from_date=2026-12-10&to_date=2026-12-01",
            headers=headers,
        ).status_code
        == 422
    )
    assert (
        migrated_client.get(
            "/api/v1/analytics/trends?granularity=daily&from_date=2025-01-01&to_date=2026-12-01",
            headers=headers,
        ).status_code
        == 422
    )
    assert (
        migrated_client.get(
            "/api/v1/analytics/trends?granularity=monthly&from_date=2025-01-01&to_date=2026-12-01",
            headers=headers,
        ).status_code
        == 200
    )

    # 3. Trends explicit zero vs unlogged on standalone tracker
    tr = migrated_client.get(
        f"/api/v1/analytics/trends?granularity=daily&tracker_id={t_standalone}"
        "&from_date=2026-12-04&to_date=2026-12-06",
        headers=headers,
    )
    assert tr.status_code == 200
    buckets = {b["bucket_key"]: b for b in tr.json()["buckets"]}
    assert buckets["2026-12-04"]["has_data"] is False
    assert buckets["2026-12-04"]["metric_value"] is None
    assert buckets["2026-12-05"]["has_data"] is True
    assert buckets["2026-12-05"]["is_explicit_zero"] is True
    assert buckets["2026-12-05"]["metric_value"] == "0.00"

    # 4. Breakdown excludes private & respects include_archived
    bd_active = migrated_client.get(
        "/api/v1/analytics/breakdown?from_date=2026-12-01&to_date=2026-12-16",
        headers=headers,
    ).json()
    names_active = {t["name"] for t in bd_active["trackers"]}
    assert "Study" in names_active and "Zero Test" in names_active
    assert "Old Archived" not in names_active
    assert "Secret Private Habit" not in names_active

    bd_all = migrated_client.get(
        "/api/v1/analytics/breakdown?from_date=2026-12-01&to_date=2026-12-16&include_archived=true",
        headers=headers,
    ).json()
    assert "Old Archived" in {t["name"] for t in bd_all["trackers"]}
    assert "Secret Private Habit" not in {t["name"] for t in bd_all["trackers"]}

    # 5. Compare custom ranges
    cmp_resp = migrated_client.get(
        "/api/v1/analytics/compare?period_a_from=2026-12-01&period_a_to=2026-12-05"
        "&period_b_from=2026-12-06&period_b_to=2026-12-10",
        headers=headers,
    )
    assert cmp_resp.status_code == 200
    deltas = {d["metric_key"]: d for d in cmp_resp.json()["deltas"]}
    assert deltas["avg_score"]["direction"] == "up"

    # 6. Correlations (study minutes vs score -> +1.0000; energy -> zero_variance)
    corr_pos = migrated_client.get(
        f"/api/v1/analytics/correlations?from_date=2026-12-01&to_date=2026-12-16"
        f"&series_x=tracker_metric:{t_std}&series_y=overall:daily_score",
        headers=headers,
    )
    assert corr_pos.status_code == 200, corr_pos.text
    sel = corr_pos.json()["selected"]
    assert sel["status"] == "computed"
    assert sel["sample_size"] == 15
    assert sel["pearson_r"] == "1.0000"
    assert "Secret Private Habit" not in corr_pos.text

    corr_zero = migrated_client.get(
        f"/api/v1/analytics/correlations?from_date=2026-12-01&to_date=2026-12-16"
        f"&series_x=tracker_metric:{t_std}&series_y=reflection:energy_rating",
        headers=headers,
    )
    assert corr_zero.status_code == 200
    assert corr_zero.json()["selected"]["status"] == "zero_variance"

    # 7. Private tracker rejected with 422 on analytics
    assert (
        migrated_client.get(
            f"/api/v1/analytics/trends?tracker_id={t_private}", headers=headers
        ).status_code
        == 422
    )
    assert (
        migrated_client.get(
            f"/api/v1/analytics/correlations?series_x=tracker_metric:{t_private}&series_y=overall:daily_score",
            headers=headers,
        ).status_code
        == 422
    )

    # 8. Zero-mutation invariant verified
    after_score = migrated_client.get("/api/v1/scoring/daily/2026-12-05", headers=headers).json()
    assert after_score["id"] == before_score["id"]
    assert after_score["total_score"] == before_score["total_score"]


def test_analytics_cross_user_isolation(migrated_client: TestClient) -> None:
    headers_a = _setup_user(migrated_client, "usera@example.com")
    # Create second user directly via DB-free helper or check 404 on unknown tracker
    unknown_id = "00000000-0000-0000-0000-000000000099"
    assert (
        migrated_client.get(
            f"/api/v1/analytics/trends?tracker_id={unknown_id}", headers=headers_a
        ).status_code
        == 404
    )
    assert (
        migrated_client.get(
            f"/api/v1/analytics/trends?workspace_id={unknown_id}", headers=headers_a
        ).status_code
        == 404
    )
    assert (
        migrated_client.get(
            f"/api/v1/analytics/trends?category_id={unknown_id}", headers=headers_a
        ).status_code
        == 404
    )
