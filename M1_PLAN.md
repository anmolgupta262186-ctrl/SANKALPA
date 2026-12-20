# M1_PLAN.md — SANKALPA Milestone 1 Execution & Technical Validation Plan

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Milestone:** **M1 — Project Foundation and Core Application**  
> **Baseline:** M0 Approved (`master` @ `af0b0e825ce7cf4af3ffb70a5acf8bc62cc6ec4b`, tag `m0-complete`)  
> **Status:** Implemented & Verified on `milestone/m1-foundation` — Ready for User Review  
> **Prepared:** 2026-12-21  
> **Canonical References:** [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) · [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) · [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md)

---

## 0. Verified Baseline, Host Environment & Scope Guardrails

### 0.1 Observed Repository & Host State (2026-12-21)
| Check | Observed Value | M1 Implication |
| :--- | :--- | :--- |
| **Git State** | Branch `master`, commit `af0b0e8` (`m0-complete`), clean working tree, 8 root `.md` files only | Branch `milestone/m1-foundation` cleanly from `master` without touching `m0-complete` |
| **CPU / RAM** | 13th Gen Intel Core `i5-1334U` (12 logical CPUs), `14 GiB` RAM (`7.4 GiB` available) | Stay comfortably under the `<= 500 MiB` runtime budget |
| **Python & `uv`** | System `/usr/bin/python3` is `3.14.4`; `uv 0.13.14` is installed with **`cpython-3.12.16`** already available at `~/.local/bin/python3.12` | Satisfies `OD-01` immediately via `uv` + `.python-version = 3.12` (zero extra toolchain installs needed) |
| **SQLite in Python 3.12** | SQLite `3.54.1`, `sqlite3.Connection.backup` confirmed `True` | Full WAL, foreign keys, partial unique index, and safe online backup support built in |
| **Node / npm** | Node `v24.22.3` (nvm), npm `11.19.1`, `git 2.53.0` | Exceeds Vite 8, Vitest 5 (`>=22.12`), and Tailwind v4 minimum requirements |
| **Host Disk Encryption** | `lsblk -f -e7` shows root `/dev/nvme0n1p7` is unencrypted **`ext4`** (no `crypto_LUKS` layer detected) | **Amendment A (`R-06`):** Preserve current Ubuntu installation (no in-place LUKS conversion). Apply owner-only `0o700`/`0o600` permissions (OS access control only, NOT encryption at rest). Evaluate `gocryptfs`/equivalent before M2 Private Vault; Private Vault stays out of M1 |

### 0.2 Strict M1 Scope Guardrails
- **In Scope for M1:** Backend modular-monolith foundation (FastAPI, SQLAlchemy 2.0, Alembic, SQLite WAL + FK pragmas + `0o700`/`0o600` permissions, 5 core tables incl. `auth_sessions` + `v1.0.0` seed, setup wizard, Argon2id + JWT access + persistent hashed opaque refresh cookie with rotation, logout revocation, expiry, and reuse detection, `/api/v1/health`, `/api/v1/setup*`, `/api/v1/auth/*`, `/api/v1/settings`, error envelope, `pytest` + `ruff` + `mypy`), Frontend Obsidian dark app shell (React 19, TypeScript strict, Vite, Tailwind CSS v4 `@theme`, all 11 routes registered, reusable UI primitives + Recharts `ChartCard` + `ScoreRing`, `Cmd/Ctrl+K` navigation shell, responsive desktop/tablet/mobile navigation, Setup Wizard & Login, Dashboard `/` placeholder with **clearly labelled synthetic sample data**, live `/settings` foundation, loading/empty/error states, `Vitest` + ESLint + Prettier + `tsc`), local dev runner (`scripts/dev.sh`), and documentation sync.
- **Explicitly Out of Scope for M1:** Full domain modules `M02`–`M10` (M2–M6), Private Vault AES-256-GCM encryption/endpoints (M2), Scoring Engine calculation runtime (M4), Android Kotlin companion (M6), `vite-plugin-pwa` service worker & IndexedDB offline outbox (M7), Playwright E2E & backup/restore/PostgreSQL scripts (M8), Docker/Kubernetes/Redis/Celery/microservices/LLMs (prohibited in v1.0), hardcoded personal targets (`OD-08`), real personal data in sample fixtures, and light theme (`OD-09`).

---

## 1. Exact Proposed Repository Structure

Strictly aligned with [AGENTS.md §3](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md), creating **only** the directories and files needed for M1 (no empty placeholder directories for M2–M8 modules or `android/`):

