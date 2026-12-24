"""Isolated tests for desktop packaging, systemd precedence, PID safety, and port checks (M6)."""

from __future__ import annotations

import os
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from tests.conftest import TEST_JWT_SECRET, run_migrations_head

REPO_ROOT = Path(__file__).resolve().parents[2]
LAUNCHER_SCRIPT = REPO_ROOT / "scripts" / "sankalpa-desktop.sh"
INSTALL_SCRIPT = REPO_ROOT / "scripts" / "install_desktop.sh"
SERVICE_TEMPLATE = REPO_ROOT / "packaging" / "linux" / "sankalpa.service.in"
BACKUP_SERVICE_TEMPLATE = REPO_ROOT / "packaging" / "linux" / "sankalpa-backup.service.in"
DESKTOP_TEMPLATE = REPO_ROOT / "packaging" / "linux" / "sankalpa.desktop.in"


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _make_fake_dist(dist_dir: Path) -> Path:
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body>SANKALPA_H2_SPA_OK</body></html>",
        encoding="utf-8",
    )
    return dist_dir


def _run_install_in_isolated_root(
    tmp_path: Path,
    repo_dirname: str,
) -> tuple[Path, Path, Path, Path]:
    fake_root = tmp_path / repo_dirname
    (fake_root / "backend").mkdir(parents=True)
    (fake_root / "frontend" / "public").mkdir(parents=True)
    (fake_root / "packaging" / "linux").mkdir(parents=True)
    (fake_root / "scripts").mkdir(parents=True)

    (fake_root / "backend" / ".env").write_text(
        f"JWT_SECRET_KEY={TEST_JWT_SECRET}\nAPP_HOST=127.0.0.1\nSERVE_FRONTEND_DIST=false\n",
        encoding="utf-8",
    )
    (fake_root / "frontend" / "public" / "favicon.svg").write_text(
        "<svg xmlns='http://www.w3.org/2000/svg'></svg>\n",
        encoding="utf-8",
    )
    for src in (
        SERVICE_TEMPLATE,
        BACKUP_SERVICE_TEMPLATE,
        DESKTOP_TEMPLATE,
        REPO_ROOT / "packaging" / "linux" / "sankalpa-backup.timer",
    ):
        shutil.copy2(src, fake_root / "packaging" / "linux" / src.name)
    for src in (INSTALL_SCRIPT, LAUNCHER_SCRIPT):
        dst = fake_root / "scripts" / src.name
        shutil.copy2(src, dst)
        dst.chmod(0o755)

    xdg_config = tmp_path / "xdg_config"
    xdg_data = tmp_path / "xdg_data"
    env = os.environ.copy()
    env["XDG_CONFIG_HOME"] = str(xdg_config)
    env["XDG_DATA_HOME"] = str(xdg_data)
    uv_bin = shutil.which("uv") or "/usr/bin/true"
    env["UV_BIN"] = uv_bin

    res = subprocess.run(
        [
            "bash",
            str(fake_root / "scripts" / "install_desktop.sh"),
            "--skip-build",
            "--skip-systemd",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"install failed: stdout={res.stdout} stderr={res.stderr}"

    service_file = xdg_config / "systemd" / "user" / "sankalpa.service"
    backup_service_file = xdg_config / "systemd" / "user" / "sankalpa-backup.service"
    desktop_file = xdg_data / "applications" / "sankalpa.desktop"
    return fake_root, service_file, backup_service_file, desktop_file


def test_h2_systemd_env_overrides_dotenv_serve_frontend_dist_false(tmp_path: Path) -> None:
    """H-2: ExecStart /usr/bin/env overrides SERVE_FRONTEND_DIST=false and APP_HOST in .env."""
    fake_root, service_file, _backup_svc, desktop_file = _run_install_in_isolated_root(
        tmp_path, "repo-normal"
    )
    content = service_file.read_text(encoding="utf-8")
    assert "Environment=SERVE_FRONTEND_DIST=" not in content
    assert "EnvironmentFile=" not in content
    assert f'Environment="SANKALPA_ENV_FILE={fake_root}/backend/.env"' in content
    assert "ExecStart=/usr/bin/env SERVE_FRONTEND_DIST=true " in content
    assert "APP_HOST=127.0.0.1" in content
    assert "APP_PORT=8000" in content
    assert "--host 127.0.0.1" in content

    # Extract ExecStart /usr/bin/env assignments and simulate systemd loading .env first
    exec_line = next(
        line.removeprefix("ExecStart=")
        for line in content.splitlines()
        if line.startswith("ExecStart=")
    )
    tokens = shlex.split(exec_line)
    assert tokens[0] == "/usr/bin/env"
    env_overrides: list[str] = []
    for tok in tokens[1:]:
        if "=" in tok and not tok.startswith("/"):
            env_overrides.append(tok)
        else:
            break

    dist_dir = _make_fake_dist(fake_root / "frontend" / "dist")
    db_path = tmp_path / "h2_test.db"
    db_url = f"sqlite:///{db_path}"
    run_migrations_head(db_url)

    # Child process inherits backend/.env explicitly setting SERVE_FRONTEND_DIST=false
    # and APP_HOST=0.0.0.0, then runs through /usr/bin/env overrides from the unit file.
    child_env = os.environ.copy()
    child_env["JWT_SECRET_KEY"] = TEST_JWT_SECRET
    child_env["DATABASE_URL"] = db_url
    child_env["SERVE_FRONTEND_DIST"] = "false"
    child_env["APP_HOST"] = "0.0.0.0"

    probe_code = (
        "from fastapi.testclient import TestClient; "
        "from app.core.config import Settings; "
        "from app.main import create_app; "
        "s = Settings(); "
        "assert s.serve_frontend_dist is True, s.serve_frontend_dist; "
        "assert s.app_host == '127.0.0.1', s.app_host; "
        f"assert s.frontend_dist_dir == {str(dist_dir)!r}, s.frontend_dist_dir; "
        "app = create_app(s); "
        "c = TestClient(app); "
        "r = c.get('/'); "
        "assert r.status_code == 200 and 'SANKALPA_H2_SPA_OK' in r.text, r.text; "
        "app.state.engine.dispose(); "
        "print('H2_OVERRIDE_OK')"
    )
    proc = subprocess.run(
        ["/usr/bin/env", *env_overrides, sys.executable, "-c", probe_code],
        cwd=str(REPO_ROOT / "backend"),
        env=child_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout} stderr={proc.stderr}"
    assert "H2_OVERRIDE_OK" in proc.stdout

    if shutil.which("desktop-file-validate"):
        dv = subprocess.run(
            ["desktop-file-validate", str(desktop_file)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert dv.returncode == 0, f"desktop-file-validate failed: {dv.stdout} {dv.stderr}"


def test_l4_desktop_template_substitution_handles_unusual_paths(tmp_path: Path) -> None:
    """L-4: Spaces, &, |, and % in installation path render cleanly without sed breakage."""
    unusual = "my & weird | path %u (sankalpa)"
    fake_root, service_file, backup_service_file, desktop_file = _run_install_in_isolated_root(
        tmp_path, unusual
    )
    expected_root_escaped_systemd = str(fake_root).replace("%", "%%")

    svc_text = service_file.read_text(encoding="utf-8")
    assert "EnvironmentFile=" not in svc_text
    assert f"WorkingDirectory={expected_root_escaped_systemd}/backend" in svc_text
    expected_env_line = (
        f'Environment="SANKALPA_ENV_FILE={expected_root_escaped_systemd}/backend/.env"'
    )
    assert expected_env_line in svc_text
    assert f"FRONTEND_DIST_DIR={expected_root_escaped_systemd}/frontend/dist" in svc_text

    bak_text = backup_service_file.read_text(encoding="utf-8")
    assert "EnvironmentFile=" not in bak_text
    assert f"WorkingDirectory={expected_root_escaped_systemd}/backend" in bak_text
    assert expected_env_line in bak_text

    desk_text = desktop_file.read_text(encoding="utf-8")
    expected_root_escaped_desktop = str(fake_root).replace("%", "%%")
    expected_env_escaped_desktop = f"{expected_root_escaped_desktop}/backend/.env"
    assert (
        "Exec=/usr/bin/env "
        f'"SANKALPA_ENV_FILE={expected_env_escaped_desktop}" '
        '"SANKALPA_HOST=127.0.0.1" "SANKALPA_PORT=8000" '
        f'"{expected_root_escaped_desktop}/scripts/sankalpa-desktop.sh"' in desk_text
    )
    assert (
        "Exec=/usr/bin/env "
        f'"SANKALPA_ENV_FILE={expected_env_escaped_desktop}" '
        '"SANKALPA_HOST=127.0.0.1" "SANKALPA_PORT=8000" '
        f'"{expected_root_escaped_desktop}/scripts/sankalpa-desktop.sh" --stop' in desk_text
    )

    if shutil.which("desktop-file-validate"):
        dv = subprocess.run(
            ["desktop-file-validate", str(desktop_file)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert dv.returncode == 0, f"desktop-file-validate failed: {dv.stdout} {dv.stderr}"


def test_m2_launcher_rejects_non_loopback_host(tmp_path: Path) -> None:
    """M-2: Non-loopback SANKALPA_HOST is rejected for both start and --stop."""
    env = os.environ.copy()
    env["SANKALPA_NO_SYSTEMD"] = "1"
    env["SANKALPA_DRY_RUN"] = "1"
    env["SANKALPA_HOST"] = "0.0.0.0"
    env["XDG_STATE_HOME"] = str(tmp_path / "state")
    env["XDG_DATA_HOME"] = str(tmp_path / "data")

    for args in ([], ["--stop"]):
        res = subprocess.run(
            ["bash", str(LAUNCHER_SCRIPT), *args],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode != 0
        assert "loopback" in res.stderr.lower()


def test_m2_launcher_refuses_to_kill_unrelated_or_reused_pid(tmp_path: Path) -> None:
    """M-2: Unrelated PID or mismatched starttime in backend.pid must never be signaled."""
    state_dir = tmp_path / "state" / "sankalpa"
    state_dir.mkdir(parents=True)
    pid_file = state_dir / "backend.pid"

    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        # Case 1: unrelated process PID with no starttime
        pid_file.write_text(f"{sleeper.pid}\n", encoding="utf-8")
        env = os.environ.copy()
        env["SANKALPA_NO_SYSTEMD"] = "1"
        env["XDG_STATE_HOME"] = str(tmp_path / "state")
        env["XDG_DATA_HOME"] = str(tmp_path / "data")

        res = subprocess.run(
            ["bash", str(LAUNCHER_SCRIPT), "--stop"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode != 0
        assert "refusing to terminate" in res.stderr.lower()
        assert sleeper.poll() is None, "Unrelated PID must still be alive!"
        assert not pid_file.exists()

        # Case 2: mismatched starttime (simulated PID reuse)
        pid_file.write_text(f"{sleeper.pid} 999999999999\n", encoding="utf-8")
        res2 = subprocess.run(
            ["bash", str(LAUNCHER_SCRIPT), "--stop"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res2.returncode != 0
        assert "refusing to terminate" in res2.stderr.lower()
        assert sleeper.poll() is None, "PID with mismatched starttime must still be alive!"
    finally:
        sleeper.terminate()
        sleeper.wait(timeout=5)


def test_m2_fallback_backend_pid_permissions_and_clean_stop(tmp_path: Path) -> None:
    """M-2: Fallback backend creates 0600 backend.pid with starttime and stops cleanly."""
    port = _find_free_port()
    db_path = tmp_path / "fallback.db"
    db_url = f"sqlite:///{db_path}"
    run_migrations_head(db_url)
    dist_dir = _make_fake_dist(tmp_path / "dist")
    state_dir = tmp_path / "state"
    data_dir = tmp_path / "data"

    env = os.environ.copy()
    env["SANKALPA_NO_SYSTEMD"] = "1"
    env["SANKALPA_DRY_RUN"] = "1"
    env["SANKALPA_HOST"] = "127.0.0.1"
    env["SANKALPA_PORT"] = str(port)
    env["SANKALPA_FRONTEND_DIST"] = str(dist_dir)
    env["SANKALPA_BROWSER_BIN"] = "/usr/bin/true"
    env["XDG_STATE_HOME"] = str(state_dir)
    env["XDG_DATA_HOME"] = str(data_dir)
    env["DATABASE_URL"] = db_url
    env["JWT_SECRET_KEY"] = TEST_JWT_SECRET

    try:
        start_res = subprocess.run(
            ["bash", str(LAUNCHER_SCRIPT)],
            env=env,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        assert start_res.returncode == 0, f"stdout={start_res.stdout} stderr={start_res.stderr}"
        pid_file = state_dir / "sankalpa" / "backend.pid"
        assert pid_file.exists()
        assert stat.S_IMODE(pid_file.stat().st_mode) == 0o600
        parts = pid_file.read_text(encoding="utf-8").strip().split()
        assert len(parts) == 2
        assert parts[0].isdigit() and parts[1].isdigit()
    finally:
        stop_res = subprocess.run(
            ["bash", str(LAUNCHER_SCRIPT), "--stop"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        assert stop_res.returncode == 0, f"stdout={stop_res.stdout} stderr={stop_res.stderr}"


@pytest.mark.parametrize("status_code", [404, 403, 500])
def test_m3_foreign_http_port_conflict_detected_immediately(
    tmp_path: Path, status_code: int
) -> None:
    """M-3: Occupied port returning HTTP 404/403/500 fails immediately without fallback start."""

    class ForeignHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            self.send_response(status_code)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"foreign server")

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), ForeignHandler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        state_dir = tmp_path / f"state_{status_code}"
        env = os.environ.copy()
        env["SANKALPA_NO_SYSTEMD"] = "1"
        env["SANKALPA_DRY_RUN"] = "1"
        env["SANKALPA_HOST"] = "127.0.0.1"
        env["SANKALPA_PORT"] = str(port)
        env["XDG_STATE_HOME"] = str(state_dir)
        env["XDG_DATA_HOME"] = str(tmp_path / f"data_{status_code}")

        t0 = time.monotonic()
        res = subprocess.run(
            ["bash", str(LAUNCHER_SCRIPT)],
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        elapsed = time.monotonic() - t0
        assert res.returncode == 1
        assert elapsed < 3.0
        assert "already in use" in res.stderr.lower()
        assert not (state_dir / "sankalpa" / "backend.pid").exists()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_m3_foreign_non_http_tcp_port_conflict_detected_immediately(tmp_path: Path) -> None:
    """M-3: Non-HTTP TCP listener occupying the port fails immediately."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(5)
    port = int(srv.getsockname()[1])
    stop_event = threading.Event()

    def _accept_loop() -> None:
        srv.settimeout(0.2)
        while not stop_event.is_set():
            try:
                conn, _addr = srv.accept()
                conn.close()
            except TimeoutError:
                continue
            except OSError:
                break

    t = threading.Thread(target=_accept_loop, daemon=True)
    t.start()
    try:
        state_dir = tmp_path / "state_tcp"
        env = os.environ.copy()
        env["SANKALPA_NO_SYSTEMD"] = "1"
        env["SANKALPA_DRY_RUN"] = "1"
        env["SANKALPA_HOST"] = "127.0.0.1"
        env["SANKALPA_PORT"] = str(port)
        env["XDG_STATE_HOME"] = str(state_dir)
        env["XDG_DATA_HOME"] = str(tmp_path / "data_tcp")

        t0 = time.monotonic()
        res = subprocess.run(
            ["bash", str(LAUNCHER_SCRIPT)],
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        elapsed = time.monotonic() - t0
        assert res.returncode == 1
        assert elapsed < 3.0
        assert "already in use" in res.stderr.lower()
        assert not (state_dir / "sankalpa" / "backend.pid").exists()
    finally:
        stop_event.set()
        srv.close()
        t.join(timeout=2)
