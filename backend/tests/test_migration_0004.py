"""Tests for M5 migration 0004_gamification_events, ORM parity, checks & downgrade safety."""

import uuid
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from alembic import command
from app.core.database import build_engine
from app.models.registry import Base
from app.modules.auth.models import User
from app.modules.dashboard.models import DashboardWidget
from app.modules.gamification.models import GamificationEvent
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings


def _alembic_cfg(db_url: str) -> Config:
    backend_dir = Path(__file__).resolve().parent.parent
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.attributes["database_url"] = db_url
    cfg.attributes["skip_logging_config"] = True
    return cfg


def test_migration_0004_head_orm_parity_and_round_trip(tmp_path: Path) -> None:
    db_dir = tmp_path / "m5_mig"
    db_dir.mkdir()
    db_url = f"sqlite:///{db_dir / 'sankalpa.db'}"
    cfg = _alembic_cfg(db_url)

    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0004_gamification_events"]
    rev4 = script.get_revision("0004_gamification_events")
    assert rev4 is not None and rev4.down_revision == "0003_scoring_v2_and_reflections"

    command.upgrade(cfg, "head")
    eng = build_engine(db_url)
    try:
        insp = inspect(eng)
        db_tables = set(insp.get_table_names()) - {"alembic_version"}
        assert len(db_tables) == 20
        assert "gamification_events" in db_tables
        assert db_tables == set(Base.metadata.tables.keys())

        for table_name, table in Base.metadata.tables.items():
            db_cols = {c["name"] for c in insp.get_columns(table_name)}
            orm_cols = {c.name for c in table.columns}
            assert db_cols == orm_cols, f"Column mismatch on {table_name}"

            db_indexes = {idx["name"] for idx in insp.get_indexes(table_name) if idx["name"]}
            orm_indexes = {idx.name for idx in table.indexes if idx.name}
            assert orm_indexes.issubset(db_indexes), (
                f"Missing indexes on {table_name}: {orm_indexes - db_indexes}"
            )

        with eng.connect() as conn:
            assert conn.execute(text("PRAGMA foreign_keys;")).scalar() == 1

        # Seed analytics_trend widget, downgrade to 0003 must remove it cleanly
        now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=UTC)
        with Session(eng) as session:
            u = User(
                id=uuid.uuid4(),
                email="m5dg@example.com",
                display_name="M5",
                password_hash="argon2id-hash",
                created_at_utc=now,
                updated_at_utc=now,
            )
            session.add(u)
            session.flush()
            us = UserSettings(
                user_id=u.id,
                targets_json=build_default_targets().model_dump(mode="json"),
                updated_at_utc=now,
            )
            session.add(us)
            session.add(
                DashboardWidget(
                    id=uuid.uuid4(),
                    user_id=u.id,
                    widget_type="analytics_trend",
                    config_json={"window": "30d"},
                    size="md",
                    sort_order=0,
                )
            )
            session.commit()
            assert us.gamification_enabled is True
    finally:
        eng.dispose()

    command.downgrade(cfg, "0003_scoring_v2_and_reflections")
    eng = build_engine(db_url)
    try:
        db_tables = set(inspect(eng).get_table_names()) - {"alembic_version"}
        assert len(db_tables) == 19
        assert "gamification_events" not in db_tables
        with eng.connect() as conn:
            cols = {r[1] for r in conn.execute(text("PRAGMA table_info(user_settings)")).all()}
            assert "gamification_enabled" not in cols
            trend_cnt = conn.execute(
                text("SELECT COUNT(*) FROM dashboard_widgets WHERE widget_type = 'analytics_trend'")
            ).scalar()
            assert trend_cnt == 0
    finally:
        eng.dispose()

    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    eng = build_engine(db_url)
    try:
        assert len(set(inspect(eng).get_table_names()) - {"alembic_version"}) == 20
    finally:
        eng.dispose()


def test_migration_0004_gamification_constraints(tmp_path: Path) -> None:
    db_dir = tmp_path / "m5_checks"
    db_dir.mkdir()
    db_url = f"sqlite:///{db_dir / 'sankalpa.db'}"
    command.upgrade(_alembic_cfg(db_url), "head")

    eng = build_engine(db_url)
    now = datetime(2026, 12, 23, 12, 0, 0, tzinfo=UTC)
    today = date(2026, 12, 23)
    try:
        with Session(eng) as session:
            u = User(
                id=uuid.uuid4(),
                email="m5c@example.com",
                display_name="M5",
                password_hash="argon2id-hash",
                created_at_utc=now,
                updated_at_utc=now,
            )
            session.add(u)
            session.flush()
            user_id = u.id

            session.add(
                GamificationEvent(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    record_date=today,
                    event_type="milestone_bonus",
                    code="ms:active_days_10",
                    xp_delta=50,
                    created_at_utc=now,
                )
            )
            session.commit()

            # Duplicate (user_id, code) rejected
            session.add(
                GamificationEvent(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    record_date=today,
                    event_type="milestone_bonus",
                    code="ms:active_days_10",
                    xp_delta=50,
                    created_at_utc=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Negative xp_delta rejected
            session.add(
                GamificationEvent(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    record_date=today,
                    event_type="daily_xp",
                    code="daily_log:neg",
                    xp_delta=-5,
                    created_at_utc=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Invalid event_type rejected
            session.add(
                GamificationEvent(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    record_date=today,
                    event_type="loot_box",
                    code="bad:code",
                    xp_delta=10,
                    created_at_utc=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Analytics trend widget accepted
            session.add(
                DashboardWidget(
                    id=uuid.uuid4(),
                    user_id=user_id,
                    widget_type="analytics_trend",
                    config_json={"window": "7d"},
                    size="md",
                    sort_order=0,
                )
            )
            session.commit()
    finally:
        eng.dispose()
