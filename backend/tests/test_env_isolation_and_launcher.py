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
    fake_cwd = tmp_path / "fake_backend"
    fake_cwd.mkdir(parents=True)
    decoy_secret = "decoy-dotenv-secret-key-should-never-leak-0123456789"
    (fake_cwd / ".env").write_text(
        "\n".join(
            [
                f"JWT_SECRET_KEY={decoy_secret}",
                "APP_PORT=19999",
                "LOG_LEVEL=DEBUG",
                "DATABASE_URL=sqlite:///./decoy_data/decoy.db",
                "BACKUP_DIR=./decoy_backups",
                "RESEND_FROM_EMAIL=decoy@example.com",
                "ACCESS_TOKEN_EXPIRE_MINUTES=45",
                "APP_PUBLIC_BASE_URL=http://127.0.0.1:19999",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(fake_cwd)
    for key in (
        "JWT_SECRET_KEY",
        "DATABASE_URL",
        "BACKUP_DIR",
        "SANKALPA_ENV_FILE",
        "APP_PORT",
        "LOG_LEVEL",
        "RESEND_FROM_EMAIL",
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "APP_PUBLIC_BASE_URL",
    ):
        monkeypatch.delenv(key, raising=False)

    # Explicit env file omitting JWT_SECRET_KEY must NOT fall back to ./.env (even on clean CI).
    incomplete_env = tmp_path / "incomplete.env"
    incomplete_env.write_text(
        "APP_ENV=test\nDATABASE_URL=sqlite:///./data/sankalpa.db\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(incomplete_env))
    with pytest.raises(ValidationError):
        Settings()  # type: ignore[call-arg]

    # Empty, space-only, and tab-only explicit SANKALPA_ENV_FILE must fail closed.
    for empty_val in ("", "   ", "\t"):
        monkeypatch.setenv("SANKALPA_ENV_FILE", empty_val)
        with pytest.raises(ValueError, match="empty"):
            Settings()  # type: ignore[call-arg]

    # Missing explicit SANKALPA_ENV_FILE and directory path must fail closed.
    missing_env = tmp_path / "does-not-exist.env"
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(missing_env))
    with pytest.raises(FileNotFoundError):
        Settings()  # type: ignore[call-arg]

    env_dir_target = tmp_path / "is_a_dir"
    env_dir_target.mkdir()
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(env_dir_target))
    with pytest.raises(FileNotFoundError):
        Settings()  # type: ignore[call-arg]

    # Minimal valid explicit env file must NOT inherit any optional sentinel from decoy ./.env,
    # and relative default paths must resolve against the explicit env file's parent dir.
    valid_env_dir = tmp_path / "isolated"
    valid_env_dir.mkdir(parents=True)
    valid_env = valid_env_dir / "custom.env"
    valid_env.write_text(f"JWT_SECRET_KEY={TEST_JWT_SECRET}\n", encoding="utf-8")
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(valid_env))
    cfg = Settings()  # type: ignore[call-arg]
    expected_db = (valid_env_dir / "data" / "sankalpa.db").resolve()
    expected_backups = (valid_env_dir / "data" / "backups").resolve()
    assert cfg.jwt_secret_key == TEST_JWT_SECRET
    assert cfg.app_port == 8000
    assert cfg.log_level == "INFO"
    assert cfg.resend_from_email is None
    assert cfg.access_token_expire_minutes == 15
    assert cfg.app_public_base_url == "http://127.0.0.1:5173"
    assert cfg.database_url == f"sqlite:///{expected_db}"
    assert Path(cfg.backup_dir) == expected_backups
    assert "decoy" not in cfg.database_url
    assert "decoy" not in cfg.backup_dir
    assert expected_db != REAL_DB_PATH.resolve()

    # Inline # comments in explicit env file are stripped cleanly via python-dotenv.
    comment_env = valid_env_dir / "comments.env"
    comment_env.write_text(
        "\n".join(
            [
                f"JWT_SECRET_KEY={TEST_JWT_SECRET}",
                "LOG_LEVEL=WARNING # inline comment",
                "DATABASE_URL=sqlite:///./data/inline.db # relative db comment",
                "BACKUP_DIR=./data/inline_backups # backup comment",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SANKALPA_ENV_FILE", str(comment_env))
    comment_cfg = Settings()  # type: ignore[call-arg]
    assert comment_cfg.log_level == "WARNING"
    expected_inline_db = (valid_env_dir / "data" / "inline.db").resolve()
    assert comment_cfg.database_url == f"sqlite:///{expected_inline_db}"
    assert Path(comment_cfg.backup_dir) == (valid_env_dir / "data" / "inline_backups").resolve()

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
    assert "EnvironmentFile=" not in service_text
    assert f'Environment="SANKALPA_ENV_FILE={resolved_env}"' in service_text
    service_lines = service_text.splitlines()
    exec_start_pre_lines = [line for line in service_lines if line.startswith("ExecStartPre=")]
    exec_start_lines = [line for line in service_lines if line.startswith("ExecStart=")]
    assert len(exec_start_pre_lines) == 1
    assert len(exec_start_lines) == 1
    for line in (exec_start_pre_lines[0], exec_start_lines[0]):
        assert "/usr/bin/env " in line
        assert "SERVE_FRONTEND_DIST=true" in line
        assert f'"SANKALPA_ENV_FILE={resolved_env}"' in line
        assert "APP_ENV=production" in line
        assert "FRONTEND_DIST_DIR=" in line
        assert "APP_HOST=localhost" in line
        assert "APP_PORT=18901" in line
    assert "--host localhost --port 18901" in exec_start_lines[0]

    backup_unit_text = (xdg_config / "systemd" / "user" / "sankalpa-backup.service").read_text(
        encoding="utf-8"
    )
    assert "EnvironmentFile=" not in backup_unit_text
    assert f'Environment="SANKALPA_ENV_FILE={resolved_env}"' in backup_unit_text
    backup_exec_lines = [
        line for line in backup_unit_text.splitlines() if line.startswith("ExecStart=")
    ]
    assert len(backup_exec_lines) == 1
    assert "/usr/bin/env " in backup_exec_lines[0]
    assert f'"SANKALPA_ENV_FILE={resolved_env}"' in backup_exec_lines[0]
    assert "app.cli.backup" in backup_exec_lines[0]

    desktop_text = (xdg_data / "applications" / "sankalpa.desktop").read_text(encoding="utf-8")
    desktop_exec_lines = [line for line in desktop_text.splitlines() if line.startswith("Exec=")]
    assert len(desktop_exec_lines) == 2
    for line in desktop_exec_lines:
        assert f'"SANKALPA_ENV_FILE={resolved_env}"' in line
        assert '"SANKALPA_HOST=localhost"' in line
        assert '"SANKALPA_PORT=18901"' in line

    # Leading-zero decimal ports (08080, 0100) must parse as base-10, not octal; 00000 rejected.
    for raw_port, expected_port in (("08080", "8080"), ("0100", "100")):
        lz_env = tmp_path / f"lz_{raw_port}.env"
        lz_env.write_text(
            f"APP_HOST=127.0.0.1\nAPP_PORT={raw_port}\nJWT_SECRET_KEY={TEST_JWT_SECRET}\n",
            encoding="utf-8",
        )
        lz_xdg_cfg = tmp_path / f"xdg_cfg_{raw_port}"
        lz_xdg_data = tmp_path / f"xdg_data_{raw_port}"
        lz_res = subprocess.run(
            [str(INSTALL_SCRIPT), "--skip-deps", "--skip-build", "--skip-systemd"],
            cwd=REPO_ROOT,
            env=_clean_child_env(
                SANKALPA_ENV_FILE=str(lz_env),
                XDG_CONFIG_HOME=str(lz_xdg_cfg),
                XDG_DATA_HOME=str(lz_xdg_data),
            ),
            capture_output=True,
            text=True,
            check=False,
        )
        assert lz_res.returncode == 0, lz_res.stderr + lz_res.stdout
        lz_svc = (lz_xdg_cfg / "systemd" / "user" / "sankalpa.service").read_text(encoding="utf-8")
        assert f"APP_PORT={expected_port}" in lz_svc
        assert f"--port {expected_port}" in lz_svc
        lz_status = subprocess.run(
            [str(LAUNCHER_SCRIPT), "--status"],
            cwd=REPO_ROOT,
            env=_clean_child_env(
                SANKALPA_ENV_FILE=str(lz_env),
                XDG_CONFIG_HOME=str(lz_xdg_cfg),
                XDG_DATA_HOME=str(lz_xdg_data),
                SANKALPA_NO_SYSTEMD="1",
            ),
            capture_output=True,
            text=True,
            check=False,
        )
        assert f"http://127.0.0.1:{expected_port}" in lz_status.stdout

    zero_port_env = tmp_path / "zero_port.env"
    zero_port_env.write_text(
        f"APP_HOST=127.0.0.1\nAPP_PORT=00000\nJWT_SECRET_KEY={TEST_JWT_SECRET}\n",
        encoding="utf-8",
    )
    for script, args in (
        (INSTALL_SCRIPT, ["--skip-deps", "--skip-build", "--skip-systemd"]),
        (LAUNCHER_SCRIPT, ["--status"]),
    ):
        zr = subprocess.run(
            [str(script), *args],
            cwd=REPO_ROOT,
            env=_clean_child_env(
                SANKALPA_ENV_FILE=str(zero_port_env),
                XDG_CONFIG_HOME=str(xdg_config),
                XDG_DATA_HOME=str(xdg_data),
                SANKALPA_NO_SYSTEMD="1",
            ),
            capture_output=True,
            text=True,
            check=False,
        )
        assert zr.returncode != 0
        assert "65535" in (zr.stderr + zr.stdout)

    # Empty/whitespace/tab SANKALPA_ENV_FILE must fail closed in both scripts.
    for empty_val in ("", "   ", "\t"):
        for script, args in (
            (INSTALL_SCRIPT, ["--skip-deps", "--skip-build", "--skip-systemd"]),
            (LAUNCHER_SCRIPT, ["--status"]),
        ):
            er = subprocess.run(
                [str(script), *args],
                cwd=REPO_ROOT,
                env=_clean_child_env(
                    SANKALPA_ENV_FILE=empty_val,
                    XDG_CONFIG_HOME=str(xdg_config),
                    XDG_DATA_HOME=str(xdg_data),
                    SANKALPA_NO_SYSTEMD="1",
                ),
                capture_output=True,
                text=True,
                check=False,
            )
            assert er.returncode != 0
            assert "empty" in (er.stderr + er.stdout).lower()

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


def test_launcher_systemd_fragment_path_isolation_and_missing_env_fail_closed(
    tmp_path: Path,
) -> None:
    real_db_before = _sha256_or_none(REAL_DB_PATH)
    port = _find_free_loopback_port()

    custom_env = (tmp_path / "custom.env").resolve()
    other_env = (tmp_path / "other.env").resolve()
    custom_env.write_text(
        f"APP_HOST=127.0.0.1\nAPP_PORT={port}\nJWT_SECRET_KEY={TEST_JWT_SECRET}\n",
        encoding="utf-8",
    )
    other_env.write_text(
        f"APP_HOST=127.0.0.1\nAPP_PORT={port}\nJWT_SECRET_KEY={TEST_JWT_SECRET}\n",
        encoding="utf-8",
    )

    # Create a spoofed unit matching custom_env inside XDG_CONFIG_HOME.
    xdg_config = tmp_path / "xdg_config"
    spoof_unit_dir = xdg_config / "systemd" / "user"
    spoof_unit_dir.mkdir(parents=True)
    (spoof_unit_dir / "sankalpa.service").write_text(
        "\n".join(
            [
                "[Service]",
                f'Environment="SANKALPA_ENV_FILE={custom_env}"',
                f'ExecStartPre=/usr/bin/env "SANKALPA_ENV_FILE={custom_env}" /usr/bin/true',
                f'ExecStart=/usr/bin/env "SANKALPA_ENV_FILE={custom_env}" /usr/bin/true',
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # Separate active unit returned by mocked systemctl FragmentPath.
    real_unit_dir = tmp_path / "active_unit"
    real_unit_dir.mkdir(parents=True)
    active_unit = real_unit_dir / "sankalpa.service"

    mock_bin = tmp_path / "mock_bin"
    mock_bin.mkdir()
    call_log = tmp_path / "systemctl.log"
    mock_systemctl = mock_bin / "systemctl"
    mock_systemctl.write_text(
        "\n".join(
            [
                "#!/usr/bin/env bash",
                'printf "%s\\n" "$*" >> "$MOCK_SYSTEMCTL_LOG"',
                'if [[ "$1" == "--user" && "$2" == "list-unit-files" ]]; then',
                '  echo "sankalpa.service enabled enabled"',
                "  exit 0",
                "fi",
                'if [[ "$1" == "--user" && "$2" == "show" ]]; then',
                '  printf "%s\\n" "$MOCK_FRAGMENT_PATH"',
                "  exit 0",
                "fi",
                'if [[ "$1" == "--user" && "$2" == "is-active" ]]; then',
                '  echo "active"',
                "  exit 0",
                "fi",
                "exit 0",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    mock_systemctl.chmod(0o755)

    def _run_launcher(
        args: list[str],
        env_file_val: str,
        frag_path: Path,
    ) -> subprocess.CompletedProcess[str]:
        child_env = _clean_child_env(
            SANKALPA_ENV_FILE=env_file_val,
            XDG_CONFIG_HOME=str(xdg_config),
            XDG_DATA_HOME=str(tmp_path / "xdg_data"),
            XDG_STATE_HOME=str(tmp_path / "xdg_state"),
            MOCK_SYSTEMCTL_LOG=str(call_log),
            MOCK_FRAGMENT_PATH=str(frag_path),
        )
        child_env["PATH"] = f"{mock_bin}:{child_env['PATH']}"
        return subprocess.run(
            [str(LAUNCHER_SCRIPT), *args],
            cwd=REPO_ROOT,
            env=child_env,
            capture_output=True,
            text=True,
            check=False,
        )

    # 1. XDG spoof cannot fool FragmentPath: mismatched Environment= unit is ignored.
    active_unit.write_text(
        "\n".join(
            [
                "[Service]",
                f'Environment="SANKALPA_ENV_FILE={other_env}"',
                f'ExecStartPre=/usr/bin/env "SANKALPA_ENV_FILE={other_env}" /usr/bin/true',
                f'ExecStart=/usr/bin/env "SANKALPA_ENV_FILE={other_env}" /usr/bin/true',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    call_log.write_text("", encoding="utf-8")
    r_mismatch = _run_launcher(["--status"], str(custom_env), active_unit)
    calls = call_log.read_text(encoding="utf-8")
    assert "Service mode:     none" in r_mismatch.stdout
    assert "show -p FragmentPath --value sankalpa.service" in calls
    assert "is-active" not in calls
    assert "start sankalpa.service" not in calls
    assert "stop sankalpa.service" not in calls

    # 2. Legacy EnvironmentFile= mismatch is also ignored.
    active_unit.write_text(
        f"[Service]\nEnvironmentFile={other_env}\nExecStart=/usr/bin/true\n",
        encoding="utf-8",
    )
    call_log.write_text("", encoding="utf-8")
    r_legacy = _run_launcher(["--status"], str(custom_env), active_unit)
    calls_legacy = call_log.read_text(encoding="utf-8")
    assert "Service mode:     none" in r_legacy.stdout
    assert "is-active" not in calls_legacy

    # 3. Matching FragmentPath is detected as systemd mode.
    active_unit.write_text(
        "\n".join(
            [
                "[Service]",
                f'Environment="SANKALPA_ENV_FILE={custom_env}"',
                f'ExecStartPre=/usr/bin/env "SANKALPA_ENV_FILE={custom_env}" /usr/bin/true',
                f'ExecStart=/usr/bin/env "SANKALPA_ENV_FILE={custom_env}" /usr/bin/true',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    call_log.write_text("", encoding="utf-8")
    r_match = _run_launcher(["--status"], str(custom_env), active_unit)
    calls_match = call_log.read_text(encoding="utf-8")
    assert "Service mode:     systemd" in r_match.stdout
    assert "systemd status:   active" in r_match.stdout
    assert "is-active sankalpa.service" in calls_match

    # 4. Missing/dir/empty/tab explicit SANKALPA_ENV_FILE fail closed with zero systemctl calls.
    missing_path = tmp_path / "does-not-exist.env"
    dir_path = tmp_path / "env_dir"
    dir_path.mkdir()
    for bad_env in (str(missing_path), str(dir_path), "", "   ", "\t"):
        for args in (["--status"], ["--stop"]):
            call_log.write_text("", encoding="utf-8")
            rb = _run_launcher(args, bad_env, active_unit)
            assert rb.returncode != 0
            assert "sankalpa_env_file" in (rb.stderr + rb.stdout).lower()
            assert call_log.read_text(encoding="utf-8") == ""

    assert _sha256_or_none(REAL_DB_PATH) == real_db_before