```text
SANKALPA/
├── .gitignore                                # Ignores .venv, node_modules, dist, .env, *.db*, data/, caches
├── AGENTS.md ... PROGRESS.md                 # Existing 8 canonical M0 docs
├── M1_PLAN.md                                # This M1 technical plan
├── scripts/
│   └── dev.sh                                # Starts backend (127.0.0.1:8000) & Vite (127.0.0.1:5173) with trap cleanup
├── backend/
│   ├── .python-version                       # Pinned: 3.12
│   ├── .env.example                          # Documented env vars (zero real secrets)
│   ├── pyproject.toml                        # Dependencies, ruff, mypy --strict, pytest config
│   ├── uv.lock                               # Deterministic lockfile generated by uv sync
│   ├── alembic.ini                           # Alembic config (script_location = alembic)
│   ├── alembic/
│   │   ├── env.py                            # render_as_batch=True, imports Base + M1 models, reads Settings.database_url
│   │   ├── script.py.mako
│   │   └── versions/
│   │       └── 0001_initial_core_tables.py   # users, auth_sessions, user_settings, daily_records, scoring_formula_versions + v1.0.0 seed
│   ├── data/                                 # Local SQLite dir (gitignored; contains only .gitkeep or created at runtime)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                           # create_app() factory, CORS, request_id middleware, error handlers, router mount
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py                     # Pydantic Settings (.env loading, loopback defaults, JWT/cookie config)
│   │   │   ├── database.py                   # Sync SQLAlchemy 2.0 engine, SQLite WAL+FK connect listener, SessionLocal, get_db
│   │   │   ├── deps.py                       # Auth dependencies (get_current_user, require_csrf_header)
│   │   │   ├── errors.py                     # AppError hierarchy + standardized JSON error envelope & handlers
│   │   │   ├── health.py                     # GET /api/v1/health (DB ping, WAL/FK pragma check, Alembic revision)
│   │   │   ├── logging.py                    # Structured logging + sensitive header/field redaction filter
│   │   │   ├── security.py                   # Argon2id hashing/verify, JWT access encode/decode, opaque refresh token hash helpers
│   │   │   └── timezones.py                  # UTC helpers + zoneinfo.ZoneInfo IANA validation
│   │   ├── models/
│   │   │   ├── __init__.py                   # Central model registry imported by Alembic env.py
│   │   │   ├── base.py                       # DeclarativeBase, UUID/Timestamp/Version mixins, naming conventions
│   │   │   └── daily_record.py               # Shared daily_records anchor table (referenced by M05/M06/M09 later)
│   │   └── modules/
│   │       ├── __init__.py
│   │       ├── auth/                         # Owns users, /api/v1/setup*, /api/v1/auth/*
│   │       │   ├── __init__.py
│   │       │   ├── models.py                 # User and AuthSession ORM models
│   │       │   ├── schemas.py                # SetupRequest, LoginRequest, AuthTokenResponse, UserPublic
│   │       │   ├── repository.py             # User queries (strictly typed, parameterized)
│   │       │   ├── service.py                # Setup wizard, login, refresh, logout business rules
│   │       │   └── router.py                 # HTTP validation, status codes, HttpOnly cookie handling
│   │       ├── settings/                     # Owns user_settings, /api/v1/settings
│   │       │   ├── __init__.py
│   │       │   ├── models.py                 # UserSettings ORM model
│   │       │   ├── schemas.py                # ScoringTargets (all 10 categories), SettingsRead, SettingsUpdate
│   │       │   ├── defaults.py               # Configurable starting seed factory (ONLY used at setup — OD-08)
│   │       │   ├── repository.py             # Always filtered by user_id == current_user_id
│   │       │   ├── service.py                # Optimistic concurrency (version), IANA tz & target validation
│   │       │   └── router.py                 # GET/PATCH /api/v1/settings
│   │       └── scoring/                      # Minimal M1 model stub only (scoring engine arrives in M4)
│   │           ├── __init__.py
│   │           └── models.py                 # ScoringFormulaVersion ORM model + v1.0.0 seed payload constant
│   └── tests/
│       ├── conftest.py                       # Temp SQLite DB fixture, Alembic upgrade helper, TestClient, auth helpers
│       ├── test_health_and_pragmas.py        # Health endpoint + WAL/FK pragma verification on every session
│       ├── test_migrations.py                # alembic upgrade head -> downgrade base -> upgrade head + v1.0.0 seed check
│       ├── test_auth_and_setup.py            # Setup wizard, 409 lock, Argon2id, login, refresh, logout, CSRF, 401 guards
│       ├── test_settings_and_isolation.py    # GET/PATCH settings, tenant user_id isolation, version 409, target bounds
│       └── test_error_envelope.py            # Validation 422, 401, 404, 409 error envelope + X-Request-ID checks
└── frontend/
    ├── .env.example                          # VITE_API_BASE_URL=/api/v1
    ├── index.html                            # Dark background class, Inter + JetBrains Mono font links/fallbacks, title
    ├── package.json                          # Validated deps, scripts, react-is override for React 19 + Recharts
    ├── package-lock.json                     # Deterministic npm lockfile
    ├── vite.config.ts                        # @vitejs/plugin-react, @tailwindcss/vite, /api proxy to 127.0.0.1:8000
    ├── vitest.config.ts                      # jsdom environment, setupFiles, path alias sync
    ├── tsconfig.json                         # Project references
    ├── tsconfig.app.json                     # strict: true, noUncheckedIndexedAccess, jsx: react-jsx
    ├── tsconfig.node.json                    # Vite/Vitest config typing
    ├── eslint.config.js                      # Flat config: ESLint + typescript-eslint + react-hooks + react-refresh + prettier
    ├── .prettierrc                           # Consistent formatting rules
    ├── src/
    │   ├── main.tsx                          # StrictMode root mount + styles/theme.css import
    │   ├── styles/
    │   │   └── theme.css                     # @import "tailwindcss"; + exact Obsidian @theme tokens from UI_UX.md §4
    │   ├── lib/
    │   │   ├── apiClient.ts                  # Typed fetch wrapper, in-memory Bearer token, 401 silent refresh, error parser
    │   │   ├── errors.ts                     # ApiError class matching backend { error: { code, message, details, request_id } }
    │   │   ├── format.ts                     # Tabular numbers, dates, currency formatting helpers
    │   │   └── sampleDashboardData.ts        # Clearly synthetic placeholder data for M1 Dashboard preview (zero real data)
    │   ├── components/
    │   │   ├── ui/
    │   │   │   ├── Badge.tsx
    │   │   │   ├── Button.tsx
    │   │   │   ├── Card.tsx
    │   │   │   ├── EmptyState.tsx
    │   │   │   ├── ErrorBanner.tsx
    │   │   │   ├── Input.tsx
    │   │   │   ├── Modal.tsx
    │   │   │   ├── Select.tsx
    │   │   │   └── Skeleton.tsx
    │   │   ├── ChartCard.tsx                 # Standardized Obsidian Recharts ResponsiveContainer wrapper
    │   │   ├── CommandPalette.tsx            # Cmd/Ctrl+K modal for route navigation (never indexes Private Vault)
    │   │   ├── ScoreRing.tsx                 # SVG 0-100 radial ring + coverage pill + In Progress state
    │   │   └── SyncStatusBadge.tsx           # Online / Backend unreachable status indicator
    │   ├── app/
    │   │   ├── App.tsx                       # ErrorBoundary + AuthProvider + RouterProvider/BrowserRouter
    │   │   ├── routes.ts                     # Canonical 11-route registry metadata (groups: Core, Trackers, System)
    │   │   ├── router.tsx                    # AuthGuard, SetupGuard, and all 11 routes + /login + /setup
    │   │   ├── components/
    │   │   │   └── ErrorBoundary.tsx         # Calm fallback UI (never renders raw stack traces)
    │   │   ├── providers/
    │   │   │   └── AuthProvider.tsx          # Bootstrap setup-status -> refresh -> /me, login/logout state in memory
    │   │   └── layout/
    │   │       ├── AppShell.tsx              # Desktop/tablet/mobile responsive frame + keyboard shortcuts ([ and Cmd/Ctrl+K)
    │   │       ├── Sidebar.tsx               # 240px <-> 64px collapsible rail grouped by Core / Trackers / System
    │   │       ├── TopBar.tsx                # 56px header: page title, Cmd+K trigger, status chip, user/logout menu
    │   │       ├── MobileBottomNav.tsx       # <768px 4 tabs + centered Quick-Log + FAB + More drawer trigger
    │   │       └── MoreDrawer.tsx            # Mobile drawer linking remaining routes (Daily, Screen Time, Nutrition, etc.)
    │   └── features/
    │       ├── auth/
    │       │   ├── LoginPage.tsx             # Obsidian minimal sign-in form
    │       │   └── SetupWizardPage.tsx       # First-run wizard: account, timezone, currency, editable starter targets
    │       ├── dashboard/
    │       │   └── DashboardPage.tsx         # M01 Command Centre skeleton with explicit SAMPLE DATA preview banner
    │       ├── settings/
    │       │   ├── SettingsPage.tsx          # Sectioned settings shell wired to GET/PATCH /api/v1/settings
    │       │   ├── ProfileSection.tsx        # Display name, IANA timezone, currency, week_start_day
    │       │   ├── ScoringTargetsSection.tsx # Editable inputs for all 10 categories + missing_policy + formula viewer
    │       │   ├── PrivacySection.tsx        # Hide Private Mode toggle, auto-lock TTL, vault restraint opt-in (OFF default)
    │       │   └── UpcomingSections.tsx      # Clean M6/M8 placeholders for Android Sync & Backups/Export
    │       └── placeholders/
    │           └── ModulePlaceholderPage.tsx # Reusable calm placeholder card for M2-M6 stubbed routes
    └── tests/
        ├── setup.ts                          # @testing-library/jest-dom/vitest + cleanup + ResizeObserver mock
        ├── AppShell.test.tsx                 # All 11 routes, sidebar collapse, Cmd+K palette, mobile nav
        ├── AuthFlow.test.tsx                 # SetupWizard & Login validation, API error banner, auth guard redirects
        ├── DashboardPage.test.tsx            # Sample-data label visibility, ScoreRing & ChartCard rendering
        └── SettingsPage.test.tsx             # Live load, target editing, save feedback, error & loading skeleton states
```

---

## 2. Technical Validation & Dependency Matrix

All versions below were validated on **2026-12-21** against current PyPI/npm releases, official documentation, and observed host tooling (`Python 3.12.16` via `uv 0.13.14`, `Node v24.22.3`, `npm 11.19.1`).

