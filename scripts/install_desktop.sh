#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
PACKAGING_DIR="$ROOT_DIR/packaging/linux"

WITH_BACKUP_TIMER=0
SKIP_BUILD=0
SKIP_DEPS=0
SKIP_SYSTEMD=0
BACKUP_BEFORE_UPGRADE=0

for arg in "$@"; do
  case "$arg" in
    --with-backup-timer) WITH_BACKUP_TIMER=1 ;;
    --skip-build) SKIP_BUILD=1 ;;
    --skip-deps) SKIP_DEPS=1 ;;
    --skip-systemd) SKIP_SYSTEMD=1 ;;
    --backup-before-upgrade) BACKUP_BEFORE_UPGRADE=1 ;;
    --help|-h)
      cat <<EOF
Usage: $0 [options]

Options:
  --with-backup-timer     Enable the daily automated SQLite backup timer
  --backup-before-upgrade Create an online SQLite backup before restarting
  --skip-deps             Skip Python/Node dependency installation
  --skip-build            Skip building frontend/dist
  --skip-systemd          Render templates/desktop files without calling systemctl
  --help, -h              Show this help message

Preserves existing backend/.env, backend/data/sankalpa.db, and backups across upgrades.
EOF
      exit 0
      ;;
    *)
      echo "Error: Unknown option '$arg'. Run with --help for usage." >&2
      exit 2
      ;;
  esac
done

UV_BIN="${UV_BIN:-$(command -v uv || true)}"
if [[ -z "$UV_BIN" ]]; then
  echo "Error: 'uv' is required but not found on PATH." >&2
  echo "Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
  echo "Or see: https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: 'python3' is required for template rendering and .env bootstrap." >&2
  echo "Install on Ubuntu: sudo apt update && sudo apt install -y python3" >&2
  exit 1
fi
if ! python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "Error: Python 3.10+ is required for installer scripts (found: $(python3 --version 2>&1))." >&2
  echo "Note: The backend itself uses Python 3.12 managed automatically by 'uv'." >&2
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "Error: 'curl' is required for health checks and desktop launcher readiness probes." >&2
  echo "Install on Ubuntu: sudo apt update && sudo apt install -y curl" >&2
  exit 1
fi

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
    echo "Error: 'node' (20+) and 'npm' are required to build frontend/dist." >&2
    echo "Install Node.js LTS from https://nodejs.org/ or via nvm (https://github.com/nvm-sh/nvm)." >&2
    exit 1
  fi
  NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
  if [[ ! "$NODE_MAJOR" =~ ^[0-9]+$ ]] || (( NODE_MAJOR < 20 )); then
    echo "Error: Node.js 20 or newer is required to build frontend/dist (found: $(node -v 2>&1))." >&2
    echo "Upgrade Node.js from https://nodejs.org/ or via nvm." >&2
    exit 1
  fi
fi

if [[ -n "${SANKALPA_ENV_FILE+x}" && -z "${SANKALPA_ENV_FILE//[[:space:]]/}" ]]; then
  echo "Error: SANKALPA_ENV_FILE is set but empty." >&2
  exit 1
fi
ENV_FILE_RAW="${SANKALPA_ENV_FILE:-$BACKEND_DIR/.env}"
ENV_FILE="$(RAW_PATH="$ENV_FILE_RAW" python3 -c 'import os; from pathlib import Path; print(Path(os.environ["RAW_PATH"].strip()).expanduser().resolve())')"
ENV_EXAMPLE="$BACKEND_DIR/.env.example"

read_env_value() {
  local file="$1"
  local key="$2"
  [[ -f "$file" ]] || return 0
  ENV_READ_FILE="$file" ENV_READ_KEY="$key" python3 - <<'PY'
import os
from pathlib import Path

target = os.environ["ENV_READ_KEY"]
value = ""
for raw_line in Path(os.environ["ENV_READ_FILE"]).read_text(encoding="utf-8").splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    if line.startswith("export "):
        line = line[len("export "):].strip()
    key, val = line.split("=", 1)
    if key.strip() != target:
        continue
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        value = val[1:-1]
    else:
        if " #" in val:
            val = val.split(" #", 1)[0]
        elif "\t#" in val:
            val = val.split("\t#", 1)[0]
        value = val.strip()
print(value, end="")
PY
}

# Resolve and validate loopback APP_HOST and APP_PORT before first-run .env bootstrap
# so APP_PUBLIC_BASE_URL matches the actual configured endpoint.
if [[ -n "${SANKALPA_HOST:-}" ]]; then
  APP_HOST="$SANKALPA_HOST"
