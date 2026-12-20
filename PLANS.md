# PLANS.md — SANKALPA Milestone Roadmap & Execution Strategy

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Strategy:** Milestone-Gated Vertical Slices (Solo Developer, CPU-Only Ubuntu Laptop + Android)  
> **Last Updated:** 2026-12-21  
> **Related Docs:** [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) · [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md)

---

## 1. Delivery Philosophy

- **Vertical Slices:** Every milestone delivers a working, tested, runnable increment—never months of disconnected plumbing.
- **No Premature Complexity:** Avoid microservices, Redis, Kubernetes, or heavy frameworks across all milestones `M0`–`M8`.
- **Gate Discipline:** Do not begin `M(n+1)` until `M(n)` meets all Acceptance Criteria, passes tests, has its Git checkpoint reviewed, and is approved.

---

## 2. Milestone Dependency Graph

```mermaid
flowchart LR
    M0["M0: Research &\nArchitecture"] --> M1["M1: Foundation &\nCore App"]
    M1 --> M2["M2: Study, Tasks,\nGoals & Habits"]
    M2 --> M3["M3: Finance, Nutrition\n& Fitness"]
    M3 --> M4["M4: Scoring Engine &\nReflections"]
    M4 --> M5["M5: Analytics &\nIntelligence"]
    M1 --> M6["M6: Android Companion &\nScreen Time"]
    M5 --> M7["M7: Notifications, PWA\nOffline & Sync"]
    M6 --> M7
    M7 --> M8["M8: Security, Testing &\nRelease Prep"]
```

---

## 3. Milestone Specifications (`M0`–`M8`)

---

### M0: Research and Architecture
- **Status:** Completed (`af0b0e8`, tag `m0-complete`)
- **Scope:** Technical feasibility validation (Android, Web, Backend, Sync, Security), competitor & market analysis, complete product requirements (`M01`–`M10`), modular monolith architecture, 26-table baseline relational schema (expanded to 27 tables with `auth_sessions` in M1), scoring methodology (`v1.0.0`), UI/UX design system, and milestone roadmap. Strictly **zero** application code.
- **Dependencies:** None (all 9 decisions `OD-01`–`OD-09` approved on `2026-12-21`).
- **Deliverables:** All 8 root documentation files (`AGENTS.md`, `SPEC.md`, `ARCHITECTURE.md`, `DATABASE.md`, `SCORING.md`, `UI_UX.md`, `PLANS.md`, `PROGRESS.md`).
- **Acceptance Criteria:** All 10 M0 criteria verified; cross-document consistency, Mermaid, and link audit passed; all decisions `OD-01`–`OD-09` resolved and recorded.
- **Testing Requirements:** Cross-document consistency check (modules, category keys, `data_status`, 26 baseline tables, 11 routes, milestones, decisions, Mermaid syntax, internal links).
- **Git Checkpoint:** Committed at `af0b0e825ce7cf4af3ffb70a5acf8bc62cc6ec4b` and tagged `m0-complete`.

---

### M1: Project Foundation and Core Application
- **Status:** In Progress (Branch `milestone/m1-foundation`)
- **Scope:** Scaffold `backend/` (FastAPI, SQLAlchemy 2.0 LTS, Alembic with `render_as_batch=True`, SQLite WAL + pragmas + owner-only `0o700`/`0o600` permissions, 5 core tables: `users`, `auth_sessions`, `user_settings`, `daily_records`, `scoring_formula_versions` + `v1.0.0` seed) and `frontend/` (React 19, TypeScript strict, Vite, Tailwind CSS v4 `@theme` Obsidian tokens, Recharts base wrapper, collapsible sidebar shell with all 11 routes stubbed cleanly, `Cmd/Ctrl+K` shell, mobile bottom nav). First-run setup wizard, Argon2id auth, JWT access token + persistent server-side `auth_sessions` hashed opaque `HttpOnly` refresh cookie (rotation, persistent logout revocation, expiry, family-wide reuse detection), sample-data Dashboard placeholder (`/`), and live Settings base page (`/settings`). Private Vault and other 9 modules remain strictly out of M1 scope.
- **Dependencies:** `M0` completed (`m0-complete`), `M1_PLAN.md` approved with Amendments A–E (`OD-01` Python `3.12` pinned, `OD-02` / `R-06` disk-security amendment, and `OD-09` Dark-only Obsidian UI locked).
- **Deliverables:**
  - Runnable backend (`uvicorn app.main:create_app --factory` on `127.0.0.1`) with `/api/v1/health`, `/api/v1/setup/*`, `/api/v1/auth/*`, `/api/v1/settings`.
  - Runnable frontend (`npm run dev` / `npm run build`) with complete dark shell, responsive navigation, `/` sample-data Command Centre skeleton, and live `/settings`.
  - Initial Alembic migration creating 5 core tables + `scripts/dev.sh` local runner.