### 2.1 Compatibility Findings & Pitfalls Caught Before Installing
1. **Python `3.14.4` Host vs `3.12.16` Pin (`OD-01`):** Host `/usr/bin/python3` is `3.14.4`, but `uv` already has `cpython-3.12.16` installed locally. Pinning `requires-python = ">=3.12,<3.13"` and `backend/.python-version = 3.12` guarantees prebuilt binary wheels for `pydantic-core`, `argon2-cffi`, and `sqlalchemy`.
2. **SQLAlchemy `2.0.x` LTS vs `2.1.x`:** SQLAlchemy `2.1.0` introduced breaking behavioral changes (opt-in `greenlet` for async, changed autoflush before `text()`). Pinning **`sqlalchemy>=2.0.50,<2.1.0`** (latest `2.0.59`) adheres strictly to M0's SQLAlchemy 2.0 specification with zero migration surprises.
3. **Sync SQLAlchemy 2.0 vs Async SQLite:** SQLite is an embedded single-writer file database; `aiosqlite` merely wraps `sqlite3` in a background thread and adds extra dependencies (`aiosqlite`, `greenlet`). Using **synchronous SQLAlchemy 2.0** with FastAPI sync path functions (`def`, automatically executed in AnyIO's threadpool) keeps runtime and Alembic engines identical, simplifies `sqlite3.Connection.backup()` in M8, and aligns directly with `postgresql+psycopg://` for future PostgreSQL migration.
4. **TypeScript `6.0.x` vs TypeScript `7.x` (`tsgo`):** TypeScript `7.0+` rewrote `tsc` in Go and dropped the classic Node.js programmatic compiler API used by `typescript-eslint` for type-aware linting. Pinning **`typescript@~6.0.0`** (the official final JS/Node-API TypeScript bridge release) preserves 100% compatibility with `typescript-eslint@^8.76.0`, ESLint 10, Vite, and Vitest without fragile npm alias hacks.
5. **React 19 + Recharts 3 (`react-is` Reconciliation Bug):** Recharts `3.x` (`^3.11.3`, satisfying M0's `>=2.15`) supports React 19, but mismatched transitive `react-is` versions can cause peer warnings or blank SVG charts. Fix upfront by installing `react-is@^19.3.1` and declaring `"overrides": { "react-is": "^19.3.1" }` in `frontend/package.json`.
6. **Vite 8 (Rolldown) + Tailwind CSS v4 (`@tailwindcss/vite`):** `@tailwindcss/vite` versions `< 4.2.2` failed with `ERESOLVE` on Vite 8. Using **`tailwindcss@^4.3.5`** and **`@tailwindcss/vite@^4.3.5`** provides native Vite 8 support. If any Rolldown/LightningCSS edge case appears during scaffold, Vite `^7.3.x` + Vitest `^4.x` is a drop-in fallback with zero application code changes.
7. **Vitest 5 Peer Dependency Shift:** Vitest `5.x` (`^5.1.2`) supports Vite `6.4`–`8.x`, requires Node `>=22.12.0` (host has `v24.22.3`), and moved `vite` to a peer dependency—so `vite` must be explicitly declared in `devDependencies`.
8. **React Router `v7` vs `v8`:** React Router `v8` removed `react-router-dom`, split DOM imports to `react-router/dom`, and turned on middleware defaults. Pinning **`react-router@^7.13.0`** (importing exclusively from `"react-router"`, never `react-router-dom`) keeps SPA routing boring, stable, and trivially upgradable to v8 later.
9. **Deferring Non-M1 Packages:** `cryptography` (M2 Private Vault), `vite-plugin-pwa` (M7 offline PWA), and `playwright` (M8 E2E) are intentionally excluded from M1 manifests to keep the initial footprint minimal.

### 2.2 Backend Dependencies (`backend/pyproject.toml`)

| Package | Validated Constraint | Role / Justification |
| :--- | :--- | :--- |
| `python` | `>=3.12,<3.13` (`3.12.16` local) | Approved `OD-01` runtime; guaranteed wheels + SQLite `3.54.1` |
| `fastapi` | `>=0.165.0,<0.169.0` | Core HTTP framework, Pydantic v2 validation, OpenAPI schema (avoids bloated `[standard]` extras) |
| `uvicorn[standard]` | `>=0.55.0,<0.56.0` | Lightweight ASGI server for local dev and production serving |
| `sqlalchemy` | `>=2.0.50,<2.1.0` | SQLAlchemy 2.0 LTS (`2.0.59`) with `DeclarativeBase`, `Mapped`, portable column types |
| `alembic` | `>=1.20.0,<2.0.0` | Schema migrations with SQLite `render_as_batch=True` (`1.20.1`) |
| `pydantic` | `>=2.12.0,<3.0.0` | Strict v2 schemas, `Decimal` & bounds validation |
| `pydantic-settings` | `>=2.16.0,<3.0.0` | Typed `.env` configuration loader (`2.16.4`) |
| `email-validator` | `>=2.2.0,<3.0.0` | Required by Pydantic `EmailStr` for user account setup/login |
| `argon2-cffi` | `>=25.1.0,<26.0.0` | OWASP Argon2id password hashing (`19456` KiB, `t=2`, `p=1`) |
| `PyJWT` | `>=2.15.0,<3.0.0` | Minimal, actively maintained JWT signing/verification (`2.15.1`); avoids abandoned `python-jose` |
| `tzdata` | `>=2025.1` | Ensures `zoneinfo.ZoneInfo` IANA database works reliably in all Linux environments |
| **Dev:** `pytest` | `>=9.2.0,<10.0.0` | Backend unit, API, pragma, isolation, and migration test runner |
| **Dev:** `httpx` | `>=0.29.0,<0.30.0` | Required by FastAPI `TestClient` for HTTP integration tests |
| **Dev:** `ruff` | `>=0.17.0,<0.18.0` | Fast unified Python linter & formatter (`ruff check` + `ruff format`) |
| **Dev:** `mypy` | `>=2.5.0,<3.0.0` | Static type checking (`mypy --strict`) |

### 2.3 Frontend Dependencies (`frontend/package.json`)

| Package | Validated Constraint | Role / Justification |
| :--- | :--- | :--- |
| `react` / `react-dom` | `^19.3.1` | Core UI runtime (approved M0 stack) |
| `react-is` (+ `overrides`) | `^19.3.1` | Prevents Recharts React 19 peer/blank-chart reconciliation mismatch |
| `react-router` | `^7.13.0` | Declarative client routing for all 11 approved routes + auth/setup guards |
| `recharts` | `^3.11.3` | Responsive SVG charts (`ChartCard` base wrapper + sample Dashboard sparkline; satisfies `>=2.15`) |
| `lucide-react` | `^1.94.0` | Clean, tree-shakeable minimal icons matching Obsidian Minimal aesthetic |
| **Dev:** `vite` | `^8.4.4` | Fast dev server & production bundler (Rolldown); fallback `^7.3.x` documented |
| **Dev:** `@vitejs/plugin-react` | `^6.0.0` (resolved `6.3.1`) | React JSX transform & Fast Refresh (native Vite 8 support) |
| **Dev:** `tailwindcss` / `@tailwindcss/vite` | `^4.3.5` | CSS-first Tailwind v4 `@theme` Obsidian tokens; native Vite 8 support (`>=4.2.2`) |
| **Dev:** `typescript` | `~6.0.0` | Strict TS compiler compatible with `typescript-eslint` without TS 7 Go-API breaks |
| **Dev:** `vitest` | `^5.1.2` | Fast Vite-native unit & component test runner (supports Vite `6.4`–`8.x`) |
| **Dev:** `jsdom` | `^26.0.0` | Browser DOM environment for Vitest component tests |
| **Dev:** `@testing-library/react` | `^16.3.3` | React 19-compatible component testing (`v15` does not support React 19) |
| **Dev:** `@testing-library/jest-dom` | `^6.6.0` | Expressive DOM assertions (`toBeInTheDocument`, `toHaveAttribute`, etc.) |
| **Dev:** `@testing-library/user-event` | `^14.6.0` | Realistic keyboard/click interaction testing (`Cmd/Ctrl+K`, forms, shortcuts) |
| **Dev:** `@types/react` / `@types/react-dom` | `^19.2.0` | Strict React 19 TypeScript definitions |
| **Dev:** `eslint` + `@eslint/js` | `^10.17.0` | Flat-config JavaScript/TypeScript linting |
| **Dev:** `typescript-eslint` | `^8.76.0` | TypeScript lint rules compatible with ESLint 10 & TS 6 |
| **Dev:** `eslint-plugin-react-hooks` / `eslint-plugin-react-refresh` | latest compatible | Enforces Hooks rules and Vite HMR boundaries |
| **Dev:** `prettier` + `eslint-config-prettier` | `^3.10.3` / `^10.0.0` | Deterministic code formatting with zero ESLint rule conflicts |

*Pinning Policy:* `pyproject.toml` and `package.json` declare validated bounded ranges; `backend/uv.lock` and `frontend/package-lock.json` commit exact resolved versions for reproducible builds.

---

## 3. Database Initialization & Migration Strategy

### 3.1 M1 Core Tables (Exact Match with `DATABASE.md` v1.1.0)
M1 initializes **5 tables** (leaving the remaining 22 tables to their owning milestones M2–M6):
1. **`users`** (`DATABASE.md §3.1 #1`): `id` (`Uuid` PK), `email` (`String(255)` UQ NN), `display_name` (`String(120)` NN), `password_hash` (`String(255)` NN), `is_active` (`Boolean` NN default `true`), `role` (`String(20)` NN default `'user'`), `last_login_at_utc` (`DateTime(timezone=True)` nullable), `created_at_utc`, `updated_at_utc`.
2. **`auth_sessions`** (`DATABASE.md §3.1 #27`, *Amendment B*): `id` (`Uuid` PK), `user_id` (`Uuid` NN FK `users.id` `ON DELETE CASCADE`), `family_id` (`Uuid` NN), `token_hash` (`String(64)` UQ NN — SHA-256 hex digest of raw 384-bit opaque refresh token), `replaced_by_session_id` (`Uuid` FK `auth_sessions.id` `ON DELETE SET NULL`, nullable), `user_agent` (`String(255)` nullable), `ip_address` (`String(64)` nullable), `created_at_utc`, `last_used_at_utc`, `expires_at_utc`, `revoked_at_utc` (nullable), `revoked_reason` (`String(40)` nullable, `CK IN ('rotated','logout','reuse_detected','password_changed','admin_revoked','expired')`). Indexes: `idx_auth_sessions_user_active`, `idx_auth_sessions_family`.
3. **`user_settings`** (`DATABASE.md §3.1 #2`): `user_id` (`Uuid` PK, FK `users.id` `ON DELETE CASCADE`), `timezone` (`String(64)` NN default `'Asia/Kolkata'`), `currency` (`String(3)` NN default `'INR'`), `week_start_day` (`Integer` NN default `1`, `CK 0..6`), `targets_json` (`JSON` NN), `active_formula_version` (`String(20)` NN default `'v1.0.0'`), `scoring_missing_policy` (`String(30)` NN default `'normalize_active'`, `CK IN ('normalize_active','neutral_baseline','zero_unlogged')`), `hide_private_mode` (`Boolean` NN default `false`), `vault_enabled` (`Boolean` NN default `false`), `vault_passcode_hash` (`String(255)` nullable), `vault_kdf_salt` (`LargeBinary(32)` nullable), `vault_autolock_seconds` (`Integer` NN default `300`, `CK 30..3600`), `vault_include_restraint_signal` (`Boolean` NN default `false`), `updated_at_utc`, `version` (`Integer` NN default `1`).
4. **`daily_records`** (`DATABASE.md §3.1 #3`): `id` (`Uuid` PK), `user_id` (`Uuid` NN FK `users.id` `ON DELETE CASCADE`), `record_date` (`Date` NN), `day_timezone` (`String(64)` NN), `is_rest_day` (`Boolean` NN default `false`), `is_sick_or_travel_day` (`Boolean` NN default `false`), `zero_spend_confirmed` (`Boolean` NN default `false`), `day_plan_created_at_utc` (`DateTime(timezone=True)` nullable), `created_at_utc`, `updated_at_utc`, `version` (`Integer` NN default `1`). Unique `(user_id, record_date)` + index `idx_daily_records_user_date (user_id, record_date DESC)`.
5. **`scoring_formula_versions`** (`DATABASE.md §3.9 #20`): `version` (`String(20)` PK), `name` (`String(120)` NN), `description` (`Text` NN), `rubric_definition_json` (`JSON` NN), `is_deprecated` (`Boolean` NN default `false`), `released_at_utc` (`DateTime(timezone=True)` NN).

### 3.2 SQLite Engine & Mandatory Connection Pragmas
Configured in `backend/app/core/database.py` on **every** SQLite DBAPI connection via `@event.listens_for(engine, "connect")`:
```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;
PRAGMA synchronous = NORMAL;
```
- Local database path defaults to `sqlite:///./data/sankalpa.db` (parent directory auto-created with `0o700` permissions when using file-backed SQLite; `:memory:` or temp-file SQLite used in `pytest`).
- Portable SQLAlchemy 2.0 naming convention defined on `Base.metadata` (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`) so Alembic `render_as_batch=True` produces deterministic, PostgreSQL-compatible constraint names.
- Zero `Base.metadata.create_all()` in application startup — **Alembic is the sole source of schema truth** in runtime (and verified in tests).

### 3.3 Alembic Migration & Seed Strategy
- `backend/alembic/env.py`:
  - Reads `DATABASE_URL` from `app.core.config.get_settings().database_url`.
  - Imports `app.models` so all ORM models register on `Base.metadata`.
  - Enables `render_as_batch=True` in both `run_migrations_offline()` and `run_migrations_online()` when dialect is SQLite (and harmlessly maps to standard DDL on PostgreSQL).
  - Sets `compare_type=True` and `compare_server_default=True` for clean drift detection.
- Initial revision **`0001_initial_core_tables.py`**:
  - `upgrade()`: creates `users`, `scoring_formula_versions`, `user_settings`, `daily_records` (with all check constraints, unique constraints, and indexes) and seeds `scoring_formula_versions` row `v1.0.0` (`"Baseline Objective Rubric v1"`, containing the 10 canonical `category_key` entries, equal `10.0` weights, valid-day threshold `5`, and `normalize_active` default policy).
  - `downgrade()`: drops `daily_records`, `user_settings`, `scoring_formula_versions`, `users` cleanly in reverse FK order.
  - Verified by automated test: `upgrade head` → assert 4 tables + `v1.0.0` seed → `downgrade base` → assert 0 app tables → `upgrade head` again.

### 3.4 Canonical `user_settings.targets_json` Schema (`OD-08`)
Defined as a strict Pydantic v2 model `ScoringTargets` in `backend/app/modules/settings/schemas.py`. Starter defaults in `defaults.py` are **only** initial configurable values written during `/api/v1/setup` (editable immediately in Setup Wizard and anytime in `/settings` — never hardcoded in future scoring/domain code):
```json
{
  "study_productivity": { "study_target_minutes": 240, "deep_work_ratio_target": 0.70 },
  "digital_discipline": { "distracting_daily_limit_min": 60, "distracting_hard_cap_min": 180, "late_night_limit_min": 10 },
  "nutrition": { "calories_target": 2200, "calories_tolerance_pct": 0.10, "protein_target_g": 120, "water_target_ml": 3000, "junk_meals_max": 0 },
  "fitness_activity": { "workout_target_minutes": 45, "steps_target": 8000 },
  "sleep_recovery": { "sleep_target_minutes": 450, "sleep_min_full_minutes": 420, "sleep_max_full_minutes": 540, "target_bedtime_local": "23:30", "bedtime_tolerance_min": 45 },
  "financial_discipline": { "daily_spend_target": "300.00" },
  "goal_completion": { "max_pinned_daily_goals": 5 },
  "time_management": { "morning_plan_cutoff_local": "11:00", "max_distractions_per_hour": 2 }
}
```
*(Monetary target `daily_spend_target` validated as positive `Decimal` and serialized as a 2-decimal numeric string.)*

---

## 4. Authentication & Security Architecture

### 4.1 First-Run Setup Wizard Flow
1. Frontend boots and calls `GET /api/v1/setup/status` → `{ "initialized": false | true }`.
2. If `initialized == false`, router redirects to `/setup`.
3. User submits display name, email (normalized lowercase), strong password (`>= 10` chars), IANA timezone (default detected via `Intl.DateTimeFormat().resolvedOptions().timeZone` or `Asia/Kolkata`), ISO-4217 currency (`INR`), and optionally customizes starter targets.
4. `POST /api/v1/setup` executes inside a single DB transaction:
   - Re-checks `SELECT COUNT(*) FROM users` — if `> 0`, immediately returns `409 Conflict` (`SETUP_ALREADY_COMPLETED`).
   - Hashes password with **Argon2id** (`argon2.PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, hash_len=32, salt_len=16)` per OWASP baseline).
   - Inserts `users` row (`role="admin"` or `"user"` — default `"user"` per `DATABASE.md`) and `user_settings` row with user's chosen preferences and `targets_json`.
   - Issues access JWT + sets `HttpOnly` refresh cookie so the user enters `/` seamlessly.

### 4.2 Token & Session Model (Persistent `auth_sessions` — Amendment B)
- **Access Token (JWT, HS256):**
  - Lifetime: `15 minutes` (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`).
  - Claims: `sub` (UUID string `user_id`), `sid` (UUID string `auth_sessions.id`), `type: "access"`, `jti` (UUIDv4), `iat`, `exp`.
  - Delivered in JSON response body; stored **exclusively in React in-memory state** (never `localStorage` or `sessionStorage`).
- **Refresh Token (Opaque 384-bit Token, `HttpOnly` Cookie + DB SHA-256 Hash):**
  - Generated via `secrets.token_urlsafe(48)`; only `SHA-256` hex digest is persisted in `auth_sessions.token_hash`.
  - Lifetime: `14 days` (configurable `1–30` days via `REFRESH_TOKEN_EXPIRE_DAYS`).
  - Cookie flags: `httponly=True`, `samesite="lax"`, `path="/api/v1/auth"`, `secure=settings.cookie_secure` (`False` on `127.0.0.1` HTTP dev, `True` when deployed over HTTPS/Tailscale).
- **Single-Use Rotation, Persistent Logout Revocation, Expiry & Reuse Detection:**
  - `POST /api/v1/auth/refresh` hashes the presented cookie token, loads `auth_sessions` by `token_hash`, and checks:
    1. If missing → `401 INVALID_REFRESH_TOKEN`.
    2. **Reuse detection:** if already revoked with `revoked_reason == 'rotated'` or `replaced_by_session_id IS NOT NULL`, persistently revoke **every** active session sharing `family_id` (`revoked_reason = 'reuse_detected'`) and return `401 REFRESH_TOKEN_REUSE_DETECTED`.
    3. If `revoked_at_utc IS NOT NULL` → `401 INVALID_REFRESH_TOKEN`.
    4. If `expires_at_utc <= now` → mark `revoked_reason = 'expired'` and return `401 SESSION_EXPIRED`.
    5. Otherwise atomically insert successor `auth_sessions` row sharing `family_id`, mark old row `revoked_reason = 'rotated'` with `replaced_by_session_id = new_id`, and return a fresh access JWT + rotated refresh cookie.
  - `POST /api/v1/auth/logout` persistently marks the session `revoked_reason = 'logout'` in SQLite and clears the cookie (`max_age=0`).
- **CSRF Protection for Cookie Endpoints:**
  - `POST /api/v1/auth/refresh` and `POST /api/v1/auth/logout` enforce both `SameSite=Lax` AND a custom header `X-Requested-With: sankalpa-web` (which cross-site HTML forms cannot attach), plus strict CORS allowlist (`allow_credentials=True` only for exact configured `CORS_ORIGINS`, never `*`).

### 4.3 Security & Privacy Baseline Rules
- **Secrets:** `JWT_SECRET_KEY` loaded from `backend/.env` (`min_length=32` validated by Pydantic Settings; refuses startup with weak/empty secret unless explicitly overridden in test fixtures). `.env` is gitignored; `.env.example` provides a `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` generation command.
- **Tenant Isolation:** Every `settings` repository method takes `user_id: UUID` and filters `.where(UserSettings.user_id == user_id)`.
- **Vault Field Exclusion:** `SettingsRead` schema explicitly excludes `vault_passcode_hash` and `vault_kdf_salt`; `UserPublic` explicitly excludes `password_hash`.
- **Log Redaction:** Custom logging filter masks `Authorization`, `Cookie`, `Set-Cookie`, `password`, `token`, and `passcode` fields.
- **Network Binding:** Uvicorn binds to `127.0.0.1:8000` by default; Vite binds to `127.0.0.1:5173`.

---

## 5. M1 API Endpoint List (`/api/v1`)

### 5.1 Standardized Error Envelope
All `4xx`/`5xx` responses (including FastAPI/Pydantic `422` validation errors and unhandled `500`s) return the exact envelope from [ARCHITECTURE.md §5.1](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) plus `X-Request-ID` response header:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable summary",
    "details": {},
    "request_id": "req_..."
  }
}
```
Unhandled exceptions log the stack trace server-side with `request_id` and return a generic `INTERNAL_SERVER_ERROR` message with zero traceback leakage.

### 5.2 Endpoint Table

| Method | Path | Auth | Request | Success Response | Error Codes |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Public | — | `200` `{ status: "ok", db: "ok", sqlite_journal_mode: "wal", sqlite_foreign_keys: true, schema_revision: "0001_initial_core_tables", app_version: "0.1.0-m1" }` | `503` if DB unreachable |
| `GET` | `/api/v1/setup/status` | Public | — | `200` `{ initialized: bool }` | — |
| `POST` | `/api/v1/setup` | Public (1-time) | `{ email, display_name, password, timezone?, currency?, week_start_day?, targets_json? }` | `201` `{ access_token, token_type: "bearer", expires_in, user }` + `Set-Cookie` refresh token | `409` `SETUP_ALREADY_COMPLETED`, `422` `VALIDATION_ERROR` |
| `POST` | `/api/v1/auth/login` | Public | `{ email, password }` | `200` `{ access_token, token_type: "bearer", expires_in, user }` + `Set-Cookie` refresh token | `401` `INVALID_CREDENTIALS`, `403` `ACCOUNT_INACTIVE`, `422` |
| `POST` | `/api/v1/auth/refresh` | Refresh Cookie + `X-Requested-With` | — | `200` `{ access_token, token_type: "bearer", expires_in, user }` + rotated `Set-Cookie` | `401` `INVALID_REFRESH_TOKEN` / `REFRESH_TOKEN_REUSE_DETECTED` / `SESSION_EXPIRED`, `403` `CSRF_HEADER_MISSING` |
| `POST` | `/api/v1/auth/logout` | Cookie/Bearer + `X-Requested-With` | — | `204 No Content` + clears refresh cookie | `403` `CSRF_HEADER_MISSING` |
| `GET` | `/api/v1/auth/me` | Bearer JWT | — | `200` `{ id, email, display_name, role, is_active, last_login_at_utc, created_at_utc }` | `401` `UNAUTHORIZED` |
| `GET` | `/api/v1/settings` | Bearer JWT | — | `200` `{ user_id, display_name, email, timezone, currency, week_start_day, targets_json, active_formula_version, scoring_missing_policy, hide_private_mode, vault_enabled, vault_autolock_seconds, vault_include_restraint_signal, updated_at_utc, version }` | `401` `UNAUTHORIZED` |
| `PATCH` | `/api/v1/settings` | Bearer JWT | `{ version, display_name?, timezone?, currency?, week_start_day?, targets_json?, scoring_missing_policy?, hide_private_mode?, vault_autolock_seconds?, vault_include_restraint_signal? }` | `200` updated `SettingsRead` with incremented `version` | `401`, `409` `VERSION_CONFLICT`, `422` `VALIDATION_ERROR` |

---

## 6. Backend Implementation Sequence

1. **Stage B1 — Environment & Project Manifest:**
   - Create root `.gitignore`, `backend/.python-version` (`3.12`), `backend/pyproject.toml` (dependencies, `ruff`, `mypy --strict`, `pytest` config), and `backend/.env.example`.
   - Initialize pinned Python 3.12 environment with `uv sync` and verify `uv run python --version` prints `3.12.16`.
2. **Stage B2 — Core Infrastructure (`app/core/`):**
   - Implement `config.py` (`Settings` via `pydantic-settings`), `logging.py` (redacting structured logger), `timezones.py` (`utc_now()`, `validate_iana_timezone()`), `errors.py` (`AppError` + FastAPI exception handlers + `X-Request-ID` middleware), and `database.py` (sync SQLAlchemy 2.0 engine + SQLite `WAL`/`foreign_keys`/`busy_timeout`/`synchronous` connect event + `get_db`).
3. **Stage B3 — ORM Models & Alembic Foundation:**
   - Implement `app/models/base.py` (naming convention + `DeclarativeBase` + mixins), `app/models/daily_record.py`, `app/modules/auth/models.py` (`User`), `app/modules/settings/models.py` (`UserSettings`), `app/modules/scoring/models.py` (`ScoringFormulaVersion`), and `app/models/__init__.py`.
   - Configure `alembic.ini` and `alembic/env.py` (`render_as_batch=True`), create `0001_initial_core_tables.py` with `v1.0.0` seed, and verify `alembic upgrade head` / `downgrade base` / `upgrade head` on a temp SQLite DB.
4. **Stage B4 — Health Check & App Factory (`app/main.py`):**
   - Implement `app/core/health.py` (`GET /api/v1/health`) and `app/main.py` (`create_app()` with CORS, request ID middleware, error handlers, router mounts).
5. **Stage B5 — Auth & Setup Wizard Module (`app/modules/auth/`):**
   - Implement `app/core/security.py` (Argon2id hasher/verifier, HS256 access JWT helpers, opaque refresh token & SHA-256 hash helpers) and `app/core/deps.py` (`get_current_user`, `require_csrf_header`).
   - Implement strict layering: `repository.py` → `service.py` → `router.py` for `/api/v1/setup/status`, `/api/v1/setup`, `/api/v1/auth/login`, `/api/v1/auth/refresh`, `/api/v1/auth/logout`, `/api/v1/auth/me`.
6. **Stage B6 — Settings Module (`app/modules/settings/`):**
   - Implement `defaults.py` (configurable starter factory), `schemas.py` (`ScoringTargets` + `SettingsRead`/`SettingsUpdate`), `repository.py` (strictly filtered by `user_id`), `service.py` (optimistic locking on `version`, IANA tz & target bounds checks), and `router.py` (`GET`/`PATCH /api/v1/settings`).
7. **Stage B7 — Backend Verification Suite:**
   - Write all 5 `pytest` modules under `backend/tests/` and verify `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run mypy app` all pass with zero warnings/errors.

---

## 7. Frontend Route, Design System & Component Plan

### 7.1 Obsidian Dark Design System (`frontend/src/styles/theme.css`)
- Implements the exact Tailwind CSS v4 `@import "tailwindcss";` + `@theme` block from [UI_UX.md §4](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md):
  - Surfaces: `#0b0d10` canvas, `#12161c` surface, `#181e27` elevated, `#1f2733` hover.
  - Borders: `#1f2631` subtle, `#252d3a` default, `#364152` strong (flat `1px` hairlines; subtle elevation shadow on floating modals only).
  - Text: `#f3f5f8` primary, `#9aa6b8` secondary, `#6e7b8f` muted (WCAG 2.1 AA contrast `>= 4.5:1`).
  - Accent & Semantic Bands: `#6366f1` accent, `#10b981` Elite, `#38bdf8` Strong, `#f59e0b` Steady, `#f43f5e` Drift, `#475569` Missing/Rest.
  - Typography: `Inter` UI sans + `JetBrains Mono` (`font-mono tabular-nums`) for all scores, timers, targets, and KPI numbers.
  - Dark-only v1.0 (`OD-09`), with `@media (prefers-reduced-motion: reduce)` respected globally and `2px` `#818cf8` keyboard focus rings.

