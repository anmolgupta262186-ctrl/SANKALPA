# AGENTS.md — SANKALPA Engineering & Collaboration Rules

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Current Milestone:** M1 — Project Foundation and Core Application (In Progress on `milestone/m1-foundation`; M0 completed at `af0b0e8`, tag `m0-complete`)  
> **Last Updated:** 2026-12-21

This file governs how human developers and AI coding agents (including OpenAI Codex and Antigravity) collaborate on SANKALPA. Read this file before planning, writing, reviewing, or committing any change.

---

## 1. Mission & Non-Negotiable Principles

1. **Local-First & Privacy-First:** User data lives locally in SQLite by default and remains fully usable offline. Sensitive entries (including private behavioral tracking) are encrypted and strictly isolated inside the Private Vault.
2. **Objective, Honest Data:** Prefer measurable automatic telemetry (e.g., Android `UsageStatsManager`) wherever technically feasible, paired with ultra-fast (<10-second) manual entry elsewhere. Missing data must never silently default to zero.
3. **Lightweight Modular Monolith:** Optimize for a single Ubuntu Linux laptop (`Intel i5-1334U`, ~14 GiB usable RAM) and an Android smartphone. Keep the stack boring, maintainable, and fast.
4. **Multi-User Ready Without Premature Complexity:** Start as a single-user local installation with a setup wizard, yet scope every domain query and table by `user_id` so future multi-user PostgreSQL deployment requires zero schema redesign.
5. **Milestone Gating:** Never implement code ahead of the active approved milestone. In **M0**, strictly zero application code, scaffolding, package manifests, or database files may be created.

---

## 2. Canonical Documentation Map

All eight root documents are the single source of truth and must remain mutually consistent:

| File | Primary Ownership |
| :--- | :--- |
| [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) | Engineering rules, tooling, security, testing, Git workflow |
| [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) | Product requirements (`M01`–`M10`), competitor research, NFRs |
| [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) | Technical feasibility, system diagrams, APIs, sync, offline, security |
| [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) | Normalized 27-table schema, ER diagram, `auth_sessions`, vault isolation, migrations |
| [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) | Formula `v1.0.0`, 10 category rubrics, anti-double-counting, gamification |
| [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) | Design tokens, navigation (`11` routes), layouts, accessibility |
| [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) | Milestone roadmap (`M0`–`M8`), acceptance criteria, risk register |
| [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md) | Active milestone status, research log, decisions, next steps |

**Documentation Sync Rule:** Whenever a change alters a route, table/column, API endpoint, scoring rule, milestone scope, or dependency, update the owning document(s) and `PROGRESS.md` in the same reviewable diff.

---

## 3. Planned Repository Layout (Starting in M1)

Do **not** create these directories during M0. Starting in M1, follow this modular monolith layout:

```text
SANKALPA/
├── AGENTS.md
├── SPEC.md
├── ARCHITECTURE.md
├── DATABASE.md
├── SCORING.md
├── UI_UX.md
├── PLANS.md
├── PROGRESS.md
├── backend/                     # FastAPI modular monolith (Python 3.12 pinned)
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/                 # Migrations with render_as_batch=True for SQLite
│   ├── app/
│   │   ├── main.py              # App factory, middleware, router mounting
│   │   ├── core/                # Config, DB session/pragmas, security, crypto, timezones
│   │   ├── modules/             # Strict domain slices matching M01–M10 + auth/sync/vault
│   │   │   ├── auth/
│   │   │   ├── command_centre/  # M01
│   │   │   ├── study/           # M02
│   │   │   ├── screen_time/     # M03
│   │   │   ├── nutrition/       # M04
│   │   │   ├── fitness/         # M05
│   │   │   ├── finance/         # M06
│   │   │   ├── habits/          # M07 (non-vault habits)
│   │   │   ├── vault/           # M07 (encrypted private_vault_entries)
│   │   │   ├── goals/           # M08
│   │   │   ├── scoring/         # M09 (formula engine & daily/category snapshots)
│   │   │   ├── analytics/       # M09 (trends, correlations, comparisons, gamification)
│   │   │   ├── reflections/     # M10
│   │   │   └── sync/            # Device pairing, batch ingestion, backup/export
│   │   └── models/              # Shared SQLAlchemy 2.0 Base & portable mixins
│   └── tests/                   # pytest unit, integration, API, and scoring golden tests
├── frontend/                    # React + TypeScript + Vite + Tailwind CSS v4 + Recharts + PWA
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── app/                 # Router, layout shell, providers, error boundaries
│   │   ├── components/          # Reusable dark UI primitives & Recharts wrappers
│   │   ├── features/            # Feature slices aligned with 11 UI routes
│   │   ├── lib/                 # API client, IndexedDB outbox, date/format helpers
│   │   └── styles/              # Tailwind v4 @import + @theme design tokens
│   └── tests/                   # Vitest unit/component tests + Playwright E2E
├── android/                     # Kotlin + Jetpack Compose + Room + WorkManager (M6+)
│   ├── app/
│   └── ...
└── scripts/                     # Local dev runner, safe SQLite backup & restore scripts
```

