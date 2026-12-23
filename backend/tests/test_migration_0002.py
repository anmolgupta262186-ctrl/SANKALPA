"""Comprehensive tests for M2 Stage 1 migrations (0002a/0002b), ORM parity, seeds & checks."""

import re
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from alembic import command
from app.core.database import build_engine
from app.models.registry import Base
from app.modules.auth.models import PasswordResetToken, User
from app.modules.calendar.models import (
    CalendarDayMark,
    CalendarStatusPreset,
    TrackerDailySummary,
)
from app.modules.dashboard.models import DashboardWidget
from app.modules.scoring.models import ScoringFormulaVersion
from app.modules.templates.models import TrackerTemplate
from app.modules.templates.starter_seeds import STARTER_TEMPLATE_SEEDS
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField
from app.modules.workspaces.models import TrackerCategory, Workspace

M1_TABLES: set[str] = {
    "users",
    "auth_sessions",
    "user_settings",
    "daily_records",
    "scoring_formula_versions",
}
M2A_TABLES: set[str] = {"password_reset_tokens"}
M2B_TABLES: set[str] = {
    "workspaces",
    "tracker_categories",
    "trackers",
    "tracker_fields",
    "tracker_entries",
    "tracker_daily_summaries",
    "tracker_templates",
    "dashboard_widgets",
    "calendar_status_presets",
    "calendar_day_marks",
}
ALL_STAGE1_TABLES: set[str] = M1_TABLES | M2A_TABLES | M2B_TABLES

EXPECTED_STARTER_KEYS: set[str] = {
    "starter.study_productivity",
    "starter.digital_discipline",
    "starter.nutrition",
    "starter.fitness_activity",
    "starter.sleep_recovery",
    "starter.personal_habits",
    "starter.financial_discipline",
    "starter.goal_completion",
    "starter.time_management",
    "starter.self_discipline_reflection",
}
ALLOWED_FIELD_TYPES: set[str] = {
    "boolean",
    "number",
    "duration",
    "rating",
    "checklist",
    "text",
    "select",
    "multi_select",
    "currency",
    "time_of_day",
}
NUMERIC_FIELD_TYPES: set[str] = {"number", "duration", "currency", "rating"}
NUMERIC_AGG_MODES: set[str] = {"sum", "avg", "min", "max"}
FIELD_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def _make_alembic_config(database_url: str) -> Config:
    backend_dir = Path(__file__).resolve().parent.parent
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.attributes["database_url"] = database_url
    cfg.attributes["skip_logging_config"] = True
    return cfg


def _make_user(session: Session, email: str = "owner@example.com") -> User:
    now = datetime(2026, 12, 21, 12, 0, 0, tzinfo=UTC)
    user = User(
        id=uuid.uuid4(),
        email=email,
        display_name="Owner",
        password_hash="argon2id-test-hash",
        created_at_utc=now,
        updated_at_utc=now,
    )
    session.add(user)
    session.flush()
    return user


def _make_workspace(session: Session, user_id: uuid.UUID, slug: str = "life") -> Workspace:
    ws = Workspace(id=uuid.uuid4(), user_id=user_id, slug=slug, name="Life")
    session.add(ws)
    session.flush()
    return ws


def _make_tracker(
    session: Session,
    user_id: uuid.UUID,
    *,
    workspace_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    entry_mode: str = "multi_entry",
    tracking_mode: str = "manual_input",
    visibility: str = "standard",
    scoring_rule_type: str | None = None,
    scoring_weight: Decimal = Decimal("10.00"),
    name: str = "Custom Tracker",
) -> Tracker:
    tracker = Tracker(
        id=uuid.uuid4(),
        user_id=user_id,
        workspace_id=workspace_id,
        category_id=category_id,
        name=name,
        entry_mode=entry_mode,
        tracking_mode=tracking_mode,
        schedule_json={"type": "daily"},
        status_config_json={"complete": {"label": "Done", "status_kind": "complete"}},
        visibility=visibility,
        scoring_rule_type=scoring_rule_type,
        scoring_weight=scoring_weight,
    )
    session.add(tracker)
    session.flush()
    return tracker