### 7.2 Complete Route Map (11 Approved App Routes + 2 Auth Entry Routes)

| Route | Nav Group | M1 Status | M1 Implementation Details |
| :--- | :--- | :--- | :--- |
| `/setup` | Auth (Public, 1-time) | **Functional** | First-run Setup Wizard (account + timezone/currency + editable starter targets) |
| `/login` | Auth (Public) | **Functional** | Sign-in form with inline validation, `ErrorBanner`, keyboard submit |
| `/` | Core (`Dashboard`) | **Placeholder + Sample Data** | Command Centre skeleton: prominent **`SAMPLE DATA — M1 FOUNDATION PREVIEW`** banner, `ScoreRing` (`78.4` / `7/10 logged` sample), synthetic 10-bar category strip, 6 sample KPI cards, synthetic 7-day trend `ChartCard` (Recharts), and quick links to `/settings` |
| `/daily` & `/daily/:date` | Core (`Daily`) | **Clean Stub** | Calm Obsidian placeholder explaining M4 Scoring + Reflection scope, date param display, CTA back to `/` or `/settings` |
| `/goals` | Core (`Goals`) | **Clean Stub** | M2 scope preview card (4-horizon goals & daily pinning) |
| `/analytics` | Core (`Analytics`) | **Clean Stub** | M5 scope preview card (7/30/90d trends, radar, Pearson `r`) |
| `/study` | Trackers (`Study`) | **Clean Stub** | M2 scope preview card (focus timer, DSA accuracy, revisions) |
| `/screen-time` | Trackers (`Screen Time`) | **Clean Stub** | M6 scope preview card (Android `UsageStatsManager` sync + manual fallback) |
| `/nutrition` | Trackers (`Nutrition`) | **Clean Stub** | M3 scope preview card (meals, templates, quick hydration) |
| `/fitness` | Trackers (`Fitness`) | **Clean Stub** | M3 scope preview card (workouts, sleep wake-date, body metrics) |
| `/finance` | Trackers (`Finance`) | **Clean Stub** | M3 scope preview card (`Decimal` expenses, budgets, zero-spend) |
| `/habits` | Trackers (`Habits`) | **Clean Stub** | M2 scope preview card (habits matrix + isolated Vault note, respecting `hide_private_mode`) |
| `/settings` | System (`Settings`) | **Functional Foundation** | Live `GET`/`PATCH /api/v1/settings`: Profile & Preferences, **Editable Scoring Targets** (all 10 categories, zero hardcoded values), Missing-Data Policy (`normalize_active`), Formula `v1.0.0` badge, Privacy toggles (`hide_private_mode`, `vault_autolock_seconds`, opt-in Cat 10 restraint signal OFF by default), plus M6/M8 placeholder tabs for Android Sync & Backups |

