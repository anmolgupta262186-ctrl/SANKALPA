#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
ENV_FILE_EXPLICIT=0
if [[ -n "${SANKALPA_ENV_FILE+x}" ]]; then
  if [[ -z "${SANKALPA_ENV_FILE//[[:space:]]/}" ]]; then
    echo "Error: SANKALPA_ENV_FILE is set but empty." >&2
    exit 1
  fi
  ENV_FILE_EXPLICIT=1
fi
ENV_FILE_RAW="${SANKALPA_ENV_FILE:-$BACKEND_DIR/.env}"
ENV_FILE="$(RAW_PATH="$ENV_FILE_RAW" python3 -c 'import os; from pathlib import Path; print(Path(os.environ["RAW_PATH"].strip()).expanduser().resolve())')"
if [[ "$ENV_FILE_EXPLICIT" -eq 1 && ! -f "$ENV_FILE" ]]; then
  echo "Error: SANKALPA_ENV_FILE does not exist or is not a regular file: $ENV_FILE" >&2
  exit 1
fi
FRONTEND_DIST="${SANKALPA_FRONTEND_DIST:-$ROOT_DIR/frontend/dist}"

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

if [[ -n "${SANKALPA_HOST:-}" ]]; then
  HOST="$SANKALPA_HOST"
elif [[ -n "${APP_HOST:-}" ]]; then
  HOST="$APP_HOST"
else
  HOST="$(read_env_value "$ENV_FILE" "APP_HOST")"
  HOST="${HOST:-127.0.0.1}"
fi

if [[ -n "${SANKALPA_PORT:-}" ]]; then
  PORT="$SANKALPA_PORT"
elif [[ -n "${APP_PORT:-}" ]]; then
  PORT="$APP_PORT"
else
  PORT="$(read_env_value "$ENV_FILE" "APP_PORT")"
  PORT="${PORT:-8000}"
fi

if [[ "$HOST" != "127.0.0.1" && "$HOST" != "localhost" ]]; then
  echo "Error: APP_HOST/SANKALPA_HOST must be a loopback address (127.0.0.1 or localhost), got '$HOST'." >&2
  exit 1
fi
if [[ ! "$PORT" =~ ^[0-9]+$ ]]; then
  echo "Error: APP_PORT/SANKALPA_PORT must be an integer between 1 and 65535, got '$PORT'." >&2
  exit 1
