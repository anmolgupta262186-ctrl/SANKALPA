"""Unit and API tests for M5 decoupled Gamification Engine, XP ledger, streaks & widgets."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.gamification.rules import (
    compute_level_progress,
    compute_perf_xp,
    compute_streak_metrics,
    xp_for_level,
)
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings


def _setup_user(client: TestClient, email: str = "gam@example.com") -> dict[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": email,
            "display_name": "Gam Owner",
            "password": "StrongPassword!123",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _create_second_user(app: FastAPI, client: TestClient, email: str) -> dict[str, str]:
    now = datetime.now(UTC)
    with Session(app.state.engine) as session:
        u = User(
            id=uuid.uuid4(),
            email=email,
            display_name="Other User",
            password_hash=hash_password("OtherStrongPass!123"),
            created_at_utc=now,
            updated_at_utc=now,
        )
        session.add(u)
        session.flush()
        session.add(
            UserSettings(
                user_id=u.id,
                targets_json=build_default_targets().model_dump(mode="json"),
                updated_at_utc=now,
            )
        )
        session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "OtherStrongPass!123"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _create_tracker(
    client: TestClient,
    headers: dict[str, str],
    *,
    name: str,
    visibility: str = "standard",
    scoring_enabled: bool = True,
    entry_mode: str = "multi_entry",
) -> str:
    payload: dict[str, Any] = {
        "name": name,
        "visibility": visibility,
        "entry_mode": entry_mode,
        "tracking_mode": "manual_input",
        "schedule_json": {"type": "daily"},
        "scoring_enabled": scoring_enabled,
        "scoring_weight": "10.00",
        "scoring_rule_type": "threshold_linear" if scoring_enabled else None,
        "scoring_config_json": {"field_key": "minutes", "target": "100"}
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


def test_rules_xp_curve_perf_and_non_punishing_streaks() -> None:
    assert xp_for_level(1) == 100
    assert xp_for_level(2) == 283
    assert xp_for_level(4) == 800

    p0 = compute_level_progress(0)
    assert p0.level == 1 and p0.current_level_xp == 0 and p0.xp_for_next_level == 100
    p1 = compute_level_progress(100)
    assert p1.level == 2 and p1.current_level_xp == 0 and p1.xp_for_next_level == 283

    assert compute_perf_xp(None) == 0
    assert compute_perf_xp(Decimal("0")) == 0
    assert compute_perf_xp(Decimal("80.00")) == 60
    assert compute_perf_xp(Decimal("100.00")) == 75

    today = date(2026, 12, 10)
    # Exempt day bridges without consuming grace token
    active = {date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 10)}
    exempt = {date(2026, 12, 9)}
    s_ex = compute_streak_metrics(today, active, exempt)
    assert s_ex.current_streak_days == 3
    assert s_ex.grace_tokens_available == 1

    # Single unlogged non-exempt day bridges via rolling 7d grace token
    active_gap1 = {date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 10)}
    s_g1 = compute_streak_metrics(today, active_gap1, set())
    assert s_g1.current_streak_days == 3
    assert s_g1.grace_tokens_available == 0
    assert s_g1.grace_days_used_last_7d == 1

    # Two unlogged non-exempt days inside 7d window break streak
    active_gap2 = {date(2026, 12, 5), date(2026, 12, 7), date(2026, 12, 10)}
    s_g2 = compute_streak_metrics(today, active_gap2, set())
    assert s_g2.current_streak_days == 1


def test_gamification_idempotency_anti_farming_privacy_and_historical_integrity(
    migrated_client: TestClient,
) -> None:
    headers = _setup_user(migrated_client)
    t_std = _create_tracker(migrated_client, headers, name="Focus Work")
    t_priv = _create_tracker(
        migrated_client,
        headers,
        name="Top Secret Private",
        visibility="private",
        scoring_enabled=False,
    )

    # 1. Private tracker entry grants ZERO XP and leaks nothing
    r_priv = migrated_client.post(
        f"/api/v1/trackers/{t_priv}/entries",
        headers=headers,
        json={"record_date": "2026-12-20", "values_json": {"minutes": "60"}},
    )
    assert r_priv.status_code == 201
    prof0 = migrated_client.get("/api/v1/gamification/profile", headers=headers).json()
    assert prof0["total_xp"] == 0

    # 2. First entry: daily_log(+10), valid(+15), perf(+60), first_step(+20),
    #    first_valid_day(+30), strong_day(+40)
    r1 = migrated_client.post(
        f"/api/v1/trackers/{t_std}/entries",
        headers=headers,
        json={"record_date": "2026-12-20", "values_json": {"minutes": "80"}},
    )
    assert r1.status_code == 201
    entry_id = r1.json()["id"]
    prof1 = migrated_client.get("/api/v1/gamification/profile", headers=headers).json()
    assert prof1["total_xp"] == 10 + 15 + 60 + 20 + 30 + 40

    # 3. Anti-over-tracking & anti-farming: extra entry, PATCH, delete+recreate -> ZERO duplicate XP
    r2 = migrated_client.post(
        f"/api/v1/trackers/{t_std}/entries",
        headers=headers,
        json={"record_date": "2026-12-20", "values_json": {"minutes": "20"}},
    )
    assert r2.status_code == 201
    assert (
        migrated_client.patch(
            f"/api/v1/entries/{entry_id}",
            headers=headers,
            json={"version": 1, "values_json": {"minutes": "90"}},
        ).status_code
        == 200
    )
    assert migrated_client.delete(f"/api/v1/entries/{entry_id}", headers=headers).status_code == 204
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{t_std}/entries",
            headers=headers,
            json={"record_date": "2026-12-20", "values_json": {"minutes": "100"}},
        ).status_code
        == 201
    )
    prof_after = migrated_client.get("/api/v1/gamification/profile", headers=headers).json()
    # Second entry raised daily score from 80 -> 100, unlocking ach:elite_day (+75) once,
    # while daily_log/daily_valid/daily_perf remain strictly idempotent (zero duplicate XP).
    assert prof_after["total_xp"] == prof1["total_xp"] + 75

    # Repeating delete/recreate/log never grants any more XP
    prof_repeat = migrated_client.get("/api/v1/gamification/profile", headers=headers).json()
    assert prof_repeat["total_xp"] == prof_after["total_xp"]

    # 4. Empty reflection grants 0 XP; real daily reflection grants XP once
    assert (
        migrated_client.put(
            "/api/v1/reflections/daily/2026-12-20",
            headers=headers,
            json={"wins_text": "   "},
        ).status_code
        == 200
    )
    assert (
        migrated_client.get("/api/v1/gamification/profile", headers=headers).json()["total_xp"]
        == prof_after["total_xp"]
    )
    assert (
        migrated_client.put(
            "/api/v1/reflections/daily/2026-12-20",
            headers=headers,
            json={"wins_text": "Shipped M5 tests", "mood_rating": 4},
        ).status_code
        == 200
    )
    prof_ref = migrated_client.get("/api/v1/gamification/profile", headers=headers).json()
    # +15 daily_reflect +20 ach:first_reflection
    assert prof_ref["total_xp"] == prof_after["total_xp"] + 35

    # 5. Historical XP preserved on formula change, recalculation & sync idempotency
    fm = migrated_client.post(
        "/api/v1/scoring/formulas",
        headers=headers,
        json={
            "version": "v2.1.0",
            "name": "Strict v2.1",
            "description": "Higher coverage.",
            "rubric_definition_json": {"min_coverage_pct": "80.00"},
            "activate": True,
        },
    )
    assert fm.status_code == 201
    assert (
        migrated_client.post(
            "/api/v1/scoring/recalculate",
            headers=headers,
            json={"from_date": "2026-12-20", "to_date": "2026-12-20", "formula_version": "v2.1.0"},
        ).status_code
        == 200
    )
    sync_res = migrated_client.post("/api/v1/gamification/sync", headers=headers)
    assert sync_res.status_code == 200
    assert sync_res.json()["newly_granted_count"] == 0
    assert sync_res.json()["profile"]["total_xp"] == prof_ref["total_xp"]

    # 6. Disable gamification pauses NEW grants while keeping historical ledger intact
    st = migrated_client.get("/api/v1/settings", headers=headers).json()
    upd = migrated_client.patch(
        "/api/v1/settings",
        headers=headers,
        json={"version": st["version"], "gamification_enabled": False},
    )
    assert upd.status_code == 200 and upd.json()["gamification_enabled"] is False

    assert (
        migrated_client.post(
            f"/api/v1/trackers/{t_std}/entries",
            headers=headers,
            json={"record_date": "2026-12-21", "values_json": {"minutes": "100"}},
        ).status_code
        == 201
    )
    prof_paused = migrated_client.get("/api/v1/gamification/profile", headers=headers).json()
    assert prof_paused["gamification_enabled"] is False
    assert prof_paused["total_xp"] == prof_ref["total_xp"]

    # Ensure zero private tracker leakage in history
    hist = migrated_client.get("/api/v1/gamification/history", headers=headers)
    assert hist.status_code == 200
    assert "Top Secret Private" not in hist.text

    # Alias /api/v1/analytics/gamification matches profile
    alias = migrated_client.get("/api/v1/analytics/gamification", headers=headers)
    assert alias.status_code == 200
    assert alias.json()["total_xp"] == prof_ref["total_xp"]

    # Achievements catalog returns 22 entries (10 ach + 6 milestones + 6 streak bonuses)
    cat = migrated_client.get("/api/v1/gamification/achievements", headers=headers).json()
    assert cat["total_count"] == 22
    assert cat["unlocked_count"] >= 4


def test_gamification_user_isolation_and_dashboard_widgets(
    migrated_app: FastAPI,
    migrated_client: TestClient,
) -> None:
    headers_a = _setup_user(migrated_client, "ga@example.com")
    headers_b = _create_second_user(migrated_app, migrated_client, "gb@example.com")

    t_a = _create_tracker(migrated_client, headers_a, name="A Habit")
    assert (
        migrated_client.post(
            f"/api/v1/trackers/{t_a}/entries",
            headers=headers_a,
            json={"record_date": "2026-12-22", "values_json": {"minutes": "100"}},
        ).status_code
        == 201
    )

    # User B has zero XP and empty history
    prof_b = migrated_client.get("/api/v1/gamification/profile", headers=headers_b).json()
    assert prof_b["total_xp"] == 0
    hist_b = migrated_client.get("/api/v1/gamification/history", headers=headers_b).json()
    assert hist_b["total_count"] == 0

    # Dashboard analytics_trend widget CRUD & batched today read
    w = migrated_client.post(
        "/api/v1/dashboard/widgets",
        headers=headers_a,
        json={"widget_type": "analytics_trend", "config_json": {"window": "30d"}, "size": "lg"},
    )
    assert w.status_code == 201, w.text
    dash = migrated_client.get("/api/v1/dashboard/today", headers=headers_a)
    assert dash.status_code == 200
    d_json = dash.json()
    assert d_json["gamification"]["total_xp"] > 0
    assert len(d_json["analytics_trend_30d"]) == 30
    assert any(item["widget_type"] == "analytics_trend" for item in d_json["widgets"])