### 7.3 Responsive Shell & Reusable Components
- **Desktop (`>= 1280px`):** `240px` fixed sidebar collapsible to `64px` icon rail (`[` shortcut); `56px` TopBar with route title, `⌘K` Command Palette button, `SyncStatusBadge`, and user logout button.
- **Tablet (`768px–1279px`):** Defaults to collapsed `64px` rail expandable on click; 2-column grid.
- **Mobile (`< 768px`):** Bottom nav (`Home`, `Study`, `Habits`, `Analytics`) + centered `+` FAB (opens calm M1 quick-nav / upcoming quick-log sheet) + `More` drawer exposing `Daily`, `Goals`, `Screen Time`, `Nutrition`, `Fitness`, `Finance`, `Settings`. Tap targets `>= 44×44px`.
- **`CommandPalette` (`Cmd/Ctrl+K`):** Keyboard-navigable (`ArrowUp`/`ArrowDown`/`Enter`/`Esc`, focus trap, `role="dialog"`) route jumper across all 11 routes (never indexes Private Vault).
- **UI Primitives (`src/components/ui/`):** `Button`, `Card`, `Badge`, `Input`, `Select`, `Skeleton` (structural dark shimmer), `EmptyState`, `ErrorBanner` (displays message + `request_id` + Retry button, never stack traces), `Modal`.
- **Visualization Primitives:** `ScoreRing` (accessible SVG ring + band text label + coverage pill + `In Progress` null state) and `ChartCard` (Recharts `ResponsiveContainer` in explicit-height container with `#1f2631` dashed grid and `#181e27` dark tooltip).

