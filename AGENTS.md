# AGENTS.md — SANKALPA Engineering & Collaboration Rules

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Current Milestone:** M5 — Analytics, Trends, Correlations & Gamification (**completed & integrated on `master` @ `82a59e9b7d7fdf235238874c1d0a39337d9c73c6`**, docs @ `9609a3d`). M6 — Desktop Experience, Backups, Export, Account Self-Service & Read-Only PWA (**implemented, security-hardened & verified on `milestone/m6-desktop-sovereignty-pwa` — [M6_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M6_PLAN.md), zero DB migrations, awaiting explicit approval to integrate**). M0 (`m0-complete` @ `af0b0e8`), M1 (`milestone/m1-foundation` @ `26f243e`), M2 (`m2-complete` preserved unchanged @ `d84a02d`), M3 (`milestone/m3-dashboard-calendar` @ `25861e5`, integrated @ `51118b8`), M4 (`milestone/m4-scoring-reflection` @ `85574d8`, integrated @ `619528f`), and M5 (`milestone/m5-analytics-gamification` @ `e114084`, integrated @ `82a59e9`) remain preserved and untouched. M6 adds single-origin SPA serving (`backend/app/core/static_spa.py`), online SQLite backups + CLI-only restore (`modules/backups/`, `cli/{backup,restore}.py`, multi-user admin authz, persisted `sha256_ok` & live file validation), Decimal-exact/float-preserving/formula-safe exports (`modules/exports/`), account self-service (`/auth/change-password`, `/auth/sessions*`, `DELETE /account`), self-hosted fonts (`@fontsource/inter`, `@fontsource/jetbrains-mono`), `vite-plugin-pwa@2.0.0` strictly read-only PWA (`sankalpa-readonly-api-v1`, fail-closed private query normalization, bootstrap/pre-login/pre-setup/logout/expiry/delete & `hide_private_mode` scoring purge), reorganized non-nested Settings UI, and Ubuntu desktop packaging (`packaging/linux/*` with `/usr/bin/env` override, `scripts/{sankalpa-desktop,install_desktop,uninstall_desktop}.sh` with PID+starttime verification, `0600` PID file, loopback enforcement & foreign-port detection). Hardening verified on M6 branch: `149` pytest, `79` Vitest (`18` files), ruff/ruff-format (`144` files)/mypy strict (`144` files), eslint (`0` errors, `1` pre-existing warning)/prettier/tsc/vite build (`474ms`, `PWA v2.0.0`), Alembic single head `0004_gamification_events`, self-contained DELETE-mode backups + `immutable=1` verify/restore (sidecars rejected), CLI backup/tamper/restore drill, real Chrome `159.0.8154.58` CDP SW/purge/mobile checks (`0` errors, `0` external fonts, `390/390`), real `backend/data/sankalpa.db` untouched. **NOT merged, pushed, or tagged.** Platform Architecture Revision v2.0 (`ARD-01`–`ARD-15` & `Q1`–`Q12`) **approved `2026-12-21`**.  
> **Last Updated:** 2026-12-24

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

All root documents below are the single source of truth and must remain mutually consistent:

