from pathlib import Path

from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from alembic import command
from app.core.database import build_engine
from app.modules.scoring.models import CANONICAL_CATEGORY_KEYS, ScoringFormulaVersion

EXPECTED_TABLES = {
    "users",
    "auth_sessions",
    "user_settings",
    "daily_records",
    "scoring_formula_versions",
}


def make_alembic_config(database_url: str) -> Config:
    backend_dir = Path(__file__).resolve().parent.parent
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.attributes["database_url"] = database_url
    cfg.attributes["skip_logging_config"] = True
    return cfg


def test_alembic_upgrade_downgrade_round_trip(tmp_path: Path) -> None:
    db_path = tmp_path / "mig_test" / "sankalpa.db"
    db_url = f"sqlite:///{db_path}"
    cfg = make_alembic_config(db_url)

    command.upgrade(cfg, "head")
    engine = build_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert EXPECTED_TABLES.issubset(tables)

        with Session(engine) as session:
            formula = session.scalar(
                select(ScoringFormulaVersion).where(ScoringFormulaVersion.version == "v1.0.0")
            )
            assert formula is not None
            assert formula.is_deprecated is False
            cats = set(formula.rubric_definition_json["categories"].keys())
            assert cats == set(CANONICAL_CATEGORY_KEYS)
    finally:
        engine.dispose()

    command.downgrade(cfg, "base")
    engine = build_engine(db_url)
    try:
        remaining = set(inspect(engine).get_table_names())
        assert EXPECTED_TABLES.isdisjoint(remaining)
    finally:
        engine.dispose()

    # Re-upgrade cleanly to verify idempotent round-trip
    command.upgrade(cfg, "head")
    engine = build_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert EXPECTED_TABLES.issubset(tables)
    finally:
        engine.dispose()


def test_health_reports_applied_schema_revision(client: TestClient, sqlite_db_path: Path) -> None:
    cfg = make_alembic_config(f"sqlite:///{sqlite_db_path}")
    command.upgrade(cfg, "0001_initial_core_tables")

    response_m1 = client.get("/api/v1/health")
    assert response_m1.status_code == 200
    assert response_m1.json()["schema_revision"] == "0001_initial_core_tables"

    command.upgrade(cfg, "head")
    response_head = client.get("/api/v1/health")
    assert response_head.status_code == 200
    assert response_head.json()["schema_revision"] == "0002b_configurable_platform_core"