---

## 4. Coding Standards & Conventions

### 4.1 Python / Backend (`backend/`)
- **Runtime:** **Python `3.12` (pinned via `uv` or `pyenv` in M1 — approved per `OD-01`)** for predictable prebuilt wheels. Host currently ships `Python 3.14.4`.
- **No Hardcoded Targets (`OD-08`):** All personal scoring and domain targets must be read from `user_settings.targets_json` and remain user-editable—never hardcoded in service or scoring code. Seed defaults are configurable starting values only.
- **Frameworks:** FastAPI, Pydantic v2, SQLAlchemy 2.0 (`DeclarativeBase`, `Mapped[...]`, `mapped_column(...)`), Alembic (`render_as_batch=True`).
- **Data Types:**
  - Primary keys: `sqlalchemy.Uuid` (`uuid4`).
  - Money, nutrition grams/kcal, and scores: `Decimal` + `sqlalchemy.Numeric(p, s)` — **never** `float` for monetary values or persisted scores.
  - Timestamps: timezone-aware UTC `datetime` (`DateTime(timezone=True)`), converted using Python `zoneinfo.ZoneInfo` and persisted alongside logical `record_date` (`Date`).
  - JSON payloads: `sqlalchemy.JSON`.
- **SQLite Pragmas:** Configure on every connection via SQLAlchemy `connect` event listener: `PRAGMA foreign_keys = ON;`, `PRAGMA journal_mode = WAL;`, `PRAGMA busy_timeout = 5000;`, `PRAGMA synchronous = NORMAL;`.
- **Linting & Typing:** `ruff check`, `ruff format`, and `mypy --strict` must pass before merging.
- **Layering:** `router.py` (HTTP validation/status codes) → `service.py` (domain rules & transactions) → `repository.py` (SQLAlchemy queries, always filtered by `user_id`) → `models.py` / `schemas.py`. Routers never execute SQLAlchemy queries directly.

### 4.2 TypeScript / Frontend (`frontend/`)
- **Stack:** React 19, TypeScript (`strict: true`, no unchecked `any`), Vite, Tailwind CSS v4 (`@tailwindcss/vite`, CSS-first `@theme` tokens — no `tailwind.config.js`), Recharts (`>=2.15`), `vite-plugin-pwa`.
- **Components:** Functional components only; colocate feature hooks/types inside `src/features/<feature>/`.
- **Data Formatting:** Use `tabular-nums` (`JetBrains Mono`) for all numeric metrics, timers, currency, and scores.
- **Validation & Resilience:** Always handle loading, empty, error, and offline states gracefully; never show raw stack traces to the user.
- **Theme Scope (`OD-09`):** Dark-only Obsidian theme for v1.0 (CSS custom properties remain tokenized so a light theme can be added post-v1 without component refactoring).
- **Linting:** ESLint + Prettier + `tsc --noEmit` must pass.

### 4.3 Kotlin / Android (`android/`, Milestone M6+)
- **Target:** `minSdk = 29` (Android 10) to use non-deprecated `UsageEvents.Event.ACTIVITY_RESUMED` / `ACTIVITY_PAUSED`. Distributed as a **personal sideloaded APK** for v1.0 (`OD-04`), syncing over **Tailscale HTTPS** (`OD-03`).
- **Stack:** Kotlin, Jetpack Compose, Coroutines/Flow, Room (offline cache/outbox), WorkManager (deferrable background sync).
- **Formatting:** `ktlint` compliance; no hardcoded LAN server IPs or bearer tokens in source control.
- **Privacy:** Never request `AccessibilityService` or read notification/screen content when `UsageStatsManager` suffices.

---

## 5. Architecture Guardrails (Anti-Overengineering)

**Explicitly Prohibited in v1.0** unless formally approved via a plan revision:
- Microservices or separate deployable services per module.
- Kubernetes, Docker Swarm, or complex orchestration layers.
- Redis, Celery, RabbitMQ, Kafka, or external message brokers (use FastAPI background tasks / APScheduler in-process if needed, or OS cron/systemd timer for backups).
- Unnecessary AI/LLM frameworks, vector databases, or cloud inference APIs.
- Heavy ORMs or GraphQL layers when typed REST + OpenAPI already cover all clients cleanly.

**Module Boundary Rules:**
- Cross-module reads go through the target module's public `service.py` interface, **never** by importing another module's internal `repository.py` or `models.py` directly (except the Scoring Engine reading typed daily summary DTOs).
- `vault` (`M07` private entries) is strictly isolated: **no** analytics, dashboard, command centre, export, or scoring service may decrypt or read `private_vault_entries` unless the user explicitly unlocks the vault and opts into a specific anonymized boolean signal (OFF by default; explicit opt-in per [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) `SC-03` / `OD-07`).

---