### 7.4 Frontend–Backend Integration
- **Dev Proxy:** `vite.config.ts` proxies `/api` → `http://127.0.0.1:8000` (`changeOrigin: false`), keeping frontend and backend same-origin on `http://127.0.0.1:5173` so `HttpOnly; SameSite=Lax` refresh cookies work reliably without cross-port cookie friction.
- **API Client (`src/lib/apiClient.ts`):**
  - Attaches `Authorization: Bearer <inMemoryToken>` and `X-Requested-With: sankalpa-web`.
  - Uses `credentials: "include"` for `/auth/*` cookie flows.
  - On `401` for non-auth requests, performs a single deduplicated `POST /api/v1/auth/refresh` attempt; replays original request on success or transitions cleanly to `/login` on failure.
  - Parses backend `{ error: { code, message, details, request_id } }` into typed `ApiError`.

---

## 8. Frontend Implementation Sequence

1. **Stage F1 — Vite + React 19 + TS 6 + Tailwind v4 Scaffold:**
   - Create `frontend/package.json` (with `"overrides": { "react-is": "^19.3.1" }`), `vite.config.ts`, `vitest.config.ts`, `tsconfig*.json`, `eslint.config.js`, `.prettierrc`, `index.html`, `.env.example`.
   - Run `npm install` and verify zero `ERESOLVE` errors, clean `npx tsc --noEmit`, and clean `npm run build`.
2. **Stage F2 — Obsidian Theme & Core UI Primitives:**
   - Author `src/styles/theme.css` (`@import "tailwindcss";` + `@theme` Obsidian tokens + reduced-motion + tabular-nums helpers).
   - Build reusable primitives (`Button`, `Card`, `Badge`, `Input`, `Select`, `Skeleton`, `EmptyState`, `ErrorBanner`, `Modal`, `ErrorBoundary`).
3. **Stage F3 — API Client & Auth State Machine:**
   - Build `src/lib/errors.ts`, `src/lib/apiClient.ts`, and `src/app/providers/AuthProvider.tsx` (handles `/setup/status` → silent `/auth/refresh` → `/auth/me` bootstrap without flash of unauthenticated UI).
4. **Stage F4 — App Shell, Navigation & `Cmd/Ctrl+K`:**
   - Build `routes.ts`, `Sidebar.tsx`, `TopBar.tsx`, `MobileBottomNav.tsx`, `MoreDrawer.tsx`, `CommandPalette.tsx`, `SyncStatusBadge.tsx`, and `AppShell.tsx` with `[` and `Cmd/Ctrl+K` shortcuts.
5. **Stage F5 — Auth Screens (`/setup` & `/login`):**
   - Build `SetupWizardPage.tsx` (multi-section clean form with timezone/currency/starter targets) and `LoginPage.tsx`.
6. **Stage F6 — Dashboard Placeholder (`/`) & Visualizations:**
   - Build `ScoreRing.tsx`, `ChartCard.tsx`, `sampleDashboardData.ts` (clearly synthetic, non-personal fixtures), and `DashboardPage.tsx` featuring an unmistakable **`Sample Data — M1 Preview`** badge, bento KPI layout, and Recharts sample trend chart.
