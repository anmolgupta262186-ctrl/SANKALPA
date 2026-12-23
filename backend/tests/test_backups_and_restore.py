"""Tests for online SQLite backups, verification, retention, locking, and CLI restore (M6)."""

from __future__ import annotations

import json
import sqlite3
import stat
from pathlib import Path

from fastapi.testclient import TestClient

from app.cli import backup as backup_cli
from app.cli import restore as restore_cli
from app.core.config import Settings
from app.main import create_app
from app.modules.backups import service as backup_service
from app.modules.backups.schemas import BackupRecord
from tests.conftest import TEST_JWT_SECRET, run_migrations_head

CSRF_HEADERS = {"X-Requested-With": "sankalpa-web"}


def _setup_owner(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/setup",
        json={
            "email": "owner@example.com",
            "display_name": "Owner",
            "password": "StrongPassword123!",
            "timezone": "Asia/Kolkata",
            "currency": "INR",
            "week_start_day": 1,
        },
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {
        "Authorization": f"Bearer {token}",
        **CSRF_HEADERS,
    }


def _make_backup_settings(tmp_path: Path) -> Settings:
    db_path = tmp_path / "data" / "test.db"
    backup_dir = tmp_path / "backups"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path}",
        backup_dir=str(backup_dir),
        backup_retention_daily=2,
        backup_retention_monthly=2,
        jwt_secret_key=TEST_JWT_SECRET,
        log_level="WARNING",
    )


def test_online_backup_verify_delete_and_wal_consistency(tmp_path: Path) -> None:
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            headers = _setup_owner(client)

            # Create a workspace under active WAL mode before taking backup
            ws = client.post(
                "/api/v1/workspaces",
                json={"name": "Study Core", "slug": "study-core"},
                headers=headers,
            )
            assert ws.status_code == 201

            # Create backup via API
            create_resp = client.post("/api/v1/backups", json={"prune": True}, headers=headers)
            assert create_resp.status_code == 201
            created = create_resp.json()["backup"]
            filename = created["filename"]
            assert filename.startswith("sankalpa_backup_")
            assert created["quick_check_ok"] is True
            assert created["foreign_key_check_ok"] is True
            assert created["schema_revision"] == "0004_gamification_events"
            assert created["trigger"] == "manual"
            assert len(created["sha256"]) == 64

            # Verify owner-only POSIX permissions (0o700 dir, 0o600 files)
            backup_dir = Path(cfg.backup_dir)
            assert stat.S_IMODE(backup_dir.stat().st_mode) == 0o700
            backup_file = backup_dir / filename
            assert stat.S_IMODE(backup_file.stat().st_mode) == 0o600
            manifest_file = backup_dir / "manifest.json"
            assert stat.S_IMODE(manifest_file.stat().st_mode) == 0o600

            # Confirm the workspace committed in WAL is present in the snapshot
            with sqlite3.connect(str(backup_file)) as conn:
                ws_count = conn.execute("SELECT COUNT(*) FROM workspaces").fetchone()[0]
                assert ws_count == 1

            # List returns the backup
            listing = client.get("/api/v1/backups", headers=headers)
            assert listing.status_code == 200
            body = listing.json()
            assert len(body["backups"]) == 1
            assert body["latest_healthy_at_utc"] is not None
            assert body["retention"] == {"daily": 2, "monthly": 2}

            # Verify passes on untouched backup
            verify_ok = client.post(f"/api/v1/backups/{filename}/verify", headers=headers)
            assert verify_ok.status_code == 200
            assert verify_ok.json()["sha256_match"] is True
            assert verify_ok.json()["quick_check_ok"] is True
            assert verify_ok.json()["foreign_key_check_ok"] is True

            # Tamper 1 byte -> verify catches SHA-256 mismatch
            raw = bytearray(backup_file.read_bytes())
            raw[-1] ^= 0xFF
            backup_file.write_bytes(bytes(raw))
            verify_tampered = client.post(f"/api/v1/backups/{filename}/verify", headers=headers)
            assert verify_tampered.status_code == 200
            assert verify_tampered.json()["sha256_match"] is False

            # Corrupt SQLite header -> verify reports quick_check_ok=False
            backup_file.write_bytes(b"NOT_A_VALID_SQLITE_FILE")
            verify_corrupt = client.post(f"/api/v1/backups/{filename}/verify", headers=headers)
            assert verify_corrupt.status_code == 200
            assert verify_corrupt.json()["quick_check_ok"] is False

            # Confirm NO HTTP restore endpoint exists
            assert client.post(
                f"/api/v1/backups/{filename}/restore", headers=headers
            ).status_code in (404, 405)

            # Invalid / traversal filenames rejected with 400
            for bad in ("..%2Ftest.db", "evil.db", "sankalpa_backup_bad.db"):
                bad_v = client.post(f"/api/v1/backups/{bad}/verify", headers=headers)
                assert bad_v.status_code in (400, 404)
                if bad != "..%2Ftest.db":
                    assert bad_v.status_code == 400
                    assert bad_v.json()["error"]["code"] == "INVALID_BACKUP_FILENAME"

            # Missing valid filename returns 404
            missing = client.post(
                "/api/v1/backups/sankalpa_backup_20250101T000000Z.db/verify",
                headers=headers,
            )
            assert missing.status_code == 404
            assert missing.json()["error"]["code"] == "BACKUP_NOT_FOUND"

            # Delete succeeds and removes manifest entry
            deleted = client.delete(f"/api/v1/backups/{filename}", headers=headers)
            assert deleted.status_code == 204
            assert not backup_file.exists()
            assert client.get("/api/v1/backups", headers=headers).json()["backups"] == []
    finally:
        app.state.engine.dispose()