- **Acceptance Criteria:**
  - Fresh SQLite DB migrates cleanly via `alembic upgrade head` (and `downgrade base` round-trips).
  - Setup wizard creates primary user with Argon2id hash; login, persistent rotating refresh, reuse detection, expiry, and persistent logout work; unauthenticated `/api/v1/settings` returns `401`.
  - `PRAGMA foreign_keys` verified `1`, `PRAGMA journal_mode` verified `wal`, and owner-only permissions (`0o700`/`0o600`) verified on file-backed SQLite paths.
  - Zero TypeScript, ESLint, Prettier, Ruff, or mypy errors.
- **Testing Requirements:** `pytest` auth (incl. rotation, reuse detection, persistent logout, expiry), tenant scoping, pragma & file-permission verification, error envelope, and migration round-trip tests; `Vitest` shell, auth flow, sample dashboard, and settings tests.
- **Git Checkpoint:** Branch `milestone/m1-foundation` → review → merge → tag `m1-complete`.

---

### M2: Study, Tasks, Goals and Habits
- **Scope:** Implement **M02 Study & Work Tracker** (`/study`: `study_tasks`, `study_sessions`, persistent focus timer, DSA accuracy tracking, revision queue), **M08 Goals & Planning** (`/goals`: `goals`, `goal_logs`, 4-horizon hierarchy, daily pinning), and **M07 Habit & Private Tracker** (`/habits`: `habits`, `habit_logs`, 30-day matrix, Habit Strength %, **plus** strictly isolated AES-256-GCM **Private Vault** `private_vault_entries` with passcode setup, unlock/lock, auto-lock TTL, `Hide Private Mode`, blur-on-hidden, and independent wipe).
- **Dependencies:** `M1`.
- **Deliverables:** Backend modules `study`, `goals`, `habits`, `vault` + Alembic migration + frontend pages `/study`, `/goals`, `/habits` + quick-log modals wired into `Cmd/Ctrl+K`.
- **Acceptance Criteria:**
  - Focus timer survives page reloads via `started_at_utc`.
  - Circular `parent_goal_id` references rejected.
  - Archiving a habit retains all historical `habit_logs`.
  - Inspecting raw SQLite rows of `private_vault_entries` reveals zero plaintext; locked endpoints return `423 Locked`; `Cmd/Ctrl+K` and `/` never leak vault metadata.
- **Testing Requirements:** `pytest` CRUD, cycle prevention, DSA accuracy calculation, AES-256-GCM round-trip + wrong-key/tampered-AAD rejection + nonce uniqueness tests; `Vitest` timer, habit matrix, and vault locked-state masking tests.
- **Git Checkpoint:** Branch `milestone/m2-study-goals-habits` → review → tag `m2-complete`.

---

### M3: Finance, Nutrition and Fitness
- **Scope:** Implement **M06 Finance Tracker** (`/finance`: `expenses`, `budgets`, `zero_spend_confirmed`, exact `Decimal` math, burn rate, `need`/`want`/`impulse`), **M04 Nutrition Tracker** (`/nutrition`: `meals`, templates, `hydration_logs`, quick `+250ml/+500ml/+1L`, macro bands), and **M05 Fitness & Recovery** (`/fitness`: `workouts`, `sleep_records` with wake-date attribution, `body_metrics`, rest-day toggle, 7-day rolling weight average).
- **Dependencies:** `M2` (or `M1`, sequenced after `M2` for focused velocity).
- **Deliverables:** Backend modules `finance`, `nutrition`, `fitness` + Alembic migration + frontend pages `/finance`, `/nutrition`, `/fitness` + quick-log modals wired into `Cmd/Ctrl+K`.
- **Acceptance Criteria:**
  - All currency/macro math uses `Decimal` (`Numeric`); `0.10 + 0.20 == 0.30` verified.
  - Zero-spend confirmation persists cleanly in `daily_records`.
  - Midnight-crossing sleep duration computes accurately in minutes.
  - Logging a meal template or water increment requires `<= 2` interactions.
