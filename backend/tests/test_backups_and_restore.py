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


def _add_user(session_factory, email: str, password: str, *, role: str = "user") -> None:  # type: ignore[no-untyped-def]
    import uuid
    from datetime import UTC, datetime

    from app.core.security import hash_password
    from app.modules.auth.models import User

    now = datetime.now(UTC)
    with session_factory() as db:
        db.add(
            User(
                id=uuid.uuid4(),
                email=email,
                display_name=email.split("@")[0],
                password_hash=hash_password(password),
                is_active=True,
                role=role,
                created_at_utc=now,
                updated_at_utc=now,
            )
        )
        db.commit()


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}", **CSRF_HEADERS}


def test_backup_authorization_single_user_and_multi_user(tmp_path: Path) -> None:
    """H-3: Single-user owner allowed; multi-user requires role='admin' for all 4 routes."""
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            owner_headers = _setup_owner(client)

            # Single-user installation: role='user' is permitted on all 4 endpoints
            assert client.get("/api/v1/backups", headers=owner_headers).status_code == 200
            created = client.post("/api/v1/backups", json={"prune": False}, headers=owner_headers)
            assert created.status_code == 201
            filename = created.json()["backup"]["filename"]
            assert (
                client.post(f"/api/v1/backups/{filename}/verify", headers=owner_headers).status_code
                == 200
            )

            # Add second non-admin user and an admin user
            _add_user(
                app.state.session_factory, "second@example.com", "SecondPass123!", role="user"
            )
            _add_user(app.state.session_factory, "admin@example.com", "AdminPass123!", role="admin")

            second_headers = _login_headers(client, "second@example.com", "SecondPass123!")
            admin_headers = _login_headers(client, "admin@example.com", "AdminPass123!")

            # Multi-user non-admin users (both original owner & second user) get 403
            for h in (owner_headers, second_headers):
                r_list = client.get("/api/v1/backups", headers=h)
                assert r_list.status_code == 403
                assert r_list.json()["error"]["code"] == "BACKUP_ADMIN_REQUIRED"

                r_create = client.post("/api/v1/backups", json={"prune": False}, headers=h)
                assert r_create.status_code == 403
                assert r_create.json()["error"]["code"] == "BACKUP_ADMIN_REQUIRED"

                r_verify = client.post(f"/api/v1/backups/{filename}/verify", headers=h)
                assert r_verify.status_code == 403
                assert r_verify.json()["error"]["code"] == "BACKUP_ADMIN_REQUIRED"

                r_delete = client.delete(f"/api/v1/backups/{filename}", headers=h)
                assert r_delete.status_code == 403
                assert r_delete.json()["error"]["code"] == "BACKUP_ADMIN_REQUIRED"

            # Admin user is allowed on all 4 endpoints
            assert client.get("/api/v1/backups", headers=admin_headers).status_code == 200
            created_admin = client.post(
                "/api/v1/backups", json={"prune": False}, headers=admin_headers
            )
            assert created_admin.status_code == 201
            admin_file = created_admin.json()["backup"]["filename"]
            assert (
                client.post(
                    f"/api/v1/backups/{admin_file}/verify", headers=admin_headers
                ).status_code
                == 200
            )
            assert (
                client.delete(f"/api/v1/backups/{admin_file}", headers=admin_headers).status_code
                == 204
            )
    finally:
        app.state.engine.dispose()