elif [[ -n "${APP_HOST:-}" ]]; then
  APP_HOST="$APP_HOST"
elif [[ -f "$ENV_FILE" ]]; then
  APP_HOST_VALUE="$(read_env_value "$ENV_FILE" "APP_HOST")"
  APP_HOST="${APP_HOST_VALUE:-127.0.0.1}"
else
  APP_HOST="127.0.0.1"
fi
if [[ "$APP_HOST" != "127.0.0.1" && "$APP_HOST" != "localhost" ]]; then
  echo "Error: Desktop installer requires loopback APP_HOST (127.0.0.1 or localhost), got '$APP_HOST'." >&2
  exit 1
fi

if [[ -n "${SANKALPA_PORT:-}" ]]; then
  APP_PORT="$SANKALPA_PORT"
elif [[ -n "${APP_PORT:-}" ]]; then
  APP_PORT="$APP_PORT"
elif [[ -f "$ENV_FILE" ]]; then
  APP_PORT_VALUE="$(read_env_value "$ENV_FILE" "APP_PORT")"
  APP_PORT="${APP_PORT_VALUE:-8000}"
else
  APP_PORT="8000"
fi
if [[ ! "$APP_PORT" =~ ^[0-9]+$ ]]; then
  echo "Error: APP_PORT in $ENV_FILE must be an integer between 1 and 65535, got '$APP_PORT'." >&2
  exit 1
