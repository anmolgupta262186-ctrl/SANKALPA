#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIST="${SANKALPA_FRONTEND_DIST:-$ROOT_DIR/frontend/dist}"
HOST="${SANKALPA_HOST:-127.0.0.1}"
PORT="${SANKALPA_PORT:-8000}"
BASE_URL="http://${HOST}:${PORT}"
HEALTH_URL="${BASE_URL}/api/v1/health"

STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/sankalpa"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/sankalpa"
PID_FILE="$STATE_DIR/backend.pid"
LOG_FILE="$STATE_DIR/backend.log"
CHROME_PROFILE="$DATA_DIR/chrome-profile"
UNIT_NAME="sankalpa.service"

notify_user() {
  local urgency="$1"
  local title="$2"
  local body="$3"
  if [[ "${SANKALPA_DRY_RUN:-0}" == "1" ]]; then
    echo "[notify:$urgency] $title: $body" >&2
    return 0
  fi
  if command -v notify-send >/dev/null 2>&1; then
    notify-send -u "$urgency" "$title" "$body" || true
  else
    echo "[$title] $body" >&2
  fi
}

check_health() {
  local payload
  if ! payload="$(curl -fsS --max-time 1 "$HEALTH_URL" 2>/dev/null)"; then
    return 1
  fi
  if [[ "$payload" == *'"status":"ok"'* && "$payload" == *'"db":"ok"'* && "$payload" == *'"schema_revision"'* ]]; then
    return 0
  fi
  return 2
}

has_systemd_unit() {
  if [[ "${SANKALPA_NO_SYSTEMD:-0}" == "1" ]]; then
    return 1
  fi
  if ! command -v systemctl >/dev/null 2>&1; then
    return 1
  fi
  systemctl --user list-unit-files "$UNIT_NAME" 2>/dev/null | grep -q "^${UNIT_NAME}"
}

stop_backend() {
  local stopped=0
  if has_systemd_unit; then
    if systemctl --user is-active --quiet "$UNIT_NAME" 2>/dev/null; then
      systemctl --user stop "$UNIT_NAME"
      echo "Stopped systemd unit $UNIT_NAME."
      stopped=1
    fi
  fi

  if [[ -f "$PID_FILE" ]]; then
    local pid
    pid="$(tr -d '[:space:]' < "$PID_FILE" || true)"
    if [[ -n "$pid" && "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
      pkill -TERM -P "$pid" 2>/dev/null || true
      kill -TERM "$pid" 2>/dev/null || true
      for _ in $(seq 1 25); do
        if ! kill -0 "$pid" 2>/dev/null; then
          break
        fi
        sleep 0.1
      done
      if kill -0 "$pid" 2>/dev/null; then
        pkill -KILL -P "$pid" 2>/dev/null || true
        kill -KILL "$pid" 2>/dev/null || true
      fi
      echo "Stopped fallback backend process (PID $pid)."
      stopped=1
    fi
    rm -f "$PID_FILE"
  fi

  if [[ "$stopped" -eq 0 ]]; then
    echo "SANKALPA backend is not running."
  fi
}

start_fallback_backend() {
  mkdir -p "$STATE_DIR"
  chmod 700 "$STATE_DIR"
  touch "$LOG_FILE"
  chmod 600 "$LOG_FILE"

  local uv_bin="${UV_BIN:-$(command -v uv || true)}"
  if [[ -z "$uv_bin" ]]; then
    notify_user critical "SANKALPA" "uv was not found on PATH; cannot start fallback backend."
    exit 1
  fi

  (
    cd "$BACKEND_DIR"
    export SERVE_FRONTEND_DIST=true
    export FRONTEND_DIST_DIR="$FRONTEND_DIST"
    export APP_HOST="$HOST"
    export APP_PORT="$PORT"
    if [[ -x "$BACKEND_DIR/.venv/bin/uvicorn" ]]; then
      nohup "$BACKEND_DIR/.venv/bin/uvicorn" app.main:create_app --factory \
        --host "$HOST" --port "$PORT" --workers 1 >>"$LOG_FILE" 2>&1 </dev/null &
    else
      nohup "$uv_bin" run uvicorn app.main:create_app --factory \
        --host "$HOST" --port "$PORT" --workers 1 >>"$LOG_FILE" 2>&1 </dev/null &
    fi
    echo $! > "$PID_FILE"
  )
}

launch_browser() {
  mkdir -p "$CHROME_PROFILE"
  chmod 700 "$CHROME_PROFILE"

  local browser_cmd=()
  if [[ -n "${SANKALPA_BROWSER_BIN:-}" ]]; then
    browser_cmd=("$SANKALPA_BROWSER_BIN" "--app=$BASE_URL" "--class=sankalpa-app" "--user-data-dir=$CHROME_PROFILE")
  elif command -v google-chrome >/dev/null 2>&1 && [[ "${SANKALPA_FORCE_FALLBACK:-}" != "chromium" && "${SANKALPA_FORCE_FALLBACK:-}" != "xdg-open" ]]; then
    browser_cmd=("google-chrome" "--app=$BASE_URL" "--class=sankalpa-app" "--user-data-dir=$CHROME_PROFILE")
  elif { command -v chromium >/dev/null 2>&1 || command -v chromium-browser >/dev/null 2>&1; } && [[ "${SANKALPA_FORCE_FALLBACK:-}" != "xdg-open" ]]; then
    local bin
    bin="$(command -v chromium || command -v chromium-browser)"
    browser_cmd=("$bin" "--app=$BASE_URL" "--class=sankalpa-app" "--user-data-dir=$CHROME_PROFILE")
  elif command -v xdg-open >/dev/null 2>&1; then
    notify_user normal "SANKALPA" "App-window mode unavailable; opening in default browser."
    browser_cmd=("xdg-open" "$BASE_URL")
  else
    notify_user critical "SANKALPA" "No supported browser (google-chrome, chromium, xdg-open) found."
    exit 1
  fi

  if [[ "${SANKALPA_DRY_RUN:-0}" == "1" ]]; then
    echo "DRY_RUN_LAUNCH: ${browser_cmd[*]}"
    return 0
  fi

  nohup "${browser_cmd[@]}" >/dev/null 2>&1 </dev/null &
}

case "${1:-}" in
  --stop)
    stop_backend
    exit 0
    ;;
  --help|-h)
    echo "Usage: $0 [--stop]"
    exit 0
    ;;
  "")
    ;;
  *)
    echo "Unknown argument: $1" >&2
    exit 2
    ;;
esac

if check_health; then
  launch_browser
  exit 0
else
  rc=$?
  if [[ "$rc" -eq 2 ]]; then
    notify_user critical "SANKALPA" "Port $PORT on $HOST is already in use by another service."
    exit 1
  fi
fi

# Start backend via systemd --user or fallback detached uvicorn
if has_systemd_unit; then
  systemctl --user start "$UNIT_NAME"
else
  start_fallback_backend
fi

# Poll readiness up to 10s (50 x 200ms)
ready=0
for _ in $(seq 1 50); do
  if check_health; then
    ready=1
    break
  else
    rc=$?
    if [[ "$rc" -eq 2 ]]; then
      notify_user critical "SANKALPA" "Port $PORT on $HOST responded with a non-SANKALPA payload."
      exit 1
    fi
  fi
  sleep 0.2
done

if [[ "$ready" -ne 1 ]]; then
  notify_user critical "SANKALPA" "Backend failed to become healthy within 10s. Check: journalctl --user -u sankalpa.service"
  exit 1
fi

launch_browser