def test_backup_sha256_mismatch_persists_in_manifest_and_missing_file_flagged(
    tmp_path: Path,
) -> None:
    """M-1 & L-4: Data tamper persists sha256_ok=False; missing file reports accurately."""
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            headers = _setup_owner(client)
            assert (
                client.post(
                    "/api/v1/workspaces",
                    json={"name": "Clean WS", "slug": "clean-ws"},
                    headers=headers,
                ).status_code
                == 201
            )
            created = client.post("/api/v1/backups", json={"prune": False}, headers=headers)
            assert created.status_code == 201
            filename = created.json()["backup"]["filename"]
            assert created.json()["backup"]["sha256_ok"] is True
            assert created.json()["backup"]["file_exists"] is True

            # Modify valid SQLite row data without corrupting DB structure (flush into main .db)
            backup_file = Path(cfg.backup_dir) / filename
            conn = sqlite3.connect(str(backup_file))
            try:
                conn.execute("UPDATE workspaces SET name = 'Tampered WS'")
                conn.commit()
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                assert conn.execute("PRAGMA quick_check;").fetchall() == [("ok",)]
            finally:
                conn.close()

            # Verify detects SHA-256 mismatch while structural checks stay True
            ver = client.post(f"/api/v1/backups/{filename}/verify", headers=headers)
            assert ver.status_code == 200
            assert ver.json()["sha256_match"] is False
            assert ver.json()["quick_check_ok"] is True
            assert ver.json()["foreign_key_check_ok"] is True

            # Manifest persists sha256_ok=False (and excludes ephemeral file_exists)
            manifest = json.loads(
                (Path(cfg.backup_dir) / "manifest.json").read_text(encoding="utf-8")
            )
            assert manifest["backups"][0]["sha256_ok"] is False
            assert "file_exists" not in manifest["backups"][0]

            # List surfaces unhealthy status and clears latest_healthy_at_utc
            listing = client.get("/api/v1/backups", headers=headers).json()
            assert listing["backups"][0]["sha256_ok"] is False
            assert listing["backups"][0]["file_exists"] is True
            assert listing["latest_healthy_at_utc"] is None

            # Delete file directly from disk without updating manifest -> L-4 validation
            backup_file.unlink()
            listing_missing = client.get("/api/v1/backups", headers=headers).json()
            rec = listing_missing["backups"][0]
            assert rec["file_exists"] is False
            assert rec["size_bytes"] == 0
            assert listing_missing["total_size_bytes"] == 0
            assert listing_missing["latest_healthy_at_utc"] is None
    finally:
        app.state.engine.dispose()


def _craft_wal_sidecar_pair(backup_file: Path, scratch_dir: Path, sql: str) -> tuple[bytes, bytes]:
    """Craft a valid matching (-wal, -shm) pair against a copy without touching backup_file."""
    scratch_dir.mkdir(parents=True, exist_ok=True)
    scratch_db = scratch_dir / "copy.db"
    scratch_db.write_bytes(backup_file.read_bytes())
    conn = sqlite3.connect(str(scratch_db))
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA wal_autocheckpoint = 0;")
        conn.execute(sql)
        conn.commit()
        wal_bytes = Path(f"{scratch_db}-wal").read_bytes()
        shm_bytes = Path(f"{scratch_db}-shm").read_bytes()
    finally:
        conn.close()
    return wal_bytes, shm_bytes


def test_wal_mode_backup_is_self_contained_and_restores_cleanly(tmp_path: Path) -> None:
    """Normal WAL-mode backup produces DELETE-mode file with zero sidecars and restores."""
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    db_path = tmp_path / "data" / "test.db"
    backup_dir = Path(cfg.backup_dir)

    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            headers = _setup_owner(client)
            assert (
                client.post(
                    "/api/v1/workspaces",
                    json={"name": "Live WAL WS", "slug": "live-wal-ws"},
                    headers=headers,
                ).status_code
                == 201
            )
            # Force an extra uncheckpointed write in WAL mode via raw connection
            raw_conn = sqlite3.connect(str(db_path))
            try:
                raw_conn.execute("PRAGMA wal_autocheckpoint = 0;")
                raw_conn.execute(
                    "UPDATE workspaces SET name = 'WAL Uncheckpointed WS' "
                    "WHERE slug = 'live-wal-ws'"
                )
                raw_conn.commit()
                assert Path(f"{db_path}-wal").stat().st_size > 0
            finally:
                raw_conn.close()

            created = client.post("/api/v1/backups", json={"prune": False}, headers=headers)
            assert created.status_code == 201
            filename = created.json()["backup"]["filename"]
            backup_file = backup_dir / filename

            # Self-contained DELETE-mode header (bytes 18-19 == 1, 1) and zero sidecars
            hdr = backup_file.read_bytes()[:24]
            assert (hdr[18], hdr[19]) == (1, 1)
            assert backup_service.find_backup_sidecars(backup_file) == []
            assert not any(p.name.startswith(".sankalpa_backup_") for p in backup_dir.iterdir())
    finally:
        app.state.engine.dispose()

    # Mutate live DB, restore, and confirm restored DB reopens in WAL mode with exact data
    live_conn = sqlite3.connect(str(db_path))
    try:
        live_conn.execute("UPDATE workspaces SET name = 'Mutated Live WS'")
        live_conn.commit()
    finally:
        live_conn.close()

    res = restore_cli.restore_database(
        cfg, backup_arg=filename, confirm=True, check_server_running=False
    )
    assert res.restored_from == filename
    assert backup_service.find_backup_sidecars(backup_dir / filename) == []

    app2 = create_app(cfg)
    try:
        with TestClient(app2) as client:
            health = client.get("/api/v1/health").json()
            assert health["sqlite_journal_mode"] == "wal"
            assert health["sqlite_foreign_keys"] is True
            with sqlite3.connect(str(db_path)) as conn:
                name = conn.execute(
                    "SELECT name FROM workspaces WHERE slug = 'live-wal-ws'"
                ).fetchone()[0]
                assert name == "WAL Uncheckpointed WS"
    finally:
        app2.state.engine.dispose()