fi
APP_PORT=$((10#$APP_PORT))
if (( APP_PORT < 1 || APP_PORT > 65535 )); then
  echo "Error: APP_PORT in $ENV_FILE must be an integer between 1 and 65535, got '$APP_PORT'." >&2
  exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
  if [[ ! -f "$ENV_EXAMPLE" ]]; then
    echo "Error: Missing $ENV_EXAMPLE; cannot bootstrap $ENV_FILE." >&2
    exit 1
  fi
  echo "First-run setup: creating $ENV_FILE with a generated JWT_SECRET_KEY (mode 0600)..."
  mkdir -p "$(dirname "$ENV_FILE")"
  (
    umask 077
    ENV_SRC="$ENV_EXAMPLE" ENV_DST="$ENV_FILE" ENV_APP_HOST="$APP_HOST" ENV_APP_PORT="$APP_PORT" python3 - <<'PY'
import os
import secrets
from pathlib import Path

src = Path(os.environ["ENV_SRC"]).read_text(encoding="utf-8")
app_host = os.environ["ENV_APP_HOST"]
app_port = os.environ["ENV_APP_PORT"]
secret = secrets.token_urlsafe(48)
lines = []
for line in src.splitlines():
    if line.startswith("JWT_SECRET_KEY="):
        lines.append(f"JWT_SECRET_KEY={secret}")
    elif line.startswith("APP_ENV="):
        lines.append("APP_ENV=production")
    elif line.startswith("APP_HOST="):
        lines.append(f"APP_HOST={app_host}")
    elif line.startswith("APP_PORT="):
        lines.append(f"APP_PORT={app_port}")
    elif line.startswith("SERVE_FRONTEND_DIST="):
        lines.append("SERVE_FRONTEND_DIST=true")
    elif line.startswith("APP_PUBLIC_BASE_URL="):
        lines.append(f"APP_PUBLIC_BASE_URL=http://{app_host}:{app_port}")
    else:
        lines.append(line)
dst = Path(os.environ["ENV_DST"])
dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
os.chmod(dst, 0o600)
PY
  )
else
  # Preserve existing .env untouched; only tighten permissions if looser than 0600.
  current_mode="$(stat -c '%a' "$ENV_FILE" 2>/dev/null || echo "")"
  if [[ -n "$current_mode" && "$current_mode" != "600" && "$current_mode" != "400" ]]; then
    chmod 600 "$ENV_FILE"
  fi
  existing_secret="$(read_env_value "$ENV_FILE" "JWT_SECRET_KEY")"
  if [[ -z "$existing_secret" || "${#existing_secret}" -lt 32 || "$existing_secret" == *"REPLACE_WITH"* ]]; then
    echo "Error: JWT_SECRET_KEY in $ENV_FILE is missing, too short (<32 chars), or still a placeholder." >&2
    echo "Generate a strong key with: python3 -c \"import secrets; print(secrets.token_urlsafe(48))\"" >&2
    exit 1
  fi
fi

if [[ "$SKIP_DEPS" -eq 0 ]]; then
  if [[ -f "$BACKEND_DIR/pyproject.toml" ]]; then
    echo "Syncing backend Python dependencies..."
    if [[ -f "$BACKEND_DIR/uv.lock" ]]; then
      (cd "$BACKEND_DIR" && "$UV_BIN" sync --frozen)
    else
      (cd "$BACKEND_DIR" && "$UV_BIN" sync)
    fi
  elif [[ "$SKIP_BUILD" -eq 0 || "$SKIP_SYSTEMD" -eq 0 ]]; then
    echo "Error: Missing $BACKEND_DIR/pyproject.toml; cannot sync backend dependencies." >&2
    exit 1
  fi
  if [[ "$SKIP_BUILD" -eq 0 ]]; then
    LOCK_STAMP="$FRONTEND_DIR/node_modules/.sankalpa-lockhash"
    CURRENT_LOCK_HASH="$(FRONTEND_HASH_DIR="$FRONTEND_DIR" python3 - <<'PY'
import hashlib, os
from pathlib import Path
root = Path(os.environ["FRONTEND_HASH_DIR"])
h = hashlib.sha256()
for name in ("package.json", "package-lock.json"):
    p = root / name
    if p.is_file():
        h.update(name.encode("utf-8"))
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
print(h.hexdigest(), end="")
PY
)"
    RECORDED_LOCK_HASH=""
    if [[ -f "$LOCK_STAMP" ]]; then
      RECORDED_LOCK_HASH="$(cat "$LOCK_STAMP" 2>/dev/null || true)"
    fi
    if [[ ! -d "$FRONTEND_DIR/node_modules" || "$RECORDED_LOCK_HASH" != "$CURRENT_LOCK_HASH" ]]; then
      echo "Installing frontend dependencies (lockfile-aware)..."
      if [[ -f "$FRONTEND_DIR/package-lock.json" ]]; then
        (cd "$FRONTEND_DIR" && npm ci)
      else
        echo "Warning: frontend/package-lock.json not found; falling back to npm install." >&2
        (cd "$FRONTEND_DIR" && npm install)
      fi
      mkdir -p "$FRONTEND_DIR/node_modules"
      printf '%s' "$CURRENT_LOCK_HASH" > "$LOCK_STAMP"
    fi
  fi
fi

if [[ "$BACKUP_BEFORE_UPGRADE" -eq 1 ]]; then
  RESOLVED_DB_PATH="$(
    cd "$BACKEND_DIR" && SANKALPA_ENV_FILE="$ENV_FILE" "$UV_BIN" run python -c '
from app.core.config import Settings
from app.core.database import resolve_sqlite_file_path
p = resolve_sqlite_file_path(Settings().database_url)
print(p if p is not None else "", end="")
'
  )"
  if [[ -n "$RESOLVED_DB_PATH" && -f "$RESOLVED_DB_PATH" ]]; then
    echo "Creating pre-upgrade online SQLite backup for $RESOLVED_DB_PATH ..."
    (cd "$BACKEND_DIR" && SANKALPA_ENV_FILE="$ENV_FILE" "$UV_BIN" run python -m app.cli.backup --no-prune --trigger manual)
  fi
fi

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  echo "Building frontend production bundle..."
  (cd "$FRONTEND_DIR" && npm run build)
fi

if [[ ! -f "$FRONTEND_DIR/dist/index.html" && "$SKIP_BUILD" -eq 0 ]]; then
  echo "Error: frontend/dist/index.html was not produced." >&2
  exit 1
fi

CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
SYSTEMD_USER_DIR="$CONFIG_HOME/systemd/user"
APPS_DIR="$DATA_HOME/applications"
ICON_DIR="$DATA_HOME/icons/hicolor/scalable/apps"

mkdir -p "$SYSTEMD_USER_DIR" "$APPS_DIR" "$ICON_DIR"