7. **Stage F7 — Settings Foundation (`/settings`) & Remaining 9 Route Stubs:**
   - Build `SettingsPage.tsx` + sub-sections (`ProfileSection`, `ScoringTargetsSection`, `PrivacySection`, `UpcomingSections`) live-wired to `GET`/`PATCH /api/v1/settings` with optimistic concurrency error handling and loading skeletons.
   - Build `ModulePlaceholderPage.tsx` and wire all 11 routes in `router.tsx`.
8. **Stage F8 — Frontend Verification & Local Dev Workflow:**
   - Write all 4 `Vitest` test suites, create `scripts/dev.sh`, verify end-to-end local run (`setup` → `login` → `refresh` → `/settings` save → `logout`), and run `npm test`, `npm run lint`, `npm run format:check`, `npx tsc --noEmit`, and `npm run build`.

---

## 9. Testing Strategy & M1 Acceptance Criteria

### 9.1 Backend Automated Tests (`pytest` + `httpx`)
| Suite | Required Test Cases |
| :--- | :--- |
| `test_health_and_pragmas.py` | `/api/v1/health` returns `200`, `db == "ok"`, `sqlite_journal_mode == "wal"`, `sqlite_foreign_keys == True`; direct SQLite session confirms `PRAGMA foreign_keys == 1`, `journal_mode == "wal"`, `busy_timeout == 5000`; FK violation raises `IntegrityError` |
| `test_migrations.py` | Fresh temp SQLite DB runs `alembic upgrade head` → verifies 4 tables + `scoring_formula_versions` `v1.0.0` seed → `alembic downgrade base` → verifies empty schema → `alembic upgrade head` succeeds cleanly |
| `test_auth_and_setup.py` | `/setup/status` initially `false` → `POST /setup` creates user + `user_settings` with Argon2id hash (`$argon2id$...`) & sets `HttpOnly` refresh cookie → second `POST /setup` returns `409` → `POST /auth/login` succeeds on valid password & returns `401` on wrong password → `POST /auth/refresh` rotates token & requires `X-Requested-With` (`403` without) → `POST /auth/logout` revokes `jti` so reusing old cookie returns `401` → unauthenticated `/api/v1/auth/me` and `/api/v1/settings` return `401` |
| `test_settings_and_isolation.py` | Two distinct users in DB cannot read or mutate each other's `user_settings`; `GET /settings` never returns `vault_passcode_hash` or `vault_kdf_salt`; `PATCH /settings` updates timezone/currency/`targets_json` and increments `version`; stale `version` returns `409 VERSION_CONFLICT`; invalid IANA timezone or negative targets return `422` |
| `test_error_envelope.py` | `401`, `404`, `409`, `422` responses match `{ error: { code, message, details, request_id } }` and include `X-Request-ID` header |

### 9.2 Frontend Automated Tests (`Vitest` + React Testing Library)
| Suite | Required Test Cases |
| :--- | :--- |
| `AppShell.test.tsx` | Renders desktop sidebar with all 11 route links grouped (`Core`, `Trackers`, `System`), toggles collapsed rail via button & `[` key, opens `CommandPalette` via `Ctrl+K` and navigates to a route, never shows Private Vault items in search |
| `AuthFlow.test.tsx` | Uninitialized state routes to `/setup`; initialized unauthenticated state routes to `/login`; client validation prevents empty/short password submit; API error renders `ErrorBanner` with `request_id` (no raw stack trace) |
| `DashboardPage.test.tsx` | Renders explicit `Sample Data` preview label, `ScoreRing` with coverage pill (`7/10 logged` + `In Progress` variant test), and `ChartCard` wrapper without console errors |
| `SettingsPage.test.tsx` | Renders loading skeleton while fetching, populates editable scoring targets from mocked `GET /api/v1/settings`, submits modified target to `PATCH /api/v1/settings`, handles `409`/`500` with retryable `ErrorBanner` |