def test_backup_lock_contention_returns_409(tmp_path: Path) -> None:
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            headers = _setup_owner(client)
            backup_dir = Path(cfg.backup_dir)
            with backup_service.acquire_backup_lock(backup_dir):
                resp = client.post("/api/v1/backups", json={"prune": False}, headers=headers)
                assert resp.status_code == 409
                assert resp.json()["error"]["code"] == "BACKUP_IN_PROGRESS"
    finally:
        app.state.engine.dispose()


def test_backup_unsupported_dialect_returns_501(tmp_path: Path) -> None:
    cfg = Settings(
        app_env="test",
        database_url="sqlite:///:memory:",
        backup_dir=str(tmp_path / "backups"),
        jwt_secret_key=TEST_JWT_SECRET,
        log_level="WARNING",
    )
    app = create_app(cfg)
    try:
        with TestClient(app, raise_server_exceptions=False):
            # Test service guard directly (in-memory DB has no migrated user table)
            try:
                backup_service.create_backup(cfg)
                raise AssertionError("Expected 501 BACKUP_UNSUPPORTED_DIALECT")
            except Exception as exc:
                assert getattr(exc, "status_code", None) == 501
                assert getattr(exc, "code", None) == "BACKUP_UNSUPPORTED_DIALECT"
    finally:
        app.state.engine.dispose()


def test_retention_policy_keeps_daily_monthly_and_pre_restore() -> None:
    def _rec(name: str, created: str, trigger: str = "scheduled", ok: bool = True) -> BackupRecord:
        return BackupRecord(
            filename=name,
            created_at_utc=created,
            size_bytes=100,
            sha256="a" * 64,
            schema_revision="0004_gamification_events",
            quick_check_ok=ok,
            foreign_key_check_ok=ok,
            trigger=trigger,  # type: ignore[arg-type]
        )

    records = [
        _rec("sankalpa_backup_20261223T010000Z.db", "2026-12-23T01:00:00Z"),
        _rec("sankalpa_backup_20261222T010000Z.db", "2026-12-22T01:00:00Z"),
        _rec("sankalpa_backup_20261201T010000Z.db", "2026-12-01T01:00:00Z"),  # oldest Dec
        _rec("sankalpa_backup_20261115T010000Z.db", "2026-11-15T01:00:00Z"),
        _rec("sankalpa_backup_20261101T010000Z.db", "2026-11-01T01:00:00Z"),  # oldest Nov
        _rec("sankalpa_backup_20261001T010000Z.db", "2026-10-01T01:00:00Z"),  # outside 2-mo
        _rec("pre_restore_20260901T010000Z.db", "2026-09-01T01:00:00Z", trigger="pre_restore"),
    ]
    keep = backup_service.compute_retention_keep_set(records, daily_limit=2, monthly_limit=2)
    assert "sankalpa_backup_20261223T010000Z.db" in keep
    assert "sankalpa_backup_20261222T010000Z.db" in keep
    assert "sankalpa_backup_20261201T010000Z.db" in keep
    assert "sankalpa_backup_20261101T010000Z.db" in keep
    assert "pre_restore_20260901T010000Z.db" in keep
    assert "sankalpa_backup_20261115T010000Z.db" not in keep
    assert "sankalpa_backup_20261001T010000Z.db" not in keep


