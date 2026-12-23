#!/usr/bin/env bash
set -euo pipefail

SKIP_SYSTEMD=0
for arg in "$@"; do
  case "$arg" in
    --skip-systemd) SKIP_SYSTEMD=1 ;;
    --help|-h)
      echo "Usage: $0 [--skip-systemd]"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
SYSTEMD_USER_DIR="$CONFIG_HOME/systemd/user"
APPS_DIR="$DATA_HOME/applications"
ICON_PATH="$DATA_HOME/icons/hicolor/scalable/apps/sankalpa.svg"

if [[ "$SKIP_SYSTEMD" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
  systemctl --user disable --now sankalpa-backup.timer 2>/dev/null || true
  systemctl --user disable --now sankalpa.service 2>/dev/null || true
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
echo "Preserved user data (NOT deleted):"
echo "  - backend/data/sankalpa.db"
echo "  - backend/data/backups/"
echo "  - backend/.env"
echo "  - $DATA_HOME/sankalpa/chrome-profile"