- **Testing Requirements:** `pytest` `Decimal` precision, budget burn-rate edge cases, sleep timezone/DST-safe math, rest-day toggling, negative input rejection; `Vitest` quick-log UX tests.
- **Git Checkpoint:** Branch `milestone/m3-finance-nutrition-fitness` → review → tag `m3-complete`.

---

### M4: Scoring Engine
- **Scope:** Implement **M09 Scoring Engine** (Formula `v1.0.0`, all 10 categories, anti-double-counting rules, `normalize_active` missing-data policy, `Work Accuracy Index`, `14-day Consistency Index`, `daily_scores`, `category_scores` immutable snapshots), **M10 Review & Reflection** (`reflections` daily/weekly/monthly, missed-target reason tagging, honesty check feeding Cat 10), wire `/daily` & `/daily/:date`, and wire live KPIs + Score Ring + Quick Actions onto `/` (**M01 Command Centre**).
- **Dependencies:** `M2`, `M3` (`SC-01`–`SC-06` approved in M0; ensure `/settings` exposes full editing for **all personal targets** with zero hardcoded thresholds per `OD-08`, and `partial` categories render a visible `partial` badge per `OD-06`).
- **Deliverables:** Backend modules `scoring`, `reflections`, `command_centre` + Alembic migration + full `/daily/:date` and `/` views + `/settings` target editor.
- **Acceptance Criteria:**
  - Changing targets in `/settings` applies forward-only; previous days keep original `target_snapshot_json`.
  - Missing data never computes silently as `0/10`; days with `< 5/10` active categories show `In Progress` (`is_valid_day = false`).
  - Category 10 uses orthogonal meta-discipline inputs only (never averages Cats 1–9).
  - Command Centre `/` loads p95 `< 150ms` locally with zero vault leakage.
- **Testing Requirements:** Comprehensive `pytest` **golden scoring test suite** covering every category formula, boundary clamping (`0`–`10`), missing/partial/`rest_exempt` states, worked examples from `SCORING.md`, and forward-only recalculation immutability.
- **Git Checkpoint:** Branch `milestone/m4-scoring-reflections` → review → tag `m4-complete`.

---

### M5: Analytics and Performance Intelligence
- **Scope:** Implement **M09 Analytics & Gamification** (`/analytics`: 7/30/90-day trend lines with honest missing-day gaps, 10-axis radar period comparisons, 90-day heatmap calendar, pairwise **Pearson `r` correlation explorer** guarded by `n >= 14`, weekly/monthly reflection summaries, and `gamification_events` XP/level/non-punishing streak/achievement engine).
- **Dependencies:** `M4`.
- **Deliverables:** Backend `analytics` module + Alembic migration + full `/analytics` page with Recharts visualizations + subtle XP/streak chip on `/`.
- **Acceptance Criteria:**
  - Correlations with `n < 14` return `Insufficient data` instead of spurious coefficients.
  - Weekly/monthly review views auto-populate accurate stats and missed-target reason counts.
  - Gamification awards XP idempotently (no double-awarding on repeated recalculations) and never mutates `total_score`.
- **Testing Requirements:** `pytest` Pearson `r` numerical accuracy tests (known vectors + constant arrays + small `n`), streak grace-token logic, idempotent XP awards; `Vitest` chart empty-state & period comparison rendering.
- **Git Checkpoint:** Branch `milestone/m5-analytics-intelligence` → review → tag `m5-complete`.

---