def test_linear_alembic_revision_chain(tmp_path: Path) -> None:
    cfg = _make_alembic_config(f"sqlite:///{tmp_path / 'chain.db'}")
    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0004_gamification_events"]

    rev_4 = script.get_revision("0004_gamification_events")
    rev_3 = script.get_revision("0003_scoring_v2_and_reflections")
    rev_2b = script.get_revision("0002b_configurable_platform_core")
    rev_2a = script.get_revision("0002a_password_reset_tokens")
    rev_1 = script.get_revision("0001_initial_core_tables")
    assert rev_4 is not None and rev_4.down_revision == "0003_scoring_v2_and_reflections"
    assert rev_3 is not None and rev_3.down_revision == "0002b_configurable_platform_core"
    assert rev_2b is not None and rev_2b.down_revision == "0002a_password_reset_tokens"
    assert rev_2a is not None and rev_2a.down_revision == "0001_initial_core_tables"
    assert rev_1 is not None and rev_1.down_revision is None


def test_step_by_step_migration_round_trip_and_counts(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'roundtrip' / 'sankalpa.db'}"
    cfg = _make_alembic_config(db_url)

    def _app_tables() -> set[str]:
        eng = build_engine(db_url)
        try:
            with eng.connect() as conn:
                assert conn.execute(text("PRAGMA foreign_keys;")).scalar() == 1
            return set(inspect(eng).get_table_names()) - {"alembic_version"}
        finally:
            eng.dispose()

    # Step 1: 0001 (5 tables)
    command.upgrade(cfg, "0001_initial_core_tables")
    assert _app_tables() == M1_TABLES

    # Step 2: 0002a (6 tables)
    command.upgrade(cfg, "0002a_password_reset_tokens")
    assert _app_tables() == M1_TABLES | M2A_TABLES

    # Step 3: 0002b (16 tables: 5 M1 + 11 M2)
    command.upgrade(cfg, "0002b_configurable_platform_core")
    assert _app_tables() == ALL_STAGE1_TABLES
    assert len(ALL_STAGE1_TABLES) == 16
    assert len(M2A_TABLES | M2B_TABLES) == 11
    assert ALL_STAGE1_TABLES.issubset(set(Base.metadata.tables.keys()))

    # Step-by-step downgrade back to base
    command.downgrade(cfg, "0002a_password_reset_tokens")
    assert _app_tables() == M1_TABLES | M2A_TABLES

    command.downgrade(cfg, "0001_initial_core_tables")
    assert _app_tables() == M1_TABLES

    command.downgrade(cfg, "base")
    assert _app_tables() == set()

    # Re-upgrade cleanly to head and confirm v1.0.0 formula + 10 seeds survived
    command.upgrade(cfg, "head")
    assert ALL_STAGE1_TABLES.issubset(_app_tables())
    engine = build_engine(db_url)
    try:
        with Session(engine) as session:
            v1 = session.scalar(
                select(ScoringFormulaVersion).where(ScoringFormulaVersion.version == "v1.0.0")
            )
            assert v1 is not None
            templates = session.scalars(select(TrackerTemplate)).all()
            assert len(templates) == 10
    finally:
        engine.dispose()


def test_orm_metadata_matches_migrated_schema(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'parity' / 'sankalpa.db'}"
    cfg = _make_alembic_config(db_url)
    command.upgrade(cfg, "head")

    engine = build_engine(db_url)
    try:
        inspector = inspect(engine)
        db_tables = set(inspector.get_table_names()) - {"alembic_version"}
        assert db_tables == set(Base.metadata.tables.keys())

        for table_name, table in Base.metadata.tables.items():
            db_cols = {col["name"] for col in inspector.get_columns(table_name)}
            orm_cols = {col.name for col in table.columns}
            assert db_cols == orm_cols, f"Column mismatch on {table_name}"

            db_indexes = {idx["name"] for idx in inspector.get_indexes(table_name) if idx["name"]}
            orm_indexes = {idx.name for idx in table.indexes if idx.name}
            assert orm_indexes.issubset(db_indexes), (
                f"Missing indexes on {table_name}: {orm_indexes - db_indexes}"
            )

        # Verify refined chronological index order (ARD-15)
        entry_indexes = {
            idx["name"]: idx for idx in inspector.get_indexes("tracker_entries") if idx["name"]
        }
        assert entry_indexes["idx_tracker_entries_tracker_date"]["column_names"] == [
            "user_id",
            "tracker_id",
            "record_date",
            "occurred_at_utc",
        ]
    finally:
        engine.dispose()


