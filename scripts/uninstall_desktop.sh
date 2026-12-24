#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKIP_SYSTEMD=0
PURGE_DATA=0
CONFIRM_PURGE=0

for arg in "$@"; do
  case "$arg" in
    --skip-systemd) SKIP_SYSTEMD=1 ;;
    --purge-data) PURGE_DATA=1 ;;
    --confirm-purge-all-user-data) CONFIRM_PURGE=1 ;;
    --help|-h)
      cat <<EOF
Usage: $0 [--skip-systemd] [--purge-data --confirm-purge-all-user-data]

By default, preserves backend/data/sankalpa.db, backend/data/backups/,
backend/.env, and browser profile data.
Destructive data removal requires BOTH --purge-data and --confirm-purge-all-user-data.
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

if [[ "$PURGE_DATA" -eq 1 && "$CONFIRM_PURGE" -ne 1 ]]; then
  echo "Error: Refusing to delete user data without --confirm-purge-all-user-data." >&2
  echo "No files were modified." >&2
  exit 2
fi

CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
STATE_HOME="${XDG_STATE_HOME:-$HOME/.local/state}"
SYSTEMD_USER_DIR="$CONFIG_HOME/systemd/user"
APPS_DIR="$DATA_HOME/applications"
ICON_PATH="$DATA_HOME/icons/hicolor/scalable/apps/sankalpa.svg"
DATA_ROOT="${SANKALPA_DATA_ROOT:-$ROOT_DIR/backend}"
STATE_DIR="$STATE_HOME/sankalpa"

EXPLICIT_ENV_FILE=""
if [[ -n "${SANKALPA_ENV_FILE+x}" && -n "${SANKALPA_ENV_FILE//[[:space:]]/}" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    EXPLICIT_ENV_FILE="$(RAW_PATH="$SANKALPA_ENV_FILE" python3 -c 'import os; from pathlib import Path; print(Path(os.environ["RAW_PATH"].strip()).expanduser().resolve())')"
  else
    EXPLICIT_ENV_FILE="$SANKALPA_ENV_FILE"
  fi
fi

if [[ "$SKIP_SYSTEMD" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
  systemctl --user disable --now sankalpa-backup.timer 2>/dev/null || true
  systemctl --user disable --now sankalpa.service 2>/dev/null || true
fi

if [[ -x "$ROOT_DIR/scripts/sankalpa-desktop.sh" ]]; then
  SANKALPA_NO_SYSTEMD=1 "$ROOT_DIR/scripts/sankalpa-desktop.sh" --stop >/dev/null 2>&1 || true
fi

rm -f \
  "$SYSTEMD_USER_DIR/sankalpa-backup.timer" \
  "$SYSTEMD_USER_DIR/sankalpa-backup.service" \
  "$SYSTEMD_USER_DIR/sankalpa.service" \
  "$APPS_DIR/sankalpa.desktop" \
  "$ICON_PATH"

if [[ "$SKIP_SYSTEMD" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
  systemctl --user daemon-reload 2>/dev/null || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q "$DATA_HOME/icons/hicolor" 2>/dev/null || true
fi
if command -v xdg-desktop-menu >/dev/null 2>&1; then
  xdg-desktop-menu forceupdate 2>/dev/null || true
fi

echo "SANKALPA desktop units, launcher, and icon removed."

if [[ "$PURGE_DATA" -eq 1 && "$CONFIRM_PURGE" -eq 1 ]]; then
  rm -rf "$DATA_ROOT/data" "$DATA_ROOT/.env" "$DATA_HOME/sankalpa" "$STATE_DIR"
  echo "Purged user data under $DATA_ROOT, $DATA_HOME/sankalpa, and $STATE_DIR as explicitly confirmed."
  if [[ -n "$EXPLICIT_ENV_FILE" && "$EXPLICIT_ENV_FILE" != "$DATA_ROOT/.env" ]]; then
    if [[ -f "$EXPLICIT_ENV_FILE" ]]; then
      rm -f "$EXPLICIT_ENV_FILE"
      echo "Purged explicit SANKALPA_ENV_FILE: $EXPLICIT_ENV_FILE"
    else
      echo "Note: Explicit SANKALPA_ENV_FILE was not found (nothing to remove): $EXPLICIT_ENV_FILE"
    fi
  fi
else
  echo "Preserved user data (NOT deleted):"
  echo "  - $DATA_ROOT/data/sankalpa.db"
  echo "  - $DATA_ROOT/data/backups/"
  echo "  - $DATA_ROOT/.env"
  if [[ -n "$EXPLICIT_ENV_FILE" && "$EXPLICIT_ENV_FILE" != "$DATA_ROOT/.env" ]]; then
    echo "  - $EXPLICIT_ENV_FILE (explicit SANKALPA_ENV_FILE)"
  fi
  echo "  - $DATA_HOME/sankalpa/chrome-profile"
  echo "  - $STATE_DIR/"
fi