def test_unexpected_and_malicious_wal_sidecars_rejected(tmp_path: Path) -> None:
    """Unexpected or crafted malicious -wal/-shm sidecars cannot bypass SHA-256 on restore."""
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    db_path = tmp_path / "data" / "test.db"
    backup_dir = Path(cfg.backup_dir)

    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            headers = _setup_owner(client)
            assert (
                client.post(
                    "/api/v1/workspaces",
                    json={"name": "Legit WS", "slug": "legit-ws"},
                    headers=headers,
                ).status_code
                == 201
            )
            created = client.post("/api/v1/backups", json={"prune": False}, headers=headers)
            assert created.status_code == 201
            filename = created.json()["backup"]["filename"]
            backup_file = backup_dir / filename
            orig_sha = created.json()["backup"]["sha256"]

            wal_bytes, shm_bytes = _craft_wal_sidecar_pair(
                backup_file,
                tmp_path / "scratch_attack",
                "UPDATE workspaces SET name = 'PWNED_FROM_WAL' WHERE slug = 'legit-ws'",
            )

            # 1. Unexpected -wal sidecar only (backup bytes untouched, SHA still matches)
            wal_path = Path(f"{backup_file}-wal")
            shm_path = Path(f"{backup_file}-shm")
            wal_path.write_bytes(wal_bytes)
            assert backup_service.compute_sha256(backup_file) == orig_sha

            ver_wal = client.post(f"/api/v1/backups/{filename}/verify", headers=headers).json()
            assert ver_wal["sha256_match"] is True
            assert ver_wal["quick_check_ok"] is False
            assert "sidecar" in (ver_wal["error"] or "").lower()

            listing_wal = client.get("/api/v1/backups", headers=headers).json()
            assert listing_wal["latest_healthy_at_utc"] is None
            assert listing_wal["backups"][0]["quick_check_ok"] is False
            assert "sidecar" in (listing_wal["warning"] or "").lower()

            try:
                restore_cli.restore_database(
                    cfg, backup_arg=filename, confirm=True, check_server_running=False
                )
                raise AssertionError("Expected RestoreError for unexpected -wal sidecar")
            except restore_cli.RestoreError as exc:
                assert "sidecar" in str(exc).lower()

            # 2. Malicious matching -wal + -shm pair (backup bytes still untouched!)
            shm_path.write_bytes(shm_bytes)
            assert backup_service.compute_sha256(backup_file) == orig_sha

            ver_mal = client.post(f"/api/v1/backups/{filename}/verify", headers=headers).json()
            assert ver_mal["sha256_match"] is True
            assert ver_mal["quick_check_ok"] is False
            assert "sidecar" in (ver_mal["error"] or "").lower()

            # Direct immutable inspect sees ONLY verified main .db state
            qc_ok, fk_ok, _rev, _err = backup_service.inspect_sqlite_file(
                backup_file, immutable=True
            )
            assert qc_ok is True and fk_ok is True
            with sqlite3.connect(
                backup_service.build_sqlite_uri(backup_file, immutable=True), uri=True
            ) as ic:
                name = ic.execute("SELECT name FROM workspaces WHERE slug = 'legit-ws'").fetchone()[
                    0
                ]
                assert name == "Legit WS"
    finally:
        app.state.engine.dispose()

    # Restore must abort and live DB must NEVER receive PWNED_FROM_WAL
    try:
        restore_cli.restore_database(
            cfg, backup_arg=filename, confirm=True, check_server_running=False
        )
        raise AssertionError("Expected RestoreError for malicious -wal/-shm sidecars")
    except restore_cli.RestoreError as exc:
        assert "sidecar" in str(exc).lower()

    with sqlite3.connect(str(db_path)) as conn:
        name = conn.execute("SELECT name FROM workspaces WHERE slug = 'legit-ws'").fetchone()[0]
        assert name == "Legit WS"