### M6: Android Companion and Screen-Time Integration
- **Scope:** Build **M03 Digital Discipline** backend (`tracked_apps`, `app_usage`, `sync_devices`, `sync_batches`, `/screen-time` UI with manual fallback + stale-sync indicator) AND native **Android Kotlin Companion** (`minSdk = 29`, Jetpack Compose, `PACKAGE_USAGE_STATS` onboarding, `UsageStatsManager.queryEvents()` local midnight aggregation, Room local history persistence, app classifier UI, manual "Sync Now" + QR/token pairing against `/api/v1/sync/app-usage`).
- **Dependencies:** `M1` (parallelizable after M1, typically started after M5 to keep focus sharp).
- **Deliverables:** Backend `screen_time` + device-pairing endpoints + `/screen-time` web page + personal **sideloaded Android APK** (`OD-04`) configured for **Tailscale HTTPS** (`OD-03`) in `android/`.
- **Acceptance Criteria:**
  - `ACTIVITY_RESUMED` / `ACTIVITY_PAUSED` paired accurately across local midnight boundaries (no deprecated `MOVE_TO_FOREGROUND` calls).
  - Pre-seeded defaults for Instagram, Snapchat, YouTube, and Gaming classification.
  - Uploading the same `client_batch_id` twice produces zero duplicate `app_usage` rows.
  - Revoking a device token in `/settings` immediately rejects uploads with `401`.
  - M09 `digital_discipline` updates automatically upon sync.
- **Testing Requirements:** Backend `pytest` idempotent upsert, manual fallback uniqueness, token revocation tests; Android JUnit tests for midnight event clipping, overlapping resume/pause edge cases, and OS retention fallback.
- **Git Checkpoint:** Branch `milestone/m6-android-screentime` → review → tag `m6-complete`.

---

### M7: Notifications and Synchronization
- **Scope:** Complete automated offline-first sync on both clients: Android **WorkManager** periodic + expedited background sync, retry/backoff, optional `NsdManager` discovery + Tailscale HTTPS setup guide, battery-optimization checklist; Web **PWA** (`vite-plugin-pwa` offline app shell + IndexedDB mutation outbox + conflict notice UI); opt-in local reminders (Android habit/evening reflection notifications, respecting quiet hours and never revealing Private Vault labels).
- **Dependencies:** `M5`, `M6`.
- **Deliverables:** WorkManager background scheduler, PWA manifest + service worker + IndexedDB outbox, conflict-resolution tests, notification preferences & quiet hours in `/settings`.
- **Acceptance Criteria:**
  - Airplane-mode Android usage survives 3+ days offline in Room and syncs cleanly without data loss or duplicates upon reconnect.
  - Web PWA loads offline and queues quick-log mutations in IndexedDB, replaying automatically when backend returns.
  - Zero private vault labels ever appear in notifications or IndexedDB outbox caches.
- **Testing Requirements:** Android WorkManager tests (retry on HTTP 503, constraint deferral); `Vitest` IndexedDB outbox enqueue/replay/dedup tests; **Tailscale HTTPS** (`OD-03`) sync verification checklist on real device.
- **Git Checkpoint:** Branch `milestone/m7-sync-notifications-pwa` → review → tag `m7-complete`.

---

### M8: Security, Testing and Release Preparation
- **Scope:** Production hardening, automated safe SQLite backups (`sqlite3.Connection.backup()` + `PRAGMA quick_check` + restore test script), complete JSON/CSV export & hard deletion verification, security audit (OWASP headers, rate limiting, CORS, secret scan, vault crypto audit), **Playwright E2E** critical paths, **PostgreSQL migration dry-run**, performance profiling on Intel i5-1334U (confirm `< 500 MiB` RAM & `< 150ms` API p95), and v1.0 documentation finalization.
- **Dependencies:** `M7`.
- **Deliverables:** `scripts/backup.py`, `scripts/restore.py`, `scripts/export_pg.py`, Playwright E2E suite, PostgreSQL verification report, security checklist, `v1.0.0` release notes.
- **Acceptance Criteria:**
  - Restoring a live WAL backup into a fresh directory passes `PRAGMA quick_check` and matches source row counts.
  - PostgreSQL 16+ dry-run migrates all 27 tables and preserves UUIDs, Decimals, and score checksums.
  - All `pytest`, `Vitest`, `Playwright`, Android JUnit, `ruff`, `mypy`, and `tsc` suites pass green.
  - Measured runtime RAM `<= 500 MiB` on Ubuntu host.
  - Zero high/critical security findings.
