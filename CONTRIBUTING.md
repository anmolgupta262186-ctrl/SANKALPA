# Contributing to SANKALPA

Thank you for your interest in contributing to **SANKALPA**!

All contributions submitted to this repository are licensed under the project license: **GNU Affero General Public License v3.0 (`AGPL-3.0-only`)** (see [LICENSE](LICENSE)).

---

## 1. Development Prerequisites

- **Python:** `3.12` (managed automatically by [`uv`](https://docs.astral.sh/uv/getting-started/installation/))
- **Node.js & npm:** Node `20+` and `npm`
- **System tools:** `curl`, `bash`, and a modern browser (`google-chrome` or `chromium` for desktop app-window testing)
- **Git** (for cloning and submitting pull requests; end-users can also install from a GitHub ZIP without Git)

---

## 2. Local Development Setup

```bash
# 1. Create a local development environment file
cp backend/.env.example backend/.env

# 2. Generate a strong JWT_SECRET_KEY and place it in backend/.env
python3 -c "import secrets; print(secrets.token_urlsafe(48))"

# 3. Install backend dependencies and run migrations
cd backend
uv sync --frozen
uv run alembic upgrade head

# 4. Install frontend dependencies
cd ../frontend
npm ci

# 5. Start backend + frontend dev servers from the repository root
cd ..
./scripts/dev.sh
```

- Frontend dev server: `http://127.0.0.1:5173`
- Backend API & Swagger UI (development mode only): `http://127.0.0.1:8000/docs`

> Never run automated tests or experiments against your real `backend/data/sankalpa.db` database. Always use isolated temporary databases (which the pytest fixtures do automatically).

---

## 3. Running Tests, Linting & Checks

Run all checks for the areas you change before opening a pull request:

### Backend (`backend/`)
```bash
cd backend
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy app tests
```

### Frontend (`frontend/`)
```bash
cd frontend
npm test
npm run lint
npm run format:check
npm run typecheck
npm run build
```

### Shell & Packaging Scripts
```bash
bash -n scripts/*.sh
```

---

## 4. Coding Conventions

- **Backend:** FastAPI modular monolith, Pydantic v2, SQLAlchemy 2.0, Alembic (`render_as_batch=True`), `mypy --strict`. Use `Decimal` + `Numeric` for scores/currency/precision values (never `float`). Every tenant query must be scoped by `user_id` and validate ownership of referenced foreign keys.
- **Frontend:** React 19, TypeScript (`strict: true`), Tailwind CSS v4, Vitest + React Testing Library. Keep the UI dark-only Obsidian themed using tokenized CSS variables and handle loading, empty, error, and offline states cleanly.
- **No Unapproved Scope / Heavy Dependencies:** Avoid microservices, message brokers, Redis/Celery, or external telemetry/cloud beacons. Keep dependencies minimal and document any new third-party licenses in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **Documentation Sync:** When changing routes, endpoints, schemas, scripts, or user-visible behavior, update the relevant markdown documentation in the same pull request.

---

## 5. Data & Security Precautions

- **Zero Secrets or Personal Data:** Never commit `.env` files, API keys, JWT secrets, SQLite `.db` files, backups, screenshots containing private entries, or absolute local machine paths (`/home/<user>/...`).
- **Reporting Security Issues:** Do not report vulnerabilities in public issues. See [SECURITY.md](SECURITY.md).
- **Commit Messages:** Prefer [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`).

---

## 6. Pull Request Expectations

1. Keep pull requests focused on a single clear change or fix.
2. Explain **what** changed, **why**, and any trade-offs or limitations.
3. Include tests for new behavior or bug fixes, and list the exact verification commands you ran.
4. Confirm no personal data, secrets, or machine-specific paths were introduced.
