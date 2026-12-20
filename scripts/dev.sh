#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

if [[ ! -f "$BACKEND_DIR/.env" ]]; then
  echo "Missing backend/.env."
  echo "Copy backend/.env.example to backend/.env and set a strong JWT_SECRET_KEY:"
  echo "  cp backend/.env.example backend/.env"
  echo "  python3 -c \"import secrets; print(secrets.token_urlsafe(48))\""
  exit 1
fi

cleanup() {
  trap - SIGINT SIGTERM EXIT
  if [[ -n "${BACKEND_PID:-}" ]]; then kill "$BACKEND_PID" 2>/dev/null || true; fi
  if [[ -n "${FRONTEND_PID:-}" ]]; then kill "$FRONTEND_PID" 2>/dev/null || true; fi
  wait 2>/dev/null || true
}
trap cleanup SIGINT SIGTERM EXIT

echo "Applying SQLite migrations..."
(cd "$BACKEND_DIR" && uv run alembic upgrade head)

echo "Starting SANKALPA backend on http://127.0.0.1:8000 ..."
(cd "$BACKEND_DIR" && uv run uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

echo "Starting SANKALPA frontend on http://127.0.0.1:5173 ..."
(cd "$FRONTEND_DIR" && npm run dev) &
FRONTEND_PID=$!

wait -n "$BACKEND_PID" "$FRONTEND_PID"
