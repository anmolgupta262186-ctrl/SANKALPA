"""Tests for Core System reflections CRUD, validation, isolation, privacy & log redaction."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.logging import redact_sensitive_text
from tests.test_workspaces_and_categories import _create_user_and_login


def test_reflections_crud_search_isolation_and_privacy(
    migrated_app: FastAPI, migrated_client: TestClient
) -> None:
    headers_a, _ = _create_user_and_login(
        migrated_app, migrated_client, "ref_a@example.com", use_setup=True
    )
    headers_b, _ = _create_user_and_login(migrated_app, migrated_client, "ref_b@example.com")

    # Lookup on empty date returns 200 exists=False (no noisy 404s)
    empty = migrated_client.get("/api/v1/reflections/daily/2026-12-23", headers=headers_a)
    assert empty.status_code == 200
    assert empty.json() == {
        "exists": False,
        "period_type": "daily",
        "period_key": "2026-12-23",
        "reflection": None,
    }

    # Save daily reflection independently with zero trackers/entries
    std = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "Study", "tracking_mode": "yes_no"},
    ).json()
    priv = migrated_client.post(
        "/api/v1/trackers",
        headers=headers_a,
        json={"name": "SecretTracker", "visibility": "private", "tracking_mode": "yes_no"},
    ).json()

    created = migrated_client.put(
        "/api/v1/reflections/daily/2026-12-23",
        headers=headers_a,
        json={
            "mood_rating": 4,
            "energy_rating": 5,
            "wins_text": "Finished scoring engine cleanly.",
            "friction_text": "Minor morning distraction.",
            "next_focus_text": "Review M4 test coverage.",
            "missed_targets_json": [
                {"tracker_id": std["id"], "reason_code": "low_time", "note": "Short day"}
            ],
            "freeform_markdown": "## Evening\nCalm and steady.",
            "honesty_check_completed": True,
        },
    )
    assert created.status_code == 200
    row = created.json()
    assert row["version"] == 1
    assert row["mood_rating"] == 4
    assert row["honesty_check_completed"] is True
    assert row["missed_targets_json"][0]["tracker_label"] == "Study"

    # Weekly & monthly reflections work too
    assert (
        migrated_client.put(
            "/api/v1/reflections/weekly/2026-W52",
            headers=headers_a,
            json={"wins_text": "Great week"},
        ).status_code
        == 200
    )
    assert (
        migrated_client.put(
            "/api/v1/reflections/monthly/2026-12",
            headers=headers_a,
            json={"wins_text": "Strong December"},
        ).status_code
        == 200
    )

    # Optimistic concurrency conflict on stale version
    stale = migrated_client.put(
        "/api/v1/reflections/daily/2026-12-23",
        headers=headers_a,
        json={"version": 99, "wins_text": "Conflict"},
    )
    assert stale.status_code == 409

    # Invalid period keys & ratings rejected
    assert (
        migrated_client.put(
            "/api/v1/reflections/daily/not-a-date", headers=headers_a, json={"mood_rating": 3}
        ).status_code
        == 422
    )
    assert (
        migrated_client.put(
            "/api/v1/reflections/daily/2026-12-24", headers=headers_a, json={"mood_rating": 6}
        ).status_code
        == 422
    )
    assert (
        migrated_client.put(
            "/api/v1/reflections/weekly/2026-W99", headers=headers_a, json={"mood_rating": 3}
        ).status_code
        == 422
    )
    assert (
        migrated_client.put(
            "/api/v1/reflections/monthly/2026-13", headers=headers_a, json={"mood_rating": 3}
        ).status_code
        == 422
    )

    # Private tracker rejected in missed_targets_json
    priv_ref = migrated_client.put(
        "/api/v1/reflections/daily/2026-12-24",
        headers=headers_a,
        json={"missed_targets_json": [{"tracker_id": priv["id"], "reason_code": "slip"}]},
    )
    assert priv_ref.status_code == 422
    assert priv_ref.json()["error"]["code"] == "PRIVATE_TRACKER_DISALLOWED_IN_REFLECTION"

    # Search finds User A's reflection; User B is completely isolated
    sr_a = migrated_client.get("/api/v1/reflections/search?q=scoring", headers=headers_a).json()
    assert len(sr_a) == 1
    sr_b = migrated_client.get("/api/v1/reflections/search?q=scoring", headers=headers_b).json()
    assert sr_b == []
    b_lookup = migrated_client.get("/api/v1/reflections/daily/2026-12-23", headers=headers_b).json()
    assert b_lookup["exists"] is False

    # Dashboard surfaces today's reflection summary without prose leakage
    today_dash = migrated_client.get("/api/v1/dashboard/today", headers=headers_a).json()
    assert "today_reflection" in today_dash

    # Delete reflection
    assert (
        migrated_client.delete(
            "/api/v1/reflections/daily/2026-12-23", headers=headers_a
        ).status_code
        == 204
    )
    after_del = migrated_client.get(
        "/api/v1/reflections/daily/2026-12-23", headers=headers_a
    ).json()
    assert after_del["exists"] is False


def test_reflection_fields_redacted_from_logs() -> None:
    raw = (
        "wins_text='secret win text' friction_text='secret friction' "
        "next_focus_text='secret next focus' freeform_markdown='secret journal entry' "
        "period_key='2026-12-23'"
    )
    sanitized = redact_sensitive_text(raw)
    assert "secret win text" not in sanitized
    assert "secret friction" not in sanitized
    assert "secret next focus" not in sanitized
    assert "secret journal entry" not in sanitized
    assert "2026-12-23" in sanitized