| File | Primary Ownership |
| :--- | :--- |
| [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) | Engineering rules, tooling, security, testing, Git workflow |
| [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) | Approved ARD record (`ARD-01`–`ARD-15`, with rationale & consequences), table-count reconciliation, M1 UX gap audit |
| [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) | Platform v2.0 product requirements (`P01`–`P12`), competitor research, NFRs |
| [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) | Technical feasibility, system diagrams, APIs, validation/rebuild/recovery pipelines, sync, security |
| [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) | Approved `25`-table hybrid schema (`22` `ARD-01`–`08` base + `2` `ARD-10` + `1` `ARD-13`), ER diagram, vault isolation, linear migration sequence |
| [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) | Configurable Scoring `v2.0.0` (`ARD-05` 8 conditions, `ARD-09` `range_tiers`) + historically preserved `v1.0.0` baseline |
| [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) | Obsidian dark-only tokens (`OD-09`), Core System vs Workspaces nav, calendars, auth recovery, WCAG 2.1 AA |
| [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) | Milestone roadmap (`M0`–`M8`), `ARD-08` M1 gate, acceptance criteria, risk register (`R-01`–`R-24`) |
| [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md) | Active milestone status, approved ARD (`ARD-01`–`ARD-15`), `Q1`–`Q12`, & OD logs, next steps |
| [M1_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M1_PLAN.md) | Executed M1 foundation plan (preserved checkpoint record) |
| [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md) | Executed 8-stage M2 Core Platform Engine plan (tagged `m2-complete` at `d84a02d`; integrated on `master` @ `66ec757`) |
| [M5_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M5_PLAN.md) | Executed M5 Analytics, Trends, Correlations & Gamification plan (`milestone/m5-analytics-gamification` @ `e114084`; integrated on `master` @ `82a59e9`) |
| [M6_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M6_PLAN.md) | Executed M6 Desktop Experience, Online Backups/CLI Restore, JSON/CSV Export, Account Self-Service & Read-Only PWA plan (`milestone/m6-desktop-sovereignty-pwa`, zero DB migrations, verified & awaiting integration approval) |
| [docs/ACCOUNT_RECOVERY.md](file:///home/anmol-gupta/Projects/SANKALPA/docs/ACCOUNT_RECOVERY.md) | Account recovery runbook: always-available offline local CLI (`backend/app/cli/recover_account.py`), WAL-aware backup, M1/M2 schema compatibility, and optional M2 Resend email recovery (`ARD-13`, `EMAIL_RECOVERY_ENABLED=false` default) |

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
├── docs/
│   └── ACCOUNT_RECOVERY.md      # Local CLI & optional M2 Resend email recovery runbook
├── backend/                     # FastAPI modular monolith (Python 3.12 pinned)
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/                 # Migrations with render_as_batch=True (0001 -> 0002a -> 0002b -> 0003..0005 + gated vault)
│   ├── app/
│   │   ├── main.py              # App factory, middleware, router mounting
│   │   ├── cli/
│   │   │   ├── recover_account.py # Local-only emergency account recovery CLI (M1)
│   │   │   ├── backup.py        # M6: SQLite online backup CLI (sqlite3.backup + quick_check)
│   │   │   └── restore.py       # M6: safe CLI-only restore workflow (pre_restore safety copy)
│   │   ├── core/                # Config, DB session/pragmas, security, crypto, email [optional Resend via httpx, ARD-13], timezones
│   │   ├── modules/             # Core Platform domain slices (ARD-01..ARD-07)
│   │   │   ├── auth/            # M1: identity, Argon2id, JWT, auth_sessions
│   │   │   ├── settings/        # M1+: user_settings, configurable scoring coverage & privacy
│   │   │   ├── workspaces/      # M2: user-created workspaces, categories, 1-level subcategories
│   │   │   ├── trackers/        # M2: tracker builder, 10-type field validator, entries CRUD
│   │   │   ├── templates/       # M2: 10 system starter templates + user custom templates
│   │   │   ├── calendar/        # M2–M3: tracker_daily_summaries upsert/rebuild, views, day flags
│   │   │   ├── dashboard/       # M2–M3: dashboard_widgets (add/remove/pin/reorder/sm/md/lg)
│   │   │   ├── scoring/         # M4: Formula v1.0.0 (preserved) + v2.0.0 declarative engine
│   │   │   ├── reflections/     # M4: core daily/weekly/monthly reflections
│   │   │   ├── analytics/       # M5: read-only trends, breakdown, comparisons, Pearson r (n >= 14)
│   │   │   ├── gamification/    # M5: decoupled append-only XP ledger, levels, streaks, achievements
│   │   │   ├── backups/         # M6: online SQLite backup, SHA-256 manifest, retention
│   │   │   ├── exports/         # M6: Decimal-exact JSON & formula-safe CSV ZIP export
│   │   │   ├── telemetry/       # M8: tracked_apps, app_usage connector (connector_key)
│   │   │   ├── sync/            # M8: device pairing, batch ingestion, sync outbox
│   │   │   └── vault/           # Gated on ARD-07 / R-06 (strictly isolated private_vault_entries)
│   │   └── models/              # Shared SQLAlchemy 2.0 Base, UTCDateTime & registry
│   └── tests/                   # pytest unit, integration, API, validator & scoring golden tests
├── frontend/                    # React + TypeScript + Vite + Tailwind CSS v4 + Recharts + PWA
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── app/                 # Router, Obsidian shell, Core vs Workspaces nav, providers
│   │   ├── components/          # Reusable dark UI primitives, ScoreRing & Recharts wrappers
│   │   ├── features/            # auth, settings, onboarding, dashboard, workspaces, trackers,
│   │   │                        # templates, calendar, daily, analytics, vault (gated), telemetry
│   │   ├── lib/                 # API client (Web Locks refresh), read-only cache (M6), helpers
│   │   └── styles/              # Tailwind v4 @import + @theme design tokens
│   └── tests/                   # Vitest unit/component tests + Playwright E2E (M7)
├── android/                     # Kotlin + Jetpack Compose + Room + WorkManager (M8)
│   ├── app/
│   └── ...
├── packaging/linux/             # M6: systemd --user unit, backup timer & GNOME .desktop templates
└── scripts/                     # Local dev runner, desktop launcher & install/uninstall scripts
```

---

## 4. Coding Standards & Conventions

### 4.1 Python / Backend (`backend/`)
- **Runtime:** **Python `3.12` (pinned via `uv` or `pyenv` in M1 — approved per `OD-01`)** for predictable prebuilt wheels. Host currently ships `Python 3.14.4`.
- **No Hardcoded Targets (`OD-08` / `ARD-05`):** All personal scoring targets and coverage thresholds (`user_settings.scoring_min_coverage_pct`, `user_settings.targets_json`, per-tracker `scoring_config_json`) must be user-editable — never hardcoded in service or scoring code. Seed defaults are configurable starting values only.
- **Declarative Rules & Dynamic Validation Only:** Every `tracker_entries.values_json` payload must be validated at runtime against its active `tracker_fields` definitions via strict Pydantic v2 logic (exact `Decimal`, payload caps, no user regex). Both universal tracking modes (`manual_input` and `yes_no` per `ARD-15`) evaluate target conditions (`lt`, `lte`, `gt`, `gte`, `eq`, `neq`) and scoring rules using **only** whitelisted declarative Python rules — **never** execute user-provided code, `eval()`, or `exec()`.
- **Non-Destructive Lifecycle & Rebuildable Summaries:** Archiving workspaces, categories, trackers, or fields uses `is_archived = true` and must never delete historical `tracker_entries`, `tracker_daily_summaries`, or `tracker_score_snapshots`. `field_key` is immutable once an entry exists. Materialized `tracker_daily_summaries` rows must remain 100% deterministically rebuildable from canonical records.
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
- **Core System vs. User-Created Workspaces:** User-created modules live strictly inside `/w/:slug` (`workspaces`). Enforce a reserved core-slug blocklist (`calendar`, `daily`, `analytics`, `trackers`, `settings`, `vault`, `telemetry`, `login`, `setup`, `forgot-password`, `reset-password`, `w`, `api`, `health`, `new`) so user workspaces can never shadow Core System routes.
- **`vault` Isolation (`ARD-07` / `R-06`):** `private_vault_entries` remains gated pending encrypted-storage evaluation (`gocryptfs` or equivalent). **No** tracker, workspace, template, calendar heatmap, dashboard widget, analytics, export, or scoring service may decrypt or read `private_vault_entries` unless the user explicitly unlocks the vault and opts into the anonymized boolean signal (OFF by default; explicit opt-in per [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) `SC-03` / `OD-07`).

---

## 6. Security & Privacy Engineering Rules

1. **Passwords & Vault Passcode:** Hash with **Argon2id** (`argon2-cffi`) at or above OWASP baseline (`memory_cost=19456` KiB, `time_cost=2`, `parallelism=1`). Never use MD5, SHA-1, SHA-256 without KDF, or plain `bcrypt` for new code.
2. **Private Vault Encryption & At-Rest Posture (`OD-02` / `R-06` M1 Amendment / `Q9`):** The current Ubuntu host root partition (`/dev/nvme0n1p7`) is unencrypted `ext4`; preserve the existing installation (no in-place LUKS conversion). Apply owner-only filesystem permissions (`0o700` on `backend/data/`, `0o600` on SQLite files) while clearly distinguishing OS permissions from actual encryption at rest. Evaluate `gocryptfs` or equivalent user-space encrypted storage **independently** without blocking M1 sign-off or M2 planning (`Q9`), and keep the Private Vault out of M1/M2 until approved. Do not store sensitive personal records in plaintext. When implemented after the `ARD-07` / `R-06` encrypted-storage gate, Private Vault payloads use application-layer **AES-256-GCM** (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`) with a fresh 12-byte random nonce (`os.urandom(12)`) per write and Associated Authenticated Data (`user_id` + `entry_id`). Never reuse a nonce with the same key.
3. **Zero Secrets in Repo or Logs:** Never commit `.env` files, private keys, JWT secrets, `RESEND_API_KEY` (or any email-provider credentials), raw password-reset tokens, device tokens, SQLite databases, backups, or decrypted vault samples. Redact sensitive fields, reset tokens, API keys, and `Authorization` headers in all structured logs. Build password-reset URLs strictly from configured `APP_PUBLIC_BASE_URL` — never from request `Host`/`Origin`/`X-Forwarded-Host` headers.
4. **Tenant & Cross-FK Ownership Isolation:** Every tenant table (except `users`, `scoring_formula_versions`, and global `system_starter` rows in `tracker_templates`) carries a non-null `user_id` FK (`ON DELETE CASCADE`). Every repository query MUST include `.where(Model.user_id == current_user_id)`, **and** services MUST verify ownership of every referenced FK (`workspace_id`, `category_id`, `parent_category_id`, `tracker_id`, widget target IDs) to prevent IDOR.
5. **Parameterized Queries Only:** Use SQLAlchemy bound parameters exclusively; never interpolate user input into SQL strings.
6. **Safe SQLite Backups:** Never copy a live WAL-mode `.db` file using `cp` or `shutil.copy`. Always use Python `sqlite3.Connection.backup()` followed by `PRAGMA quick_check;`.
7. **Input & API Safety:** Validate all request payloads via Pydantic v2 with explicit max lengths, numeric bounds, and enum constraints. Bind local dev servers to `127.0.0.1` by default; expose on LAN only when explicitly configured for Android sync.
8. **Data Sovereignty:** Support complete JSON/CSV export (excluding encrypted vault plaintext unless explicitly unlocked and requested) and clean account/vault deletion (`ON DELETE CASCADE` + explicit vacuum/overwrite).