## 6. Security & Privacy Engineering Rules

1. **Passwords & Vault Passcode:** Hash with **Argon2id** (`argon2-cffi`) at or above OWASP baseline (`memory_cost=19456` KiB, `time_cost=2`, `parallelism=1`). Never use MD5, SHA-1, SHA-256 without KDF, or plain `bcrypt` for new code.
2. **Private Vault Encryption & At-Rest Posture (`OD-02` / `R-06` M1 Amendment):** The current Ubuntu host root partition (`/dev/nvme0n1p7`) is unencrypted `ext4`; preserve the existing installation (no in-place LUKS conversion). Apply owner-only filesystem permissions (`0o700` on `backend/data/`, `0o600` on SQLite files) while clearly distinguishing OS permissions from actual encryption at rest. Evaluate `gocryptfs` or equivalent user-space encrypted storage **before** implementing the Private Vault (kept out of M1). Do not store sensitive personal records in plaintext. When implemented in M2, Private Vault payloads use application-layer **AES-256-GCM** (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`) with a fresh 12-byte random nonce (`os.urandom(12)`) per write and Associated Authenticated Data (`user_id` + `entry_id`). Never reuse a nonce with the same key.
3. **Zero Secrets in Repo or Logs:** Never commit `.env` files, private keys, JWT secrets, device tokens, SQLite databases, backups, or decrypted vault samples. Redact sensitive fields and `Authorization` headers in all structured logs.
4. **Tenant Isolation:** Every domain table (except `users` and `scoring_formula_versions`) carries a non-null `user_id` FK. Every repository query MUST include `.where(Model.user_id == current_user_id)`.
5. **Parameterized Queries Only:** Use SQLAlchemy bound parameters exclusively; never interpolate user input into SQL strings.
6. **Safe SQLite Backups:** Never copy a live WAL-mode `.db` file using `cp` or `shutil.copy`. Always use Python `sqlite3.Connection.backup()` followed by `PRAGMA quick_check;`.
7. **Input & API Safety:** Validate all request payloads via Pydantic v2 with explicit max lengths, numeric bounds, and enum constraints. Bind local dev servers to `127.0.0.1` by default; expose on LAN only when explicitly configured for Android sync.
8. **Data Sovereignty:** Support complete JSON/CSV export (excluding encrypted vault plaintext unless explicitly unlocked and requested) and clean account/vault deletion (`ON DELETE CASCADE` + explicit vacuum/overwrite).

---

## 7. Testing Standards

| Layer | Tooling | Mandatory Requirements |
| :--- | :--- | :--- |
| Backend unit & API | `pytest` + `httpx` | Test service logic, repository `user_id` isolation, validation errors, auth/vault locking, and migrations on a temp SQLite DB |
| Scoring engine | `pytest` golden tests | Deterministic fixtures for all 10 categories, missing data states, rest exemptions, boundary clamping (`0`–`10`), and formula version immutability |
| Frontend unit/component | `Vitest` + React Testing Library | Forms, quick-log flows, score ring/coverage rendering, vault locked-state masking, offline queue enqueue/replay |
| End-to-end | `Playwright` (M8 / key flows) | Setup wizard, login, quick-log study/expense/habit, score recalculation, vault unlock/lock |
| Android companion | JUnit + Robolectric / WorkManager test lib (M6–M7) | Midnight event splitting, `ACTIVITY_RESUMED`/`ACTIVITY_PAUSED` pairing, Room outbox idempotency, retry backoff |

**Testing Rule:** No feature or bug fix is complete without passing relevant automated tests. Do not weaken assertions to make a failing test pass.

---

## 8. Git & Review Workflow

- **Branches:** Keep `master`/`main` releasable. Work on feature or milestone branches: `milestone/m1-foundation`, `feat/m2-study-tracker`, `fix/m4-missing-data-norm`.
- **Commit Format:** Conventional Commits (`docs:`, `feat:`, `fix:`, `refactor:`, `test:`, `chore:`).
  - Example: `docs(m0): add initial product, architecture, and database specs`
- **Review Before Commit:** Always inspect `git status` and `git diff` before staging or committing. **Never** create a commit without user review/approval in M0 or before milestone sign-off.
- **No Destructive Git Commands:** Never run `git reset --hard`, `git push --force`, `git clean -fd`, or delete branches/databases without explicit user approval.
- **Milestone Tags:** After user acceptance of a milestone, tag the checkpoint (`m0-complete`, `m1-complete`, ..., `v1.0.0`).

---

## 9. Agent Conduct Checklist

Before ending any turn or milestone:
1. Did you stay strictly within the active milestone scope?
2. Did you avoid adding unapproved dependencies or architectural complexity?
3. Are all factual claims grounded in verified official documentation or observed repo state?
4. Are assumptions and unresolved decisions clearly surfaced instead of silently decided?
5. Are all affected markdown docs and `PROGRESS.md` consistent?
6. Did you report exact verification commands run and their actual outcomes?