fi
PORT=$((10#$PORT))
if (( PORT < 1 || PORT > 65535 )); then
  echo "Error: APP_PORT/SANKALPA_PORT must be an integer between 1 and 65535, got '$PORT'." >&2
  exit 1
fi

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

fetch_health() {
  local raw curl_rc http_code payload
  set +e
  raw="$(curl -sS --max-time 1 -w $'\n%{http_code}' "$HEALTH_URL" 2>/dev/null)"
  curl_rc=$?
  set -e

  if [[ "$curl_rc" -eq 0 ]]; then
    http_code="${raw##*$'\n'}"
    payload="${raw%$'\n'*}"
    if [[ "$http_code" == "200" && "$payload" == *'"status":"ok"'* && "$payload" == *'"db":"ok"'* && "$payload" == *'"schema_revision"'* ]]; then
      printf '%s\n' "$payload"
      return 0
    fi
    return 2
  fi

  # CURLE_COULDNT_CONNECT (7) indicates nothing is listening on the port.
  if [[ "$curl_rc" -eq 7 ]]; then
    return 1
  fi

  # For non-HTTP TCP replies/timeouts, probe raw TCP connectivity to detect occupied ports.
  if timeout 0.5 bash -c "exec 3<>/dev/tcp/${HOST}/${PORT}" >/dev/null 2>&1; then
    return 2
  fi
  return 1
}

check_health() {
  fetch_health >/dev/null
}

get_proc_starttime() {
  local pid="$1"
  if [[ ! -r "/proc/${pid}/stat" ]]; then
    return 1
  fi
  awk '{n=split($0,a,") "); split(a[n],b," "); print b[20]}' "/proc/${pid}/stat" 2>/dev/null
}

is_verified_sankalpa_pid() {
  local pid="$1"
  local expected_start="${2:-}"

  if [[ -z "$pid" || ! "$pid" =~ ^[0-9]+$ || ! -d "/proc/${pid}" ]]; then
    return 1
  fi

  local proc_uid my_uid
  proc_uid="$(stat -c '%u' "/proc/${pid}" 2>/dev/null || true)"
  my_uid="$(id -u)"
  if [[ -z "$proc_uid" || "$proc_uid" != "$my_uid" ]]; then
    return 1
  fi

  if [[ -n "$expected_start" ]]; then
    local actual_start
    actual_start="$(get_proc_starttime "$pid" || true)"
    if [[ -z "$actual_start" || "$actual_start" != "$expected_start" ]]; then
      return 1
    fi
  fi

  if [[ ! -r "/proc/${pid}/cmdline" ]]; then
    return 1
  fi
  local cmdline
  cmdline="$(tr '\0' ' ' < "/proc/${pid}/cmdline" 2>/dev/null || true)"
  if [[ "$cmdline" != *"uvicorn"* || "$cmdline" != *"app.main:create_app"* ]]; then
    return 1
  fi

  local proc_cwd expected_cwd
  proc_cwd="$(readlink -f "/proc/${pid}/cwd" 2>/dev/null || true)"
  expected_cwd="$(readlink -f "$BACKEND_DIR" 2>/dev/null || true)"
  if [[ -z "$proc_cwd" || -z "$expected_cwd" || "$proc_cwd" != "$expected_cwd" ]]; then
    return 1
  fi

  return 0
}

has_systemd_unit() {
  if [[ "${SANKALPA_NO_SYSTEMD:-0}" == "1" ]]; then
    return 1
  fi
  if ! command -v systemctl >/dev/null 2>&1; then
    return 1
  fi
  if ! systemctl --user list-unit-files "$UNIT_NAME" 2>/dev/null | grep -q "^${UNIT_NAME}"; then
    return 1
  fi
  if [[ "$ENV_FILE_EXPLICIT" -eq 1 ]]; then
    local unit_file=""
    unit_file="$(systemctl --user show -p FragmentPath --value "$UNIT_NAME" 2>/dev/null || true)"
    if [[ -z "$unit_file" || ! -f "$unit_file" ]]; then
      return 1
    fi
    local env_match=""
    env_match="$(UNIT_FILE="$unit_file" EXPECTED_ENV="$ENV_FILE" python3 - <<'PY'
import os
import shlex
from pathlib import Path

text = Path(os.environ["UNIT_FILE"]).read_text(encoding="utf-8")
expected = str(Path(os.environ["EXPECTED_ENV"]).expanduser().resolve())
discovered: set[str] = set()

def unescape_systemd(val: str) -> str:
    return val.replace("%%", "%")

def parse_tokens(raw_val: str) -> list[str]:
    try:
        return shlex.split(raw_val)
    except ValueError:
        return raw_val.split()

for raw in text.splitlines():
    stripped = raw.strip()
    if stripped.startswith("EnvironmentFile="):
        val = stripped[len("EnvironmentFile="):].strip().lstrip("-")
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        val = unescape_systemd(val).strip()
        if val:
            discovered.add(str(Path(val).expanduser().resolve()))
    elif stripped.startswith(("Environment=", "ExecStartPre=", "ExecStart=")):
        _, val = stripped.split("=", 1)
        for token in parse_tokens(val.strip()):
            if token.startswith("SANKALPA_ENV_FILE="):
                env_val = unescape_systemd(token[len("SANKALPA_ENV_FILE="):]).strip()
                if env_val:
                    discovered.add(str(Path(env_val).expanduser().resolve()))

if discovered == {expected}:
    print("ok", end="")
PY
)"
    if [[ "$env_match" != "ok" ]]; then
      return 1
    fi
  fi
  return 0
}

show_status() {
  local mode="none"
  local unit_state="not installed"
  if has_systemd_unit; then
    mode="systemd"
    unit_state="$(systemctl --user is-active "$UNIT_NAME" 2>/dev/null || true)"
  elif [[ -f "$PID_FILE" ]]; then
    local pid="" expected_start=""
    read -r pid expected_start _ < "$PID_FILE" || true
    if is_verified_sankalpa_pid "$pid" "$expected_start"; then
      mode="fallback (PID $pid)"
    else
      mode="stale PID file"
    fi
  fi

  echo "SANKALPA URL:     $BASE_URL"
  echo "Service mode:     $mode"
  if [[ "$mode" == "systemd" ]]; then
    echo "systemd status:   ${unit_state:-unknown}"
  fi

  local payload=""
  if payload="$(fetch_health)"; then
    if command -v python3 >/dev/null 2>&1; then
      HEALTH_JSON="$payload" python3 - <<'PY'
import json, os
data = json.loads(os.environ["HEALTH_JSON"])
print(f"Health:           {data.get('status')} (db: {data.get('db')})")
print(f"App version:      {data.get('app_version')}")
print(f"Schema revision:  {data.get('schema_revision')}")
PY
    else
      echo "Health:           ok ($payload)"
    fi
    return 0
  else
    local rc=$?
    if [[ "$rc" -eq 2 ]]; then
      echo "Health:           port $PORT occupied by a non-SANKALPA service"
    else
      echo "Health:           stopped / unreachable"
    fi
    return 1
  fi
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
    local pid="" expected_start=""
    read -r pid expected_start _ < "$PID_FILE" || true
    if [[ -n "$pid" && "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
      if ! is_verified_sankalpa_pid "$pid" "$expected_start"; then
        echo "Error: Refusing to terminate PID $pid: process identity does not match SANKALPA backend (reused or unrelated PID)." >&2
        rm -f "$PID_FILE"
        exit 1
      fi
      pkill -TERM -P "$pid" 2>/dev/null || true
      kill -TERM "$pid" 2>/dev/null || true
      for _ in $(seq 1 25); do
        if ! kill -0 "$pid" 2>/dev/null; then
          break
        fi
        sleep 0.1
      done
      if kill -0 "$pid" 2>/dev/null; then
        if is_verified_sankalpa_pid "$pid" "$expected_start"; then
          pkill -KILL -P "$pid" 2>/dev/null || true
          kill -KILL "$pid" 2>/dev/null || true
        fi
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

run_with_desktop_env() {
  /usr/bin/env \
    "SANKALPA_ENV_FILE=$ENV_FILE" \
    APP_ENV=production \
    SERVE_FRONTEND_DIST=true \
    "FRONTEND_DIST_DIR=$FRONTEND_DIST" \
    "APP_HOST=$HOST" \
    "APP_PORT=$PORT" \
    "$@"
}

start_fallback_backend() {
  if [[ ! -f "$ENV_FILE" ]]; then
    notify_user critical "SANKALPA" "Missing $ENV_FILE. Run scripts/install_desktop.sh first."
    exit 1
  fi
  if [[ ! -f "$FRONTEND_DIST/index.html" ]]; then
    notify_user critical "SANKALPA" "Missing $FRONTEND_DIST/index.html. Run 'cd frontend && npm run build' or scripts/install_desktop.sh."
    exit 1
  fi

  mkdir -p "$STATE_DIR"
  chmod 700 "$STATE_DIR"
  touch "$LOG_FILE"
  chmod 600 "$LOG_FILE"

  local uv_bin="${UV_BIN:-$(command -v uv || true)}"
  if [[ -z "$uv_bin" ]]; then
    notify_user critical "SANKALPA" "uv was not found on PATH; cannot start fallback backend."
    exit 1
  fi

  if [[ "${SANKALPA_SKIP_MIGRATE:-0}" != "1" ]]; then
    (
      cd "$BACKEND_DIR"
      run_with_desktop_env "$uv_bin" run alembic upgrade head >>"$LOG_FILE" 2>&1
    ) || {
      notify_user critical "SANKALPA" "Database migration failed. Check $LOG_FILE."
      exit 1
    }
  fi

  local -a uvicorn_cmd
  if [[ -x "$BACKEND_DIR/.venv/bin/uvicorn" ]]; then
    uvicorn_cmd=("$BACKEND_DIR/.venv/bin/uvicorn")
  else
    uvicorn_cmd=("$uv_bin" run uvicorn)
  fi

  (
    umask 077
    cd "$BACKEND_DIR"
    nohup /usr/bin/env \
      "SANKALPA_ENV_FILE=$ENV_FILE" \
      APP_ENV=production \
      SERVE_FRONTEND_DIST=true \
      "FRONTEND_DIST_DIR=$FRONTEND_DIST" \
      "APP_HOST=$HOST" \
      "APP_PORT=$PORT" \
      "${uvicorn_cmd[@]}" app.main:create_app --factory \
      --host "$HOST" --port "$PORT" --workers 1 >>"$LOG_FILE" 2>&1 </dev/null &
    local child_pid=$!
    local child_start=""
    child_start="$(get_proc_starttime "$child_pid" || true)"
    printf '%s %s\n' "$child_pid" "$child_start" > "$PID_FILE"
    chmod 600 "$PID_FILE"
  )
}

wait_for_health() {
  local ready=0
  for _ in $(seq 1 50); do
    if check_health; then
      ready=1
      break
    else
      local rc=$?
      if [[ "$rc" -eq 2 ]]; then
        notify_user critical "SANKALPA" "Port $PORT on $HOST responded with a non-SANKALPA payload. Inspect with: ss -tlnp | grep :$PORT"
        exit 1
      fi
    fi
    sleep 0.2
  done

  if [[ "$ready" -ne 1 ]]; then
    if has_systemd_unit; then
      notify_user critical "SANKALPA" "Backend failed to become healthy within 10s. Check: journalctl --user -u sankalpa.service -n 50 --no-pager"
    else
      notify_user critical "SANKALPA" "Backend failed to become healthy within 10s. Check: $LOG_FILE"
    fi
    exit 1
  fi
}

start_backend_only() {
  if check_health; then
    return 0
  else
    local rc=$?
    if [[ "$rc" -eq 2 ]]; then
      notify_user critical "SANKALPA" "Port $PORT on $HOST is already in use by another service. Check: ss -tlnp | grep :$PORT or change APP_PORT in $ENV_FILE."
      exit 1
    fi
  fi

  if has_systemd_unit; then
    systemctl --user start "$UNIT_NAME"
  else
    start_fallback_backend
  fi

  wait_for_health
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
  --status)
    show_status
    exit $?
    ;;
  --restart)
    stop_backend
    start_backend_only
    echo "SANKALPA backend restarted and healthy at $BASE_URL."
    exit 0
    ;;
  --help|-h)
    echo "Usage: $0 [--status|--restart|--stop]"
    exit 0
    ;;
  "")
    ;;
  *)
    echo "Unknown argument: $1. Usage: $0 [--status|--restart|--stop]" >&2
    exit 2
    ;;
esac

start_backend_only
launch_browser