def test_corrupt_manifest_does_not_crash_list(tmp_path: Path) -> None:
    cfg = _make_backup_settings(tmp_path)
    backup_dir = Path(cfg.backup_dir)
    backup_dir.mkdir(parents=True)
    (backup_dir / "manifest.json").write_text("{invalid json", encoding="utf-8")
    resp = backup_service.list_backups(cfg)
    assert resp.backups == []
    assert resp.warning is not None


def test_cli_backup_and_safe_restore_workflow(tmp_path: Path) -> None:
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    db_path = tmp_path / "data" / "test.db"

    # Populate initial state
    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            headers = _setup_owner(client)
            assert (
                client.post(
                    "/api/v1/workspaces",
                    json={"name": "Original WS", "slug": "orig-ws"},
                    headers=headers,
                ).status_code
                == 201
            )
    finally:
        app.state.engine.dispose()

    # Take CLI backup
    rc = backup_cli.main(["--prune", "--trigger", "scheduled"], settings=cfg)
    assert rc == 0
    manifest = json.loads((Path(cfg.backup_dir) / "manifest.json").read_text(encoding="utf-8"))
    backup_name = manifest["backups"][0]["filename"]

    # Mutate live DB to a later state
    app2 = create_app(cfg)
    try:
        with TestClient(app2) as client:
            login = client.post(
                "/api/v1/auth/login",
                json={"email": "owner@example.com", "password": "StrongPassword123!"},
                headers=CSRF_HEADERS,
            )
            headers = {"Authorization": f"Bearer {login.json()['access_token']}", **CSRF_HEADERS}
            assert (
                client.post(
                    "/api/v1/workspaces",
                    json={"name": "Later WS", "slug": "later-ws"},
                    headers=headers,
                ).status_code
                == 201
            )
    finally:
        app2.state.engine.dispose()

    # Missing --confirm must abort
    assert (
        restore_cli.main(
            ["--backup", backup_name],
            settings=cfg,
            check_server_running=False,
        )
        == 1
    )

    # Restore against live accepting port must abort
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        busy_port = srv.getsockname()[1]
        busy_cfg = cfg.model_copy(update={"app_port": busy_port})
        assert (
            restore_cli.main(
                ["--backup", backup_name, "--confirm"],
                settings=busy_cfg,
                check_server_running=True,
            )
            == 1
        )

    # Tampered backup must abort BEFORE modifying live DB
    tampered_copy = tmp_path / "tampered.db"
    tampered_copy.write_bytes((Path(cfg.backup_dir) / backup_name).read_bytes())
    raw = bytearray(tampered_copy.read_bytes())
    raw[0] ^= 0xFF
    tampered_copy.write_bytes(bytes(raw))
    assert (
        restore_cli.main(
            ["--backup", str(tampered_copy), "--confirm", "--allow-unlisted"],
            settings=cfg,
            check_server_running=False,
        )
        == 1
    )

    # Valid restore creates pre_restore_*.db and reverts live DB to original state
    assert (
        restore_cli.main(
            ["--backup", backup_name, "--confirm"],
            settings=cfg,
            check_server_running=False,
        )
        == 0
    )
    assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
    with sqlite3.connect(str(db_path)) as conn:
        assert conn.execute("PRAGMA quick_check;").fetchall() == [("ok",)]
        names = [r[0] for r in conn.execute("SELECT name FROM workspaces ORDER BY name").fetchall()]
        assert names == ["Original WS"]

    # Safety pre_restore backup exists and contains Later WS
    pre_files = list(Path(cfg.backup_dir).glob("pre_restore_*.db"))
    assert len(pre_files) == 1
    with sqlite3.connect(str(pre_files[0])) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM workspaces ORDER BY name").fetchall()]
        assert names == ["Later WS", "Original WS"]