def test_inconsistent_sidecars_rejected_and_recover_after_removal(tmp_path: Path) -> None:
    """Corrupt -wal, orphaned -shm, and stray -journal are rejected; clean removal recovers."""
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    backup_dir = Path(cfg.backup_dir)

    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            headers = _setup_owner(client)
            created = client.post("/api/v1/backups", json={"prune": False}, headers=headers)
            assert created.status_code == 201
            filename = created.json()["backup"]["filename"]
            backup_file = backup_dir / filename

            cases = [
                (Path(f"{backup_file}-wal"), b"CORRUPT_WAL_BYTES"),
                (Path(f"{backup_file}-shm"), b"ORPHAN_SHM_BYTES"),
                (Path(f"{backup_file}-journal"), b"STRAY_JOURNAL_BYTES"),
            ]
            for sidecar_path, payload in cases:
                sidecar_path.write_bytes(payload)
                ver = client.post(f"/api/v1/backups/{filename}/verify", headers=headers).json()
                assert ver["quick_check_ok"] is False
                assert "sidecar" in (ver["error"] or "").lower()
                try:
                    restore_cli.restore_database(
                        cfg, backup_arg=filename, confirm=True, check_server_running=False
                    )
                    raise AssertionError(f"Expected RestoreError for {sidecar_path.name}")
                except restore_cli.RestoreError as exc:
                    assert "sidecar" in str(exc).lower()
                sidecar_path.unlink()

            # Removing stray sidecars allows verify and restore to succeed cleanly
            ver_clean = client.post(f"/api/v1/backups/{filename}/verify", headers=headers).json()
            assert ver_clean["sha256_match"] is True
            assert ver_clean["quick_check_ok"] is True
            assert ver_clean["foreign_key_check_ok"] is True
            assert ver_clean["error"] is None
    finally:
        app.state.engine.dispose()

    res = restore_cli.restore_database(
        cfg, backup_arg=filename, confirm=True, check_server_running=False
    )
    assert res.restored_from == filename


def test_verify_creates_no_sidecars_and_allows_subsequent_restore(tmp_path: Path) -> None:
    """Verification must never create sidecars or mutate the backup file before restore."""
    cfg = _make_backup_settings(tmp_path)
    run_migrations_head(cfg.database_url)
    db_path = tmp_path / "data" / "test.db"
    backup_dir = Path(cfg.backup_dir)

    app = create_app(cfg)
    try:
        with TestClient(app) as client:
            headers = _setup_owner(client)
            assert (
                client.post(
                    "/api/v1/workspaces",
                    json={"name": "Verified WS", "slug": "verified-ws"},
                    headers=headers,
                ).status_code
                == 201
            )
            created = client.post("/api/v1/backups", json={"prune": False}, headers=headers)
            assert created.status_code == 201
            filename = created.json()["backup"]["filename"]
            backup_file = backup_dir / filename
            sha_before = backup_service.compute_sha256(backup_file)
            mtime_before = backup_file.stat().st_mtime_ns

            ver = client.post(f"/api/v1/backups/{filename}/verify", headers=headers)
            assert ver.status_code == 200
            assert ver.json()["sha256_match"] is True
            assert ver.json()["quick_check_ok"] is True
            assert ver.json()["foreign_key_check_ok"] is True
            assert backup_service.find_backup_sidecars(backup_file) == []
            assert backup_service.compute_sha256(backup_file) == sha_before
            assert backup_file.stat().st_mtime_ns == mtime_before
    finally:
        app.state.engine.dispose()

    # Mutate live DB and restore immediately after verification
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("UPDATE workspaces SET name = 'After Verify Mutation'")
        conn.commit()
    finally:
        conn.close()

    res = restore_cli.restore_database(
        cfg, backup_arg=filename, confirm=True, check_server_running=False
    )
    assert res.restored_from == filename
    assert backup_service.find_backup_sidecars(backup_dir / filename) == []
    with sqlite3.connect(str(db_path)) as conn:
        name = conn.execute("SELECT name FROM workspaces WHERE slug = 'verified-ws'").fetchone()[0]
        assert name == "Verified WS"
