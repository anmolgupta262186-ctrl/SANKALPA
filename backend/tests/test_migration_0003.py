"""Tests for M4 migration 0003_scoring_v2_and_reflections, ORM parity & constraints."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from alembic import command
from app.core.database import build_engine
from app.models.registry import Base
from app.modules.auth.models import User
from app.modules.reflections.models import Reflection
from app.modules.scoring.models import (
    DailyScore,
    ScoringFormulaVersion,
    TrackerScoreSnapshot,
)
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings
from app.modules.trackers.models import Tracker

M4_TABLES = {"daily_scores", "tracker_score_snapshots", "reflections"}


def _alembic_cfg(db_url: str) -> Config:
    backend_dir = Path(__file__).resolve().parent.parent
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.attributes["database_url"] = db_url
    cfg.attributes["skip_logging_config"] = True
    return cfg


def test_migration_0003_chain_round_trip_and_orm_parity(tmp_path: Path) -> None:
    db_dir = tmp_path / "m4_mig"
    db_dir.mkdir()
    db_url = f"sqlite:///{db_dir / 'sankalpa.db'}"
    cfg = _alembic_cfg(db_url)

    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0004_gamification_events"]
    rev3 = script.get_revision("0003_scoring_v2_and_reflections")
    assert rev3 is not None and rev3.down_revision == "0002b_configurable_platform_core"

    command.upgrade(cfg, "0003_scoring_v2_and_reflections")
    eng = build_engine(db_url)
    try:
        insp = inspect(eng)
        db_tables = set(insp.get_table_names()) - {"alembic_version"}
        assert len(db_tables) == 19
        assert M4_TABLES.issubset(db_tables)
        assert db_tables == set(Base.metadata.tables.keys()) - {"gamification_events"}

        for table_name, table in Base.metadata.tables.items():
            if table_name == "gamification_events":
                continue
            db_cols = {c["name"] for c in insp.get_columns(table_name)}
            orm_cols = {c.name for c in table.columns}
            if table_name == "user_settings":
                orm_cols = orm_cols - {"gamification_enabled"}
            assert db_cols == orm_cols, f"Column mismatch on {table_name}"

        with eng.connect() as conn:
            assert conn.execute(text("PRAGMA foreign_keys;")).scalar() == 1

        with Session(eng) as session:
            v1 = session.get(ScoringFormulaVersion, "v1.0.0")
            v2 = session.get(ScoringFormulaVersion, "v2.0.0")
            assert v1 is not None and v1.is_deprecated is False
            assert v2 is not None and v2.is_deprecated is False
            assert v2.rubric_definition_json["engine"] == "v2_configurable"
            assert len(v2.rubric_definition_json["supported_rules"]) == 8
    finally:
        eng.dispose()

    # Downgrade to 0002b resets active_formula_version v2.0.0 -> v1.0.0,
    # keeps v1.0.0, and removes v2.0.0 + M4 tables
    eng = build_engine(db_url)
    try:
        with Session(eng) as session:
            now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=UTC)
            u = User(
                id=uuid.uuid4(),
                email="downgrade@example.com",
                display_name="DG",
                password_hash="argon2id-hash",
                created_at_utc=now,
                updated_at_utc=now,
            )
            session.add(u)
            session.flush()
            session.execute(
                text(
                    "INSERT INTO user_settings ("
                    "user_id, timezone, currency, week_start_day, targets_json, "
                    "active_formula_version, scoring_missing_policy, scoring_min_coverage_pct, "
                    "hide_private_mode, vault_enabled, vault_autolock_seconds, "
                    "vault_include_restraint_signal, updated_at_utc, version"
                    ") VALUES ("
                    ":uid, 'Asia/Kolkata', 'INR', 1, '{}', "
                    "'v2.0.0', 'normalize_active', 50.00, "
                    "0, 0, 300, 0, :now, 1"
                    ")"
                ),
                {"uid": u.id.hex, "now": now.strftime("%Y-%m-%d %H:%M:%S.%f")},
            )
            session.commit()
            dg_user_id = u.id
    finally:
        eng.dispose()

    command.downgrade(cfg, "0002b_configurable_platform_core")
    eng = build_engine(db_url)
    try:
        db_tables = set(inspect(eng).get_table_names()) - {"alembic_version"}
        assert len(db_tables) == 16
        assert M4_TABLES.isdisjoint(db_tables)
        with Session(eng) as session:
            assert session.get(ScoringFormulaVersion, "v1.0.0") is not None
            assert session.get(ScoringFormulaVersion, "v2.0.0") is None
            active_ver = session.execute(
                text("SELECT active_formula_version FROM user_settings WHERE user_id = :uid"),
                {"uid": dg_user_id.hex},
            ).scalar()
            assert active_ver == "v1.0.0"
    finally:
        eng.dispose()

    # Full downgrade to base and re-upgrade to 0003 (and head=0004)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "0003_scoring_v2_and_reflections")
    eng = build_engine(db_url)
    try:
        assert len(set(inspect(eng).get_table_names()) - {"alembic_version"}) == 19
    finally:
        eng.dispose()


def test_migration_0003_constraints_and_snapshot_preservation(tmp_path: Path) -> None:
    db_dir = tmp_path / "m4_constraints"
    db_dir.mkdir()
    db_url = f"sqlite:///{db_dir / 'sankalpa.db'}"
    command.upgrade(_alembic_cfg(db_url), "head")

    eng = build_engine(db_url)
    now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=UTC)
    today = date(2026, 12, 23)
    try:
        with Session(eng) as session:
            user = User(
                id=uuid.uuid4(),
                email="m4c@example.com",
                display_name="M4",
                password_hash="argon2id-hash",
                created_at_utc=now,
                updated_at_utc=now,
            )
            session.add(user)
            session.flush()

            us = UserSettings(
                user_id=user.id,
                targets_json=build_default_targets().model_dump(mode="json"),
                updated_at_utc=now,
            )
            session.add(us)
            session.commit()
            assert us.scoring_min_coverage_pct == Decimal("50.00")

            # CHECK scoring_min_coverage_pct <= 100
            us.scoring_min_coverage_pct = Decimal("150.00")
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Tracker + DailyScore + TrackerScoreSnapshot ON DELETE SET NULL preservation
            tracker = Tracker(
                id=uuid.uuid4(),
                user_id=user.id,
                name="Deep Study",
                entry_mode="single_daily",
                schedule_json={"type": "daily"},
                status_config_json={},
            )
            session.add(tracker)
            session.flush()

            ds1 = DailyScore(
                id=uuid.uuid4(),
                user_id=user.id,
                record_date=today,
                formula_version="v2.0.0",
                total_score=Decimal("87.50"),
                coverage_pct=Decimal("100.00"),
                min_coverage_pct_snapshot=Decimal("50.00"),
                active_trackers_count=1,
                scheduled_scored_count=1,
                is_valid_day=True,
                missing_policy_used="normalize_active",
                config_snapshot_json={},
                is_current=True,
                computed_at_utc=now,
            )
            session.add(ds1)
            session.flush()

            snap = TrackerScoreSnapshot(
                id=uuid.uuid4(),
                daily_score_id=ds1.id,
                user_id=user.id,
                tracker_id=tracker.id,
                tracker_name_snapshot="Deep Study",
                weight_snapshot=Decimal("20.00"),
                rule_type_snapshot="threshold_linear",
                score=Decimal("8.75"),
                data_status="logged",
                inputs_snapshot_json={},
            )
            session.add(snap)
            session.commit()

            # Duplicate is_current=True for same (user_id, record_date) fails
            session.add(
                DailyScore(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    record_date=today,
                    formula_version="v2.0.0",
                    total_score=Decimal("50.00"),
                    coverage_pct=Decimal("100.00"),
                    min_coverage_pct_snapshot=Decimal("50.00"),
                    active_trackers_count=1,
                    scheduled_scored_count=1,
                    is_valid_day=True,
                    missing_policy_used="normalize_active",
                    config_snapshot_json={},
                    is_current=True,
                    computed_at_utc=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Deleting tracker preserves snapshot row with tracker_id=None
            user_id = user.id
            snap_id = snap.id
            tracker_row = session.get(Tracker, tracker.id)
            assert tracker_row is not None
            session.delete(tracker_row)
            session.commit()
            session.expunge_all()

            preserved = session.scalar(
                select(TrackerScoreSnapshot).where(TrackerScoreSnapshot.id == snap_id)
            )
            assert preserved is not None
            assert preserved.tracker_id is None
            assert preserved.tracker_name_snapshot == "Deep Study"
            assert preserved.score == Decimal("8.75")

            # Reflection unique + mood CHECK 1..5
            session.add(
                Reflection(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    period_type="daily",
                    period_key="2026-12-23",
                    mood_rating=4,
                    energy_rating=3,
                )
            )
            session.commit()

            session.add(
                Reflection(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    period_type="daily",
                    period_key="2026-12-23",
                    mood_rating=5,
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            session.add(
                Reflection(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    period_type="daily",
                    period_key="2026-12-24",
                    mood_rating=6,
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()
    finally:
        eng.dispose()