---

## 7. Testing Standards

| Layer | Tooling | Mandatory Requirements |
| :--- | :--- | :--- |
| Backend unit & API | `pytest` + `httpx` | Test service logic, repository `user_id` & cross-FK isolation, validation errors, auth/password-reset security (anti-enumeration, single-use, session revocation, log redaction), vault locking, and migrations on a temp SQLite DB |
| Scoring & rating engine | `pytest` golden tests | Deterministic fixtures for custom trackers & 8 approved declarative rules (incl. `range_tiers`), `v1.0.0` preservation, missing data neutrality, rest exemptions, boundary clamping, and formula version immutability |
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
- **Milestone Tags & `ARD-08` Gate:** After user acceptance of a milestone, tag the checkpoint (`m0-complete`, `m1-complete`, ..., `v1.0.0`). M0 (`m0-complete` @ `af0b0e8`), M1 & M2 (`m2-complete` preserved unchanged @ `d84a02d`, integrated @ `66ec757`), M3 (`milestone/m3-dashboard-calendar` preserved @ `25861e5`, integrated @ `51118b8`), M4 (`milestone/m4-scoring-reflection` preserved @ `85574d8`, integrated @ `619528f`), and M5 (`milestone/m5-analytics-gamification` preserved @ `e114084`, integrated @ `82a59e9`) are integrated on `master`. Do **NOT** create M3/M4/M5 tags, delete branches, push, or begin M6 until the user grants explicit approval.

---

## 9. Agent Conduct Checklist

Before ending any turn or milestone:
1. Did you stay strictly within the active milestone scope?
2. Did you avoid adding unapproved dependencies or architectural complexity?
3. Are all factual claims grounded in verified official documentation or observed repo state?
4. Are assumptions and unresolved decisions clearly surfaced instead of silently decided?
5. Are all affected markdown docs and `PROGRESS.md` consistent?
6. Did you report exact verification commands run and their actual outcomes?