- **Testing Requirements:** Full regression suite + Playwright E2E (setup, login, study/expense/habit quick-log, scoring, vault unlock/lock/wipe) + backup/restore drill + Postgres migration test.
- **Git Checkpoint:** Branch `milestone/m8-release-v1` → final user sign-off → merge to `master` → tag `v1.0.0`.

---

## 4. Technical & Product Risk Register

| ID | Type | Risk | Likelihood | Impact | Mitigation / Action |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **R-01** | Technical | OEM Android battery killers stop WorkManager background sync | High | Medium | Persist daily summaries in Room on every app open; prompt user for battery optimization exemption; show `Stale >24h` banner in web UI |
| **R-02** | Technical | `UsageStatsManager` short OS retention + OEM `queryEvents()` anomalies (split-screen/PiP, unclosed `ACTIVITY_RESUMED` after reboot/crash) | Medium | Medium | Local Room DB buffers 365+ days; clip unclosed sessions cleanly at day end/boot; sanity-check against `INTERVAL_DAILY`; warn if unsynced > 5 days |
| **R-03** | Technical | Host `Python 3.14.4` wheel gaps for C extensions *(mitigated by `OD-01`)* | Low | Low | Pin Python `3.12` venv via `uv`/`pyenv` during M1 setup |
| **R-04** | Technical | SQLite WAL file corruption from naive file copy backups | Medium | High | Strictly mandate `sqlite3.Connection.backup()` + `PRAGMA quick_check` in scripts and app UI; documented in `AGENTS.md` |
| **R-05** | Technical | **Tailscale HTTPS** setup/cert renewal or MagicDNS friction between Ubuntu laptop and Android phone (`OD-03`) | Medium | Low | Document step-by-step `tailscale serve` / cert setup in M6–M7; queue offline gracefully in Room if laptop is asleep or unreachable |
| **R-06** | Technical / Security | Host Ubuntu root (`/dev/nvme0n1p7`) is currently unencrypted `ext4` (no LUKS); forgotten Vault passcode = permanently unrecoverable entries | Observed / Medium | High | Preserve Ubuntu installation (no in-place LUKS conversion). Apply owner-only `chmod 700/600` to `backend/data/` & DB files (**OS access control only, NOT encryption at rest**). Keep Private Vault out of M1; evaluate **`gocryptfs`** or equivalent user-space encrypted storage before M2 Private Vault. Never store sensitive personal records in plaintext; display explicit Vault recovery warning in M2 |
| **R-07** | Product | Scoring calibration drift or sparse-day score gaming | Medium | Medium | Require `>= 5/10` active categories (`normalize_active`), show coverage % + `partial` badge, grant 1 streak grace token per 7 days, tune via versioned `v1.1.0` after 2–4 weeks of real use |
| **R-08** | Product | Scope creep across 10 modules delaying daily usability | High | Medium | Enforce strict M0–M8 gates; defer Future (v1.1+) items (Health Connect, SM-2, Linux window tracker, light theme, Play Store) |
| **R-09** | Technical | Android 13+ sideloaded APK **Restricted Settings** block on first install (`OD-04`) | Medium | Low | Include clear one-time "Allow restricted settings" walkthrough inside companion onboarding screen |
| **R-10** | Technical | React 19 + Recharts transitive peer-dep warnings (`react-is`) or Tailwind v4 plugin edge cases in M1 | Low | Low | Pin compatible versions cleanly during M1 scaffold and verify `npm run build` + `tsc --noEmit` |
| **R-11** | Product | Manual logging fatigue on high-frequency modules (`M04` Nutrition, `M06` Finance) causing `missing` streaks | Medium | High | Prioritize <10-second meal templates, `+250ml/+500ml` taps, zero-spend toggle, and `Cmd/Ctrl+K` quick-log UX |
