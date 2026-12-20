import stat
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def test_health_endpoint_reports_wal_and_fk(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers.get("X-Request-ID", "").startswith("req_")

    body = response.json()
    assert body["status"] == "ok"
    assert body["db"] == "ok"
    assert body["sqlite_journal_mode"] == "wal"
    assert body["sqlite_foreign_keys"] is True
    assert body["app_version"] == "0.1.0-m1"


def test_sqlite_pragmas_enforced_on_every_connection(client: TestClient) -> None:
    # Trigger at least one DB connection via health
    client.get("/api/v1/health")
    engine: Engine = client.app.state.engine  # type: ignore[attr-defined]

    with Session(engine) as session:
        fk = session.execute(text("PRAGMA foreign_keys;")).scalar()
        jm = session.execute(text("PRAGMA journal_mode;")).scalar()
        bt = session.execute(text("PRAGMA busy_timeout;")).scalar()
        sync = session.execute(text("PRAGMA synchronous;")).scalar()

        assert fk == 1
        assert str(jm).lower() == "wal"
        assert bt == 5000
        # NORMAL == 1 in SQLite
        assert sync == 1


def test_sqlite_foreign_key_violation_raises(client: TestClient) -> None:
    engine: Engine = client.app.state.engine  # type: ignore[attr-defined]
    with Session(engine) as session:
        session.execute(text("CREATE TABLE parent_fk (id INTEGER PRIMARY KEY)"))
        session.execute(
            text(
                "CREATE TABLE child_fk ("
                "id INTEGER PRIMARY KEY, "
                "parent_id INTEGER NOT NULL REFERENCES parent_fk(id))"
            )
        )
        session.commit()

        with pytest.raises(IntegrityError):
            session.execute(text("INSERT INTO child_fk (id, parent_id) VALUES (1, 999)"))
            session.commit()
        session.rollback()


def test_file_backed_sqlite_owner_only_permissions(
    client: TestClient, sqlite_db_path: Path
) -> None:
    # Ensure DB file is created and WAL is initialized
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert sqlite_db_path.exists()

    # Check dir 0o700 and DB file 0o600 (OS access control — R-06 Amendment A)
    dir_mode = stat.S_IMODE(sqlite_db_path.parent.stat().st_mode)
    db_mode = stat.S_IMODE(sqlite_db_path.stat().st_mode)
    assert dir_mode == 0o700
    assert db_mode == 0o600