def test_starter_template_seeds_and_invariants(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'seeds' / 'sankalpa.db'}"
    cfg = _make_alembic_config(db_url)
    command.upgrade(cfg, "head")

    engine = build_engine(db_url)
    try:
        with Session(engine) as session:
            rows = session.scalars(select(TrackerTemplate)).all()
            assert len(rows) == 10
            assert len(STARTER_TEMPLATE_SEEDS) == 10

            by_key = {row.template_key: row for row in rows}
            assert set(by_key.keys()) == EXPECTED_STARTER_KEYS

            expected_ids = {seed["template_key"]: seed["id"] for seed in STARTER_TEMPLATE_SEEDS}
            for key, tmpl in by_key.items():
                assert tmpl.id == expected_ids[key]
                assert tmpl.scope == "system_starter"
                assert tmpl.user_id is None
                assert tmpl.is_archived is False
                assert tmpl.version == 1

                defn = tmpl.definition_json
                assert defn["visibility"] == "standard"
                assert defn["tracking_mode"] == "manual_input"
                assert defn["rating_enabled"] is False
                assert defn["scoring_enabled"] is False
                assert defn["target_config_json"] is None
                assert defn["show_in_calendar"] is True
                assert "entries" not in defn

                fields = defn["fields"]
                assert len(fields) >= 1
                primary_count = sum(1 for f in fields if f["is_primary_metric"])
                assert primary_count <= 1

                seen_keys: set[str] = set()
                for f in fields:
                    fkey = f["field_key"]
                    assert FIELD_KEY_RE.match(fkey), f"Invalid field_key {fkey} in {key}"
                    assert fkey not in seen_keys
                    seen_keys.add(fkey)
                    ftype = f["field_type"]
                    assert ftype in ALLOWED_FIELD_TYPES
                    agg = f["aggregation_mode"]
                    if ftype not in NUMERIC_FIELD_TYPES:
                        assert agg not in NUMERIC_AGG_MODES, (
                            f"Incompatible agg {agg} for {ftype} in {key}.{fkey}"
                        )

            # ARD-15 enriched manual nutrition template
            nutrition_fields = {
                f["field_key"]: f for f in by_key["starter.nutrition"].definition_json["fields"]
            }
            assert {"meal_type", "calories", "protein_g", "carbs_g", "fat_g"} <= set(
                nutrition_fields.keys()
            )
            assert nutrition_fields["meal_type"]["field_type"] == "select"
            meal_keys = {
                opt["key"] for opt in nutrition_fields["meal_type"]["validation_json"]["options"]
            }
            assert meal_keys == {"breakfast", "lunch", "snacks", "dinner"}
            assert nutrition_fields["calories"]["unit"] == "kcal"
            assert nutrition_fields["calories"]["aggregation_mode"] == "sum"

            # Financial discipline template uses currency INR sum
            fin_fields = {
                f["field_key"]: f
                for f in by_key["starter.financial_discipline"].definition_json["fields"]
            }
            assert fin_fields["amount"]["field_type"] == "currency"
            assert fin_fields["amount"]["unit"] == "INR"
            assert fin_fields["amount"]["aggregation_mode"] == "sum"

            # Digital discipline reserves android_app_usage connector
            assert (
                by_key["starter.digital_discipline"].definition_json["connector_key"]
                == "android_app_usage"
            )
    finally:
        engine.dispose()


