#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
PACKAGING_DIR="$ROOT_DIR/packaging/linux"

WITH_BACKUP_TIMER=0
SKIP_BUILD=0
SKIP_SYSTEMD=0

for arg in "$@"; do
  case "$arg" in
    --with-backup-timer) WITH_BACKUP_TIMER=1 ;;
    --skip-build) SKIP_BUILD=1 ;;
    --skip-systemd) SKIP_SYSTEMD=1 ;;
    --help|-h)
      echo "Usage: $0 [--with-backup-timer] [--skip-build] [--skip-systemd]"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

UV_BIN="${UV_BIN:-$(command -v uv || true)}"
if [[ -z "$UV_BIN" ]]; then
  echo "Error: 'uv' is required but not found on PATH." >&2
  exit 1
fi

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
    echo "Error: node and npm are required to build frontend/dist." >&2
    exit 1
  fi
fi

ENV_FILE="${SANKALPA_ENV_FILE:-$BACKEND_DIR/.env}"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Error: Missing $ENV_FILE. Copy backend/.env.example to backend/.env first." >&2
  exit 1
fi

# Enforce loopback-only APP_HOST for desktop installation
APP_HOST_VALUE="$(grep -E '^[[:space:]]*APP_HOST=' "$ENV_FILE" | tail -n1 | cut -d'=' -f2- | tr -d "[:space:]\"'" || true)"
if [[ -n "$APP_HOST_VALUE" && "$APP_HOST_VALUE" != "127.0.0.1" && "$APP_HOST_VALUE" != "localhost" ]]; then
  echo "Error: Desktop installer requires loopback APP_HOST (127.0.0.1 or localhost), got '$APP_HOST_VALUE'." >&2
  exit 1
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
  TPL_SRC="$src" TPL_DST="$dst" TPL_ROOT="$ROOT_DIR" TPL_UV="$UV_BIN" python3 - <<'PY'
import os
from pathlib import Path

src = Path(os.environ["TPL_SRC"]).read_text(encoding="utf-8")
root = os.environ["TPL_ROOT"]
uv_bin = os.environ["TPL_UV"]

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
    "@UV_BIN_SYSTEMD_ARG@": esc_systemd_arg(uv_bin),
    "@REPO_ROOT_DESKTOP_ARG@": esc_desktop_arg(root),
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
chmod +x "$ROOT_DIR/scripts/sankalpa-desktop.sh"

if [[ "$SKIP_SYSTEMD" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
  systemctl --user daemon-reload
  systemctl --user enable --now sankalpa.service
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
  echo "Verifying SANKALPA backend health..."
  ok=0
  for _ in $(seq 1 50); do
    if curl -fsS --max-time 1 "http://127.0.0.1:8000/api/v1/health" >/dev/null 2>&1; then
      ok=1
      break
    fi
    sleep 0.2
  done
  if [[ "$ok" -ne 1 ]]; then
    echo "Warning: Backend health check did not respond within 10s. Check: journalctl --user -u sankalpa.service" >&2
    exit 1
  fi
fi

echo "SANKALPA desktop integration installed successfully."
echo "  Service unit: $SYSTEMD_USER_DIR/sankalpa.service"
echo "  Backup timer: $SYSTEMD_USER_DIR/sankalpa-backup.timer (enabled: $WITH_BACKUP_TIMER)"
echo "  Desktop icon: $APPS_DIR/sankalpa.desktop"