render_template() {
  local src="$1"
  local dst="$2"
  TPL_SRC="$src" TPL_DST="$dst" TPL_ROOT="$ROOT_DIR" TPL_UV="$UV_BIN" TPL_ENV_FILE="$ENV_FILE" TPL_HOST="$APP_HOST" TPL_PORT="$APP_PORT" python3 - <<'PY'
import os
from pathlib import Path

src = Path(os.environ["TPL_SRC"]).read_text(encoding="utf-8")
root = os.environ["TPL_ROOT"]
uv_bin = os.environ["TPL_UV"]
env_file = os.environ["TPL_ENV_FILE"]
app_host = os.environ["TPL_HOST"]
app_port = os.environ["TPL_PORT"]

def esc_systemd_path(val: str) -> str:
    return val.replace("%", "%%")

def esc_systemd_arg(val: str) -> str:
    return val.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")

def esc_desktop_arg(val: str) -> str:
    return (
        val.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("$", "\\$")
        .replace("`", "\\`")
        .replace("%", "%%")
    )

replacements = {
    "@REPO_ROOT_SYSTEMD_PATH@": esc_systemd_path(root),
    "@REPO_ROOT_SYSTEMD_ARG@": esc_systemd_arg(root),
    "@ENV_FILE_SYSTEMD_PATH@": esc_systemd_path(env_file),
    "@ENV_FILE_SYSTEMD_ARG@": esc_systemd_arg(env_file),
    "@ENV_FILE_DESKTOP_ARG@": esc_desktop_arg(env_file),
    "@UV_BIN_SYSTEMD_ARG@": esc_systemd_arg(uv_bin),
    "@REPO_ROOT_DESKTOP_ARG@": esc_desktop_arg(root),
    "@APP_HOST@": app_host,
    "@APP_PORT@": app_port,
    "@REPO_ROOT@": root,
    "@UV_BIN@": uv_bin,
}
out = src
for token, value in replacements.items():
    out = out.replace(token, value)

Path(os.environ["TPL_DST"]).write_text(out, encoding="utf-8")
PY
}

render_template "$PACKAGING_DIR/sankalpa.service.in" "$SYSTEMD_USER_DIR/sankalpa.service"
render_template "$PACKAGING_DIR/sankalpa-backup.service.in" "$SYSTEMD_USER_DIR/sankalpa-backup.service"
cp "$PACKAGING_DIR/sankalpa-backup.timer" "$SYSTEMD_USER_DIR/sankalpa-backup.timer"
render_template "$PACKAGING_DIR/sankalpa.desktop.in" "$APPS_DIR/sankalpa.desktop"
chmod 644 "$SYSTEMD_USER_DIR/sankalpa.service" "$SYSTEMD_USER_DIR/sankalpa-backup.service" "$SYSTEMD_USER_DIR/sankalpa-backup.timer" "$APPS_DIR/sankalpa.desktop"
cp "$FRONTEND_DIR/public/favicon.svg" "$ICON_DIR/sankalpa.svg"
chmod 644 "$ICON_DIR/sankalpa.svg"
chmod +x "$ROOT_DIR/scripts/"*.sh

if [[ "$SKIP_SYSTEMD" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
  systemctl --user daemon-reload
  systemctl --user enable sankalpa.service
  # Always restart so upgrades apply ExecStartPre migrations and load updated code.
  systemctl --user restart sankalpa.service
  if [[ "$WITH_BACKUP_TIMER" -eq 1 ]]; then
    systemctl --user enable --now sankalpa-backup.timer
  fi
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q "$DATA_HOME/icons/hicolor" 2>/dev/null || true
fi
if command -v xdg-desktop-menu >/dev/null 2>&1; then
  xdg-desktop-menu forceupdate 2>/dev/null || true
fi

if [[ "$SKIP_SYSTEMD" -eq 0 ]]; then
  echo "Verifying SANKALPA backend health at http://${APP_HOST}:${APP_PORT}/api/v1/health ..."
  ok=0
  for _ in $(seq 1 50); do
    if curl -fsS --max-time 1 "http://${APP_HOST}:${APP_PORT}/api/v1/health" >/dev/null 2>&1; then
      ok=1
      break
    fi
    sleep 0.2
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "Error: Backend health check did not respond within 10s." >&2
    echo "Troubleshoot: journalctl --user -u sankalpa.service -n 50 --no-pager" >&2
    exit 1
  fi
fi

echo "SANKALPA desktop integration installed successfully."
echo "  URL:          http://${APP_HOST}:${APP_PORT}"
echo "  Env file:     $ENV_FILE"
echo "  Service unit: $SYSTEMD_USER_DIR/sankalpa.service"
echo "  Backup timer: $SYSTEMD_USER_DIR/sankalpa-backup.timer (enabled: $WITH_BACKUP_TIMER)"
echo "  Desktop icon: $APPS_DIR/sankalpa.desktop"
echo "  Status check: $ROOT_DIR/scripts/sankalpa-desktop.sh --status"