### 9.3 M1 Exit Gate Acceptance Criteria (All Must Pass)
- [ ] `alembic upgrade head` → `downgrade base` → `upgrade head` succeeds cleanly on a fresh SQLite DB, seeding `scoring_formula_versions` (`v1.0.0`).
- [ ] Every DB connection enforces `PRAGMA foreign_keys = 1` and `PRAGMA journal_mode = wal`.
- [ ] Setup wizard creates primary user with Argon2id hash; login, silent refresh, and logout work end-to-end; unauthenticated `/api/v1/settings` returns `401`.
- [ ] All 11 approved routes render cleanly in the Obsidian dark shell across desktop, tablet, and mobile viewports with zero console errors.
- [ ] `/` Dashboard clearly labels its placeholder metrics as synthetic **Sample Data** with zero real personal data.
- [ ] `/settings` persists profile, preferences, and editable targets for all 10 categories with zero hardcoded target values.
- [ ] Zero errors across: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app`, `npm test`, `npm run lint`, `npm run format:check`, `npx tsc --noEmit`, `npm run build`.
- [ ] Measured local runtime memory footprint (Uvicorn + built frontend/dev server) remains well within `<= 500 MiB` RAM.
- [ ] `git status` contains zero secrets, `.env` files, `.db` files, or unintended modifications to M0 decisions.

---

## 10. Risks, Mitigations & Fallback Options

| ID | Risk | Likelihood | Impact | Mitigation in M1 | Fallback Option |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **M1-R1** | **Host Ubuntu root partition (`/dev/nvme0n1p7`) is unencrypted `ext4` (no LUKS)** — observed via `lsblk`, directly affecting `OD-02` / `R-06` | Observed (100%) | High | **Amendment A:** Preserve current Ubuntu installation (no in-place LUKS conversion). Apply owner-only permissions (`chmod 700` on `backend/data/`, `chmod 600` on SQLite files) — clearly distinguished from encryption at rest. Keep Private Vault out of M1; never store sensitive personal records in plaintext | Evaluate **`gocryptfs`** or equivalent user-space encrypted storage before implementing Private Vault in M2 |
| **M1-R2** | **Recharts 3 + React 19 `react-is` blank chart or peer warning** (`R-10`) | Medium | Low | Pin `react-is@^19.3.1` + `"overrides": { "react-is": "^19.3.1" }` in `package.json` and enforce explicit height on `ChartCard` container | Pin `recharts@^2.15.4` with the same `react-is` override |
| **M1-R3** | **Vite 8 Rolldown + `@tailwindcss/vite` LightningCSS build edge case** | Low | Medium | Pin `tailwindcss@^4.3.5` + `@tailwindcss/vite@^4.3.5` (native Vite 8 support since `4.2.2`) and verify `npm run build` in Stage F1 | Downgrade build pair to `vite@^7.3.x` + `vitest@^4.x` (zero app code changes) |
| **M1-R4** | **TypeScript 7 Go compiler breaks `typescript-eslint` type-aware linting** | High if unpinned | Medium | Pin `typescript@~6.0.0` (final Node-API JS compiler) alongside `typescript-eslint@^8.76.0` | Keep TS 6 until `typescript-eslint` ships native TS 7 support |
| **M1-R5** | **SQLite `PRAGMA foreign_keys = ON` interfering with Alembic batch table rebuilds** | Medium | Medium | Test `upgrade`/`downgrade` round-trip in `test_migrations.py` on every migration; disable FK only around SQLite batch table swaps if needed in future M2+ migrations | Use Alembic's documented SQLite batch `recreate="auto"` pattern |
| **M1-R6** | **Cookie `SameSite`/CORS friction between Vite `:5173` and FastAPI `:8000`** | Medium | Low | Proxy `/api` through Vite dev server so dev runs same-origin on `127.0.0.1:5173`; keep CORS strictly configured for standalone previews | Explicitly set `VITE_API_BASE_URL` + matching `CORS_ORIGINS` |
| **M1-R7** | **Scope creep into M2–M10 features during M1** (`R-08`) | Medium | Medium | Enforce M1-only table list (5 tables incl. `auth_sessions`) and clean `ModulePlaceholderPage` stubs for non-M1 routes | Defer any domain feature request cleanly to its milestone in `PLANS.md` |

---

## 11. Estimated Implementation Stages & Git Checkpoints

All M1 work happens on a dedicated branch **`milestone/m1-foundation`** created from `master` (`m0-complete`). No commits are created until user approves this plan and implementation begins.

| Stage | Scope | Verification Gate | Git Checkpoint (Conventional Commit) |
| :---: | :--- | :--- | :--- |
| **Stage 1** | Repo hygiene (`.gitignore`), `backend/` Python 3.12 `uv` scaffold, `core/` config, DB/pragmas, errors, logging, `health`, 4 core ORM models + Alembic `0001` migration & `v1.0.0` seed | `alembic upgrade/downgrade` + `test_health_and_pragmas` + `test_migrations` + `ruff` + `mypy` | `chore(m1): scaffold backend foundation, sqlite wal pragmas, and core migrations` |
| **Stage 2** | Backend `auth` (`/setup*`, `/auth/*`, Argon2id, JWT + `HttpOnly` refresh cookie) & `settings` (`/settings` GET/PATCH, editable `targets_json`, tenant isolation, optimistic locking) | Full backend `pytest` suite + `ruff` + `mypy --strict` green | `feat(m1): implement argon2id auth, setup wizard, and user settings api` |
| **Stage 3** | `frontend/` Vite + React 19 + TS 6 + Tailwind v4 Obsidian `@theme` scaffold, UI primitives, API client, `AuthProvider`, responsive `AppShell` (11 routes, sidebar, mobile nav, `Cmd/Ctrl+K`) | `npm run lint`, `tsc --noEmit`, `npm run build`, `AppShell.test.tsx` green | `feat(m1): scaffold obsidian frontend shell, routing, and design tokens` |
| **Stage 4** | Setup Wizard (`/setup`), Login (`/login`), Dashboard placeholder (`/`) with clearly labelled synthetic sample data (`ScoreRing` + Recharts `ChartCard`), Settings foundation (`/settings`), and 9 route stubs | Full `Vitest` suite + `eslint` + `prettier` + `tsc` + `vite build` green | `feat(m1): add setup wizard, auth pages, sample dashboard, and settings ui` |
| **Stage 5** | Local dev script (`scripts/dev.sh`), full-stack integration smoke test (setup → login → refresh → edit settings → logout), RAM footprint check, and approved doc updates (`PLANS.md`, `PROGRESS.md`, `AGENTS.md`) | All backend + frontend checks green; end-to-end smoke verified; RAM `<= 500 MiB` | `chore(m1): add local dev runner and update milestone status docs` |
| **Stage 6** | Final user review of `git status` / `git diff` on `milestone/m1-foundation` → merge to `master` → tag **`m1-complete`** | Explicit user sign-off | Tag `m1-complete` (user-approved) |

---

## 12. Updated M1 Execution Checklist

### Pre-Flight (Before Writing Any Code)
- [x] User reviewed and approved `M1_PLAN.md` with Amendments A–E.
- [x] **M1-R1** resolved per Amendment A (preserve `ext4`, apply `0o700`/`0o600` OS permissions, distinguish from encryption at rest, evaluate `gocryptfs` before M2 Private Vault, keep Vault out of M1).
- [x] Status updates applied to `PLANS.md`, `PROGRESS.md`, `AGENTS.md`, `DATABASE.md`, and `ARCHITECTURE.md`.
- [x] Created branch `milestone/m1-foundation` from `master` (`m0-complete`).

### Backend
- [ ] Add root `.gitignore`, `backend/.python-version` (`3.12`), `backend/pyproject.toml`, `backend/.env.example`, and lock via `uv sync`.
- [ ] Implement `app/core/` (`config`, `database` with SQLite WAL/FK pragmas, `errors`, `logging`, `timezones`, `security`, `deps`, `health`).
- [ ] Implement 5 core SQLAlchemy 2.0 models (`users`, `auth_sessions`, `user_settings`, `daily_records`, `scoring_formula_versions`) and Alembic `0001_initial_core_tables` (`render_as_batch=True` + `v1.0.0` seed).
- [ ] Implement `auth` module (`/api/v1/setup/status`, `/api/v1/setup`, `/api/v1/auth/login`, `/refresh`, `/logout`, `/me`) with Argon2id + HS256 access JWT + persistent `auth_sessions` hashed opaque `HttpOnly` refresh cookie (rotation, family-wide reuse detection, persistent logout revocation, expiry) + CSRF header check.
- [ ] Implement `settings` module (`GET`/`PATCH /api/v1/settings`) with typed editable `ScoringTargets`, `user_id` scoping, optimistic `version` check, and vault-secret field exclusion.
- [ ] Write and pass all 5 `pytest` suites + `ruff check` + `ruff format --check` + `mypy --strict`.

### Frontend
- [ ] Scaffold `frontend/` (`React 19`, `TS ~6.0`, `Vite 8`, `Tailwind v4`, `Recharts 3` + `react-is` override, `React Router 7`, `lucide-react`, `Vitest 5`, `ESLint 10`, `Prettier`).
- [ ] Implement `src/styles/theme.css` with exact Obsidian `@theme` tokens (`OD-09`, WCAG 2.1 AA, `tabular-nums`).
- [ ] Implement typed `apiClient` (Vite `/api` proxy, in-memory token, 401 silent refresh, `ApiError`) and `AuthProvider`.
- [ ] Implement responsive `AppShell` (`240px`/`64px` sidebar, `56px` TopBar, mobile bottom nav + FAB + More drawer, `Cmd/Ctrl+K` `CommandPalette`).
- [ ] Implement reusable UI primitives (`Button`, `Card`, `Badge`, `Input`, `Select`, `Skeleton`, `EmptyState`, `ErrorBanner`, `Modal`, `ScoreRing`, `ChartCard`, `SyncStatusBadge`).
- [ ] Implement `/setup`, `/login`, `/` (clearly labelled synthetic **Sample Data** preview), `/settings` (live wired), and 9 clean route placeholders.
- [ ] Write and pass all 4 `Vitest` test suites + `eslint` + `prettier --check` + `tsc --noEmit` + `npm run build`.

### Integration, Docs & Sign-Off
- [ ] Add `scripts/dev.sh` and verify smooth local startup/shutdown on `127.0.0.1`.
- [ ] Verify end-to-end auth + settings persistence + runtime RAM `<= 500 MiB`.
- [ ] Update `PROGRESS.md`, `PLANS.md`, and `AGENTS.md` active milestone status once approved.
- [ ] Present final M1 diff & verification report and await user approval to merge and tag `m1-complete`.

---

## 13. Discovered Inconsistencies & Proposed Documentation Updates (Not Applied Yet)

Per M1 planning rules, **zero** M0 documents were modified while creating `M1_PLAN.md`. The following findings and proposed updates are submitted for user approval before applying:

1. **Stale M0 Pre-Commit Status in `AGENTS.md`, `PLANS.md`, and `PROGRESS.md` (Expected Post-Commit Sync):**
   - `AGENTS.md` header still says `Current Milestone: M0 — Finalized (Ready for Review, Commit/Tag & M1 Authorization)`.
   - `PLANS.md` M0 section still says `Status: Finalized — Ready for Review, Commit & Tag (m0-complete)`.
   - `PROGRESS.md` still says `Active Milestone: M0`, `Git Commits Made: 0 (awaiting user review & approval to commit/tag m0-complete)`.
   - **Proposed Update (once M1 is authorized):** Mark M0 as **Completed (`af0b0e8`, tag `m0-complete`)** and set Active Milestone to **M1 — In Progress** in `PROGRESS.md`, `PLANS.md`, and `AGENTS.md`.
2. **Host Disk Encryption Discrepancy (`OD-02` / Risk `R-06`):**
   - `OD-02` and `PLANS.md` Risk `R-06` assume Ubuntu LUKS full-disk encryption protects non-vault SQLite tables and direct verifying LUKS during M1.
   - Live inspection (`lsblk -f -e7`) shows root `/dev/nvme0n1p7` is unencrypted `ext4`.
   - **Proposed Update:** Do **not** alter `OD-02`; record the observed LUKS status under `PROGRESS.md` and `PLANS.md` `R-06` mitigation notes once M1 starts, and apply `chmod 700/600` + optional `gocryptfs` guidance for `backend/data/`.
3. **Minor Clarification — `vite-plugin-pwa` Milestone Timing (`AGENTS.md §4.2` vs `PLANS.md`):**
   - `AGENTS.md §4.2` lists `vite-plugin-pwa` in the general frontend stack, whereas `PLANS.md` explicitly assigns PWA manifest, service worker, and IndexedDB outbox to **M7**.
   - **Proposed Resolution:** Defer installing `vite-plugin-pwa` until M7 (no M0 doc edit required; documented in `M1_PLAN.md §2.1`).
4. **Resolved — Persistent `auth_sessions` Table (Amendment B):**
   - Replaced the initial in-memory `jti` revocation draft with a persistent **`auth_sessions`** table (27th table in `DATABASE.md` v1.1.0) storing SHA-256 hashed opaque refresh tokens with single-use rotation, persistent logout revocation, expiration, and family-wide reuse detection.
