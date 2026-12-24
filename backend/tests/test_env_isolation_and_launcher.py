"""Regression tests for SANKALPA_ENV_FILE isolation, fail-closed Alembic, and desktop scripts."""

from __future__ import annotations

import hashlib
import json
import os
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from tests.conftest import TEST_JWT_SECRET

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
REAL_DB_PATH = BACKEND_DIR / "data" / "sankalpa.db"
REAL_BACKUP_DIR = BACKEND_DIR / "data" / "backups"
INSTALL_SCRIPT = REPO_ROOT / "scripts" / "install_desktop.sh"
LAUNCHER_SCRIPT = REPO_ROOT / "scripts" / "sankalpa-desktop.sh"


def _sha256_or_none(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot_real_backup_names() -> set[str]:
    if not REAL_BACKUP_DIR.is_dir():
        return set()
    return {p.name for p in REAL_BACKUP_DIR.iterdir()}


def _find_free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _clean_child_env(**extra: str) -> dict[str, str]:
    env = os.environ.copy()
    for key in (
        "SANKALPA_ENV_FILE",
        "DATABASE_URL",
        "BACKUP_DIR",
        "JWT_SECRET_KEY",
        "APP_HOST",
        "APP_PORT",
        "SANKALPA_HOST",
        "SANKALPA_PORT",
        "APP_ENV",
        "SERVE_FRONTEND_DIST",
        "FRONTEND_DIST_DIR",
    ):
        env.pop(key, None)
    env.update(extra)
    return env


def test_custom_sankalpa_env_file_does_not_read_real_backend_dotenv(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_db_before = _sha256_or_none(REAL_DB_PATH)
    monkeypatch.chdir(BACKEND_DIR)
    for key in ("JWT_SECRET_KEY", "DATABASE_URL", "BACKUP_DIR", "SANKALPA_ENV_FILE"):
        monkeypatch.delenv(key, raising=False)

    # Explicit env file omitting JWT_SECRET_KEY must NOT fall back to backend/.env.
    incomplete_env = tmp_path / "incomplete.env"
    incomplete_env.write_text(
        "APP_ENV=test\nDATABASE_URL=sqlite:///./data/sankalpa.db\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(incomplete_env))
    with pytest.raises(ValidationError):
        Settings()  # type: ignore[call-arg]

    # Empty explicit SANKALPA_ENV_FILE must fail closed.
    monkeypatch.setenv("SANKALPA_ENV_FILE", "   ")
    with pytest.raises(ValueError, match="empty"):
        Settings()  # type: ignore[call-arg]

    # Missing explicit SANKALPA_ENV_FILE must fail closed.
    missing_env = tmp_path / "does-not-exist.env"
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(missing_env))
    with pytest.raises(FileNotFoundError):
        Settings()  # type: ignore[call-arg]

    # Valid explicit env file resolves relative SQLite & backup paths relative to env file dir.
    valid_env_dir = tmp_path / "isolated"
    valid_env_dir.mkdir(parents=True)
    valid_env = valid_env_dir / "custom.env"
    valid_env.write_text(
        "\n".join(
            [
                "APP_ENV=production",
                f"JWT_SECRET_KEY={TEST_JWT_SECRET}",
                "DATABASE_URL=sqlite:///./data/sankalpa.db",
                "BACKUP_DIR=./data/backups",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(valid_env))
    cfg = Settings()  # type: ignore[call-arg]
    expected_db = (valid_env_dir / "data" / "sankalpa.db").resolve()
    expected_backups = (valid_env_dir / "data" / "backups").resolve()
    assert cfg.database_url == f"sqlite:///{expected_db}"
    assert Path(cfg.backup_dir) == expected_backups
    assert expected_db != REAL_DB_PATH.resolve()
    assert _sha256_or_none(REAL_DB_PATH) == real_db_before


def test_caller_database_url_and_backup_dir_override_env_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_db_before = _sha256_or_none(REAL_DB_PATH)
    env_file = tmp_path / "app.env"
    env_file.write_text(
        "\n".join(
            [
                "APP_ENV=production",
                f"JWT_SECRET_KEY={TEST_JWT_SECRET}",
                f"DATABASE_URL=sqlite:///{tmp_path / 'from_file.db'}",
                f"BACKUP_DIR={tmp_path / 'from_file_backups'}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    override_db = (tmp_path / "override.db").resolve()
    override_backups = (tmp_path / "override_backups").resolve()

    monkeypatch.chdir(BACKEND_DIR)
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(env_file))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{override_db}")
    monkeypatch.setenv("BACKUP_DIR", str(override_backups))

    cfg = Settings()  # type: ignore[call-arg]
    assert cfg.database_url == f"sqlite:///{override_db}"
    assert Path(cfg.backup_dir) == override_backups
    assert _sha256_or_none(REAL_DB_PATH) == real_db_before


def test_alembic_fails_closed_on_invalid_or_missing_env_file(tmp_path: Path) -> None:
    real_db_before = _sha256_or_none(REAL_DB_PATH)

    # 1. Nonexistent SANKALPA_ENV_FILE -> non-zero exit, no fallback to real DB.
    missing_env = tmp_path / "missing.env"
    proc_missing = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR,
        env=_clean_child_env(SANKALPA_ENV_FILE=str(missing_env)),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_missing.returncode != 0
    assert "does not exist" in (proc_missing.stderr + proc_missing.stdout)
    assert _sha256_or_none(REAL_DB_PATH) == real_db_before

    # 2. Invalid SANKALPA_ENV_FILE (missing JWT_SECRET_KEY) -> non-zero exit, no fallback.
    bad_env = tmp_path / "bad.env"
    bad_env.write_text("DATABASE_URL=sqlite:///./data/sankalpa.db\n", encoding="utf-8")
    proc_bad = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR,
        env=_clean_child_env(SANKALPA_ENV_FILE=str(bad_env)),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_bad.returncode != 0
    assert _sha256_or_none(REAL_DB_PATH) == real_db_before

    # 3. Valid isolated SANKALPA_ENV_FILE -> migrates ONLY the isolated DB.
    iso_dir = tmp_path / "iso_alembic"
    iso_dir.mkdir(parents=True)
    good_env = iso_dir / "sankalpa.env"
    good_env.write_text(
        "\n".join(
            [
                "APP_ENV=production",
                f"JWT_SECRET_KEY={TEST_JWT_SECRET}",
                "DATABASE_URL=sqlite:///./data/sankalpa.db",
                "BACKUP_DIR=./data/backups",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    proc_ok = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR,
        env=_clean_child_env(SANKALPA_ENV_FILE=str(good_env)),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_ok.returncode == 0, proc_ok.stderr + proc_ok.stdout
    iso_db = iso_dir / "data" / "sankalpa.db"
    assert iso_db.is_file()
    conn = sqlite3.connect(f"file:{iso_db}?mode=ro&immutable=1", uri=True)
    try:
        rev = conn.execute("SELECT version_num FROM alembic_version").fetchone()
        assert rev == ("0004_gamification_events",)
    finally:
        conn.close()
    assert _sha256_or_none(REAL_DB_PATH) == real_db_before


def test_install_desktop_backup_before_upgrade_and_systemd_env_consistency(
    tmp_path: Path,
) -> None:
    real_db_before = _sha256_or_none(REAL_DB_PATH)
    real_backups_before = _snapshot_real_backup_names()

    iso_dir = tmp_path / "desktop_iso"
    iso_dir.mkdir(parents=True)
    env_file = iso_dir / "custom.env"
    env_file.write_text(
        "\n".join(
            [
                "APP_ENV=development",
                "APP_HOST=localhost # inline comment supported",
                "APP_PORT=18901 # custom loopback port",
                f"JWT_SECRET_KEY={TEST_JWT_SECRET}",
                "DATABASE_URL=sqlite:///./data/sankalpa.db",
                "BACKUP_DIR=./data/backups",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # Migrate isolated DB so backup-before-upgrade finds it and snapshots ONLY it.
    mig = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR,
        env=_clean_child_env(SANKALPA_ENV_FILE=str(env_file)),
        capture_output=True,
        text=True,
        check=False,
    )
    assert mig.returncode == 0, mig.stderr + mig.stdout

    xdg_config = tmp_path / "xdg_config"
    xdg_data = tmp_path / "xdg_data"
    install_env = _clean_child_env(
        SANKALPA_ENV_FILE=str(env_file),
        XDG_CONFIG_HOME=str(xdg_config),
        XDG_DATA_HOME=str(xdg_data),
    )
    proc = subprocess.run(
        [
            str(INSTALL_SCRIPT),
            "--skip-deps",
            "--skip-build",
            "--skip-systemd",
            "--backup-before-upgrade",
        ],
        cwd=REPO_ROOT,
        env=install_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout

    iso_backup_dir = iso_dir / "data" / "backups"
    manifest_path = iso_backup_dir / "manifest.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert len(manifest["backups"]) == 1
    assert (iso_backup_dir / manifest["backups"][0]["filename"]).is_file()

    service_text = (xdg_config / "systemd" / "user" / "sankalpa.service").read_text(
        encoding="utf-8"
    )
    resolved_env = env_file.resolve()
    assert f"EnvironmentFile={resolved_env}" in service_text
    assert (
        f'ExecStartPre=/usr/bin/env SERVE_FRONTEND_DIST=true "SANKALPA_ENV_FILE={resolved_env}"'
        in service_text
    )
    assert (
        f'ExecStart=/usr/bin/env SERVE_FRONTEND_DIST=true "SANKALPA_ENV_FILE={resolved_env}"'
        in service_text
    )
    assert "APP_ENV=production" in service_text
    assert "SERVE_FRONTEND_DIST=true" in service_text
    assert "APP_HOST=localhost" in service_text
    assert "APP_PORT=18901" in service_text
    assert "--host localhost --port 18901" in service_text

    backup_unit_text = (xdg_config / "systemd" / "user" / "sankalpa-backup.service").read_text(
        encoding="utf-8"
    )
    assert f"EnvironmentFile={env_file.resolve()}" in backup_unit_text
    assert f'"SANKALPA_ENV_FILE={env_file.resolve()}"' in backup_unit_text

    # Non-loopback APP_HOST and invalid APP_PORT must be rejected by both scripts.
    bad_host_env = tmp_path / "bad_host.env"
    bad_host_env.write_text(
        f"APP_HOST=0.0.0.0\nAPP_PORT=18902\nJWT_SECRET_KEY={TEST_JWT_SECRET}\n",
        encoding="utf-8",
    )
    for script, args in (
        (INSTALL_SCRIPT, ["--skip-deps", "--skip-build", "--skip-systemd"]),
        (LAUNCHER_SCRIPT, ["--status"]),
    ):
        r = subprocess.run(
            [str(script), *args],
            cwd=REPO_ROOT,
            env=_clean_child_env(
                SANKALPA_ENV_FILE=str(bad_host_env),
                XDG_CONFIG_HOME=str(xdg_config),
                XDG_DATA_HOME=str(xdg_data),
                SANKALPA_NO_SYSTEMD="1",
            ),
            capture_output=True,
            text=True,
            check=False,
        )
        assert r.returncode != 0
        assert "loopback" in (r.stderr + r.stdout).lower()

    bad_port_env = tmp_path / "bad_port.env"
    bad_port_env.write_text(
        f"APP_HOST=127.0.0.1\nAPP_PORT=70000\nJWT_SECRET_KEY={TEST_JWT_SECRET}\n",
        encoding="utf-8",
    )
    for script, args in (
        (INSTALL_SCRIPT, ["--skip-deps", "--skip-build", "--skip-systemd"]),
        (LAUNCHER_SCRIPT, ["--status"]),
    ):
        r = subprocess.run(
            [str(script), *args],
            cwd=REPO_ROOT,
            env=_clean_child_env(
                SANKALPA_ENV_FILE=str(bad_port_env),
                XDG_CONFIG_HOME=str(xdg_config),
                XDG_DATA_HOME=str(xdg_data),
                SANKALPA_NO_SYSTEMD="1",
            ),
            capture_output=True,
            text=True,
            check=False,
        )
        assert r.returncode != 0
        assert "65535" in (r.stderr + r.stdout)

    assert _sha256_or_none(REAL_DB_PATH) == real_db_before
    assert _snapshot_real_backup_names() == real_backups_before


def test_desktop_launcher_isolated_fallback_status_stop_and_database_url_precedence(
    tmp_path: Path,
) -> None:
    real_db_before = _sha256_or_none(REAL_DB_PATH)
    port = _find_free_loopback_port()

    iso_dir = tmp_path / "launcher_iso"
    iso_dir.mkdir(parents=True)
    env_file = iso_dir / "desktop.env"
    env_file_db = (iso_dir / "data" / "from_env_file.db").resolve()
    override_db = (iso_dir / "override" / "caller.db").resolve()
    env_file.write_text(
        "\n".join(
            [
                "APP_ENV=development",
                "APP_HOST=127.0.0.1",
                f"APP_PORT={port}",
                f"JWT_SECRET_KEY={TEST_JWT_SECRET}",
                f"DATABASE_URL=sqlite:///{env_file_db}",
                f"BACKUP_DIR={iso_dir / 'backups'}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    dist_dir = tmp_path / "dist"
    dist_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body>SANKALPA</body></html>",
        encoding="utf-8",
    )

    xdg_state = tmp_path / "xdg_state"
    xdg_data = tmp_path / "xdg_data"
    xdg_config = tmp_path / "xdg_config"
    child_env = _clean_child_env(
        SANKALPA_ENV_FILE=str(env_file),
        DATABASE_URL=f"sqlite:///{override_db}",
        SANKALPA_FRONTEND_DIST=str(dist_dir),
        SANKALPA_NO_SYSTEMD="1",
        SANKALPA_DRY_RUN="1",
        XDG_STATE_HOME=str(xdg_state),
        XDG_DATA_HOME=str(xdg_data),
        XDG_CONFIG_HOME=str(xdg_config),
    )

    try:
        start_proc = subprocess.run(
            [str(LAUNCHER_SCRIPT)],
            cwd=REPO_ROOT,
            env=child_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert start_proc.returncode == 0, start_proc.stderr + start_proc.stdout
        assert "DRY_RUN_LAUNCH:" in start_proc.stdout

        # Caller DATABASE_URL must win over env file's DATABASE_URL for both Alembic and Uvicorn.
        assert override_db.is_file()
        assert not env_file_db.exists()

        conn = sqlite3.connect(f"file:{override_db}?mode=ro&immutable=1", uri=True)
        try:
            rev = conn.execute("SELECT version_num FROM alembic_version").fetchone()
            assert rev == ("0004_gamification_events",)
        finally:
            conn.close()

        status_proc = subprocess.run(
            [str(LAUNCHER_SCRIPT), "--status"],
            cwd=REPO_ROOT,
            env=child_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert status_proc.returncode == 0, status_proc.stderr + status_proc.stdout
        assert "App version:      1.0.0" in status_proc.stdout
        assert "Schema revision:  0004_gamification_events" in status_proc.stdout
    finally:
        stop_proc = subprocess.run(
            [str(LAUNCHER_SCRIPT), "--stop"],
            cwd=REPO_ROOT,
            env=child_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert stop_proc.returncode == 0, stop_proc.stderr + stop_proc.stdout

    assert _sha256_or_none(REAL_DB_PATH) == real_db_before