def test_constraints_partial_indexes_and_fk_semantics(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'constraints' / 'sankalpa.db'}"
    cfg = _make_alembic_config(db_url)
    command.upgrade(cfg, "head")

    engine = build_engine(db_url)
    now = datetime(2026, 12, 21, 12, 0, 0, tzinfo=UTC)
    today = date(2026, 12, 21)
    try:
        # 1. PasswordResetToken check constraint & uniqueness
        with Session(engine) as session:
            user = _make_user(session)
            session.add(
                PasswordResetToken(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    token_hash="a" * 64,
                    expires_at_utc=now,
                    revoked_reason="invalid_reason",
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

        # 2. Standalone tracker (nullable workspace_id) & workspace/category FK semantics
        with Session(engine) as session:
            user = _make_user(session, "fk@example.com")
            ws = _make_workspace(session, user.id, "health")
            cat = TrackerCategory(
                id=uuid.uuid4(),
                user_id=user.id,
                workspace_id=ws.id,
                name="Strength",
            )
            session.add(cat)
            session.flush()

            standalone = _make_tracker(session, user.id, workspace_id=None, name="Standalone")
            linked = _make_tracker(
                session,
                user.id,
                workspace_id=ws.id,
                category_id=cat.id,
                name="Gym",
            )
            preset = CalendarStatusPreset(
                id=uuid.uuid4(),
                user_id=user.id,
                status_key="green",
                label="On Track",
                status_kind="complete",
                color_token="#10b981",
            )
            session.add(preset)
            session.flush()

            mark = CalendarDayMark(
                id=uuid.uuid4(),
                user_id=user.id,
                record_date=today,
                scope_type="tracker",
                tracker_id=linked.id,
                preset_id=preset.id,
                status_key="green",
                status_kind="complete",
                status_label_snapshot="On Track",
                color_token_snapshot="#10b981",
            )
            session.add(mark)
            session.commit()

            # Deleting preset -> SET NULL on mark.preset_id
            ws_id = ws.id
            cat_id = cat.id
            linked_id = linked.id
            standalone_id = standalone.id
            mark_id = mark.id

            session.delete(preset)
            session.commit()
            session.expunge_all()
            reloaded_mark = session.get(CalendarDayMark, mark_id)
            assert reloaded_mark is not None and reloaded_mark.preset_id is None

            # Deleting workspace -> CASCADE deletes category, SET NULL on tracker.workspace_id
            ws_to_delete = session.get(Workspace, ws_id)
            assert ws_to_delete is not None
            session.delete(ws_to_delete)
            session.commit()
            session.expunge_all()
            assert session.get(TrackerCategory, cat_id) is None
            reloaded_linked = session.get(Tracker, linked_id)
            assert reloaded_linked is not None
            assert reloaded_linked.workspace_id is None
            assert reloaded_linked.category_id is None
            assert session.get(Tracker, standalone_id) is not None

            # Deleting tracker -> CASCADE deletes tracker mark
            session.delete(reloaded_linked)
            session.commit()
            session.expunge_all()
            assert session.get(CalendarDayMark, mark_id) is None

        # 3. Tracker CHECK constraints (including ARD-09 range_tiers & ARD-15 tracking_mode)
        with Session(engine) as session:
            user = _make_user(session, "checks@example.com")
            valid_rt = _make_tracker(
                session,
                user.id,
                tracking_mode="yes_no",
                scoring_rule_type="range_tiers",
            )
            assert valid_rt.id is not None
            session.commit()

            with pytest.raises(IntegrityError):
                _make_tracker(session, user.id, tracking_mode="invalid_mode")
            session.rollback()

            with pytest.raises(IntegrityError):
                _make_tracker(session, user.id, scoring_rule_type="eval_script")
            session.rollback()

            with pytest.raises(IntegrityError):
                _make_tracker(session, user.id, visibility="secret")
            session.rollback()

            with pytest.raises(IntegrityError):
                _make_tracker(session, user.id, scoring_weight=Decimal("-1.00"))
            session.rollback()

        # 4. Partial unique index: uq_tracker_fields_primary_metric
        with Session(engine) as session:
            user = _make_user(session, "fields@example.com")
            tracker = _make_tracker(session, user.id)
            session.add(
                TrackerField(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    field_key="old_primary",
                    label="Old Primary",
                    field_type="number",
                    is_primary_metric=True,
                    is_archived=True,
                    validation_json={},
                )
            )
            session.add(
                TrackerField(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    field_key="active_primary_1",
                    label="Active 1",
                    field_type="number",
                    is_primary_metric=True,
                    is_archived=False,
                    validation_json={},
                )
            )
            session.commit()

            # Second ACTIVE primary metric must fail
            session.add(
                TrackerField(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    field_key="active_primary_2",
                    label="Active 2",
                    field_type="number",
                    is_primary_metric=True,
                    is_archived=False,
                    validation_json={},
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

        # 5. Partial unique index: uq_tracker_entries_user_client_id + naive datetime guard
        with Session(engine) as session:
            user = _make_user(session, "entries@example.com")
            tracker = _make_tracker(session, user.id)
            # Multiple NULL client_entry_id rows allowed
            session.add(
                TrackerEntry(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    record_date=today,
                    occurred_at_utc=now,
                    values_json={"x": "1"},
                    client_entry_id=None,
                )
            )
            session.add(
                TrackerEntry(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    record_date=today,
                    occurred_at_utc=now,
                    values_json={"x": "2"},
                    client_entry_id=None,
                )
            )
            session.add(
                TrackerEntry(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    record_date=today,
                    occurred_at_utc=now,
                    values_json={"x": "3"},
                    client_entry_id="client-abc",
                )
            )
            session.commit()

            session.add(
                TrackerEntry(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    record_date=today,
                    occurred_at_utc=now,
                    values_json={"x": "4"},
                    client_entry_id="client-abc",
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Naive datetime rejected by UTCDateTime
            session.add(
                TrackerEntry(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    record_date=today,
                    occurred_at_utc=datetime(2026, 12, 21, 12, 0, 0),
                    values_json={"x": "5"},
                )
            )
            with pytest.raises(StatementError, match="timezone-aware"):
                session.flush()
            session.rollback()

        # 6. Partial unique indexes on tracker_templates + scope/user_id CHECK
        with Session(engine) as session:
            user = _make_user(session, "tmpl@example.com")
            session.commit()
            session.add(
                TrackerTemplate(
                    id=uuid.uuid4(),
                    user_id=None,
                    template_key="starter.nutrition",
                    scope="system_starter",
                    name="Duplicate Starter",
                    icon="utensils",
                    definition_json={},
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            session.add(
                TrackerTemplate(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    template_key="user.guitar",
                    scope="user_custom",
                    name="Guitar",
                    icon="music",
                    definition_json={},
                )
            )
            session.commit()

            session.add(
                TrackerTemplate(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    template_key="user.guitar",
                    scope="user_custom",
                    name="Guitar Dup",
                    icon="music",
                    definition_json={},
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            session.add(
                TrackerTemplate(
                    id=uuid.uuid4(),
                    user_id=None,
                    template_key="user.orphan",
                    scope="user_custom",
                    name="Orphan",
                    icon="music",
                    definition_json={},
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

        # 7. Partial unique indexes on calendar_day_marks + scope/tracker CHECK
        with Session(engine) as session:
            user = _make_user(session, "marks@example.com")
            tracker = _make_tracker(session, user.id)
            session.add(
                CalendarDayMark(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    record_date=today,
                    scope_type="overall",
                    tracker_id=None,
                    status_key="green",
                    status_kind="complete",
                    status_label_snapshot="On Track",
                    color_token_snapshot="#10b981",
                )
            )
            session.add(
                CalendarDayMark(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    record_date=today,
                    scope_type="tracker",
                    tracker_id=tracker.id,
                    status_key="yellow",
                    status_kind="partial",
                    status_label_snapshot="Partial",
                    color_token_snapshot="#f59e0b",
                )
            )
            session.commit()

            # Duplicate overall mark for same date
            session.add(
                CalendarDayMark(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    record_date=today,
                    scope_type="overall",
                    tracker_id=None,
                    status_key="red",
                    status_kind="missed",
                    status_label_snapshot="Missed",
                    color_token_snapshot="#f43f5e",
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Duplicate tracker mark for same tracker+date
            session.add(
                CalendarDayMark(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    record_date=today,
                    scope_type="tracker",
                    tracker_id=tracker.id,
                    status_key="red",
                    status_kind="missed",
                    status_label_snapshot="Missed",
                    color_token_snapshot="#f43f5e",
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            # Invalid scope/tracker combination
            session.add(
                CalendarDayMark(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    record_date=date(2026, 12, 22),
                    scope_type="overall",
                    tracker_id=tracker.id,
                    status_key="green",
                    status_kind="complete",
                    status_label_snapshot="On Track",
                    color_token_snapshot="#10b981",
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

        # 8. TrackerDailySummary status_source check + DashboardWidget checks
        with Session(engine) as session:
            user = _make_user(session, "summary@example.com")
            tracker = _make_tracker(session, user.id)
            session.add(
                TrackerDailySummary(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    record_date=today,
                    is_scheduled=True,
                    status_key="achieved",
                    status_label_snapshot="Achieved",
                    status_kind="complete",
                    status_source="entry",
                    status_color_token="#10b981",
                )
            )
            session.commit()

            session.add(
                TrackerDailySummary(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    tracker_id=tracker.id,
                    record_date=date(2026, 12, 22),
                    is_scheduled=True,
                    status_key="bad",
                    status_label_snapshot="Bad",
                    status_kind="complete",
                    status_source="invalid_source",
                    status_color_token="#10b981",
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

            session.add(
                DashboardWidget(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    widget_type="score_ring",
                    config_json={},
                    size="xl",
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()
    finally:
        engine.dispose()
