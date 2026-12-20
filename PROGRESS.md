# PROGRESS.md — SANKALPA Project Status & Decision Log

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Active Milestone:** **M1 — Project Foundation and Core Application** (`Implemented — Ready for Review, Merge & m1-complete Tag`)  
> **M0 Checkpoint:** `af0b0e825ce7cf4af3ffb70a5acf8bc62cc6ec4b` (tag `m0-complete` on `master`)  
> **Code Written:** Starting M1 implementation (M0 was strictly documentation & research)  
> **Last Updated:** 2026-12-21

---

## 1. Milestone Tracker

| Milestone | Title | Status | Notes |
| :---: | :--- | :--- | :--- |
| **M0** | Research and architecture | **Completed (`m0-complete`)** | Committed at `af0b0e8` and tagged `m0-complete` on `master` |
| **M1** | Project foundation and core application | **Implemented — Ready for Review** | All Stages 1–6 verified on `milestone/m1-foundation`; awaiting user review before merge & `m1-complete` tag |
| **M2** | Study, tasks, goals and habits | Not Started | Includes AES-256-GCM Private Vault |
| **M3** | Finance, nutrition and fitness | Not Started | Exact `Decimal` math, templates, sleep wake-date |
| **M4** | Scoring engine | Not Started | `SC-01`–`SC-06` approved; editable targets, zero hardcoding |
| **M5** | Analytics and performance intelligence | Not Started | Trends, Pearson `r` (`n >= 14`), XP/streaks |
| **M6** | Android companion and screen-time integration | Not Started | Kotlin `minSdk 29`, sideloaded APK (`OD-04`), `UsageStatsManager` |
| **M7** | Notifications and synchronization | Not Started | WorkManager, Tailscale HTTPS (`OD-03`), PWA IndexedDB outbox |
| **M8** | Security, testing and release preparation | Not Started | Backups, E2E, PG dry-run, `v1.0.0` |

---

## 2. M0 Deliverables Status

| # | Document | Status | Summary |
| :---: | :--- | :---: | :--- |
| 1 | [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) | Done | Engineering rules, layout, coding/security/testing standards, Git workflow |
| 2 | [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) | Done | Competitor research (7 named + 4 benchmarks), UVP, full `M01`–`M10` specs, NFRs |
| 3 | [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) | Done | Verified research (A–E), modular monolith, 4 Mermaid diagrams, API, sync, security |
| 4 | [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) | Done | 26 normalized tables (17 core + 9 supporting), ER diagram, vault isolation, PG path |
| 5 | [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) | Done | Formula `v1.0.0`, 10 rubrics, 3 separate indices, anti-double-counting, gamification |
| 6 | [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) | Done | Obsidian dark-first Tailwind v4 tokens, 11 routes, Private Vault UX, WCAG 2.1 AA |
| 7 | [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) | Done | `M0`–`M8` roadmap, dependencies, acceptance criteria, testing, risk register |
| 8 | [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md) | Done | Status tracker, research log, decisions, audit report, next steps |

---

## 3. Completed Research Log (2026-12-20)

- **Android Tracking:** Validated `UsageStatsManager`, `PACKAGE_USAGE_STATS` (`AppOpsManager` + `ACTION_USAGE_ACCESS_SETTINGS`), deprecation of `MOVE_TO_FOREGROUND` in API 29 → `ACTIVITY_RESUMED`/`ACTIVITY_PAUSED`, OS retention limits (~7–30 days depending on OEM/bucket), Doze/App Standby/WorkManager restrictions, Android 13+ sideloaded Restricted Settings, Android 11+ package visibility (`QUERY_ALL_PACKAGES`), and Android 9+ cleartext HTTP restrictions.
- **Frontend Stack:** Validated React 19, TypeScript, Vite, Tailwind CSS v4 (`@tailwindcss/vite` + CSS-first `@theme`), Recharts `>=2.15` React 19 compatibility, and `vite-plugin-pwa` (Workbox static shell caching + need for explicit IndexedDB outbox for offline writes).
- **Backend & Database:** Validated FastAPI + SQLAlchemy 2.0 portable types (`Uuid`, `DateTime(timezone=True)`, `Numeric`, `JSON`), Alembic `render_as_batch=True` for SQLite, mandatory SQLite pragmas (`foreign_keys = ON`, `WAL`, `busy_timeout`), and safe online backup via `sqlite3.Connection.backup()` + `PRAGMA quick_check`. Observed local toolchain: `Python 3.14.4`, `Node v24.22.3`, `npm 11.19.1`, `git 2.53.0`.
- **Synchronization:** Validated Room + WorkManager offline-first architecture, `NsdManager` LAN discovery caveats, Tailscale/WireGuard encrypted mesh VPN recommendation, idempotent `client_batch_id` ingestion, and UTC + `record_date` timezone rules.
- **Security:** Validated OWASP Argon2id baseline (`19456` KiB, `t=2`, `p=1`), `cryptography` AES-256-GCM (unique 12-byte nonce + AAD), and SQLCipher tradeoffs vs OS FDE + field-level vault encryption.
- **Competitor & Market Research:** Analyzed Loop Habit Tracker, TickTick, Habitica, RescueTime, Android Digital Wellbeing, Daylio, and Notion, plus Cronometer, MyFitnessPal, YNAB, and Cashew. Synthesized SANKALPA's UVP.

---

## 4. Architectural Decisions Made (M0 Baseline)

| ID | Decision | Rationale |
| :--- | :--- | :--- |
| **AD-01** | Modular monolith (FastAPI + SQLite WAL + React PWA) | Fits i5-1334U / 14 GiB RAM (`~250–500 MiB` runtime), zero ops overhead |
| **AD-02** | Strict `user_id` scoping on all domain tables from day one | Enables future multi-user PostgreSQL deployment with zero schema rewrite |
| **AD-03** | 26-table schema (17 core + 9 justified supporting) | Preserves 3NF, exact audit history, idempotent sync, and vault isolation |
| **AD-04** | Physical isolation of `private_vault_entries` (no FK to analytics/habits) | Prevents accidental leakage in queries, exports, search, or dashboards |
| **AD-05** | Android `minSdk = 29` with `queryEvents()` midnight aggregation | Avoids deprecated `MOVE_TO_FOREGROUND` and `INTERVAL_DAILY` bucket quirks |
| **AD-06** | Separate Daily Performance Score, Work Accuracy, and 14d Consistency | Prevents confusing raw effort hours with output quality or stability |
| **AD-07** | Mandatory `sqlite3.Connection.backup()` + `PRAGMA quick_check` | Prevents WAL-mode corruption from naive file copies |
| **AD-08** | Tailwind CSS v4 CSS-first `@theme` tokens (dark-first Obsidian) | Simplifies config, ensures WCAG 2.1 AA contrast, keeps light theme easy later |
| **AD-09** | Persistent `auth_sessions` table (27th table, Amendment B) | Stores SHA-256 digests of opaque refresh tokens for single-use rotation, persistent logout revocation, expiration, and family-wide reuse detection without relying on volatile memory |
| **AD-10** | `R-06` disk security policy (Amendment A) | Host `/dev/nvme0n1p7` is unencrypted `ext4` (preserved; no in-place LUKS conversion). Apply owner-only `0o700`/`0o600` permissions (OS access control only, NOT encryption at rest). Evaluate `gocryptfs`/equivalent before M2 Private Vault; Private Vault stays out of M1; zero plaintext sensitive personal records |

---

## 5. Resolved M0 Decisions (`OD-01`–`OD-09` — Approved 2026-12-21)

All nine M0 open decisions have been approved by the user and propagated across all eight documentation files:

| ID | Area | Approved Decision | Propagated To |
| :---: | :--- | :--- | :--- |
| **OD-01** | Environment (M1) | **Python `3.12`** pinned via `uv`/`pyenv` (host currently ships `3.14.4`) | `AGENTS.md`, `ARCHITECTURE.md`, `PLANS.md` |
| **OD-02** | Security (M1/M2) | **Ubuntu LUKS full-disk encryption + field-level AES-256-GCM** for `private_vault_entries` (no `sqlcipher3` in v1.0) | `AGENTS.md`, `ARCHITECTURE.md`, `DATABASE.md`, `PLANS.md` |
| **OD-03** | Sync Transport (M6/M7) | **Tailscale HTTPS** for Android-to-laptop synchronization | `AGENTS.md`, `ARCHITECTURE.md`, `UI_UX.md`, `PLANS.md` |
| **OD-04** | Android Distribution (M6) | **Personal sideloaded Android APK** (`minSdk = 29`) for v1.0 | `AGENTS.md`, `SPEC.md`, `ARCHITECTURE.md`, `PLANS.md` |
| **OD-05** | Scoring (`SC-01`) | **`normalize_active`** missing-data policy (`>= 5/10` valid day) | `SPEC.md`, `DATABASE.md`, `SCORING.md`, `UI_UX.md` |
| **OD-06** | Scoring (`SC-02`) | Include **`partial`** categories immediately with a **visible `partial` badge** | `SPEC.md`, `SCORING.md`, `UI_UX.md`, `PLANS.md` |
| **OD-07** | Scoring + Privacy (`SC-03`) | Private Vault restraint signal **OFF by default**, explicitly **opt-in** in `/settings` | `AGENTS.md`, `SPEC.md`, `DATABASE.md`, `SCORING.md`, `UI_UX.md` |
| **OD-08** | Scoring (`SC-04`, `SC-05`, `SC-06`) | Equal `10 × 10 = 100` weights; defaults are **editable configurable starting values only (never hardcoded)**; formula versioning preserved; **start-date attribution** for midnight-crossing study sessions | `AGENTS.md`, `SPEC.md`, `DATABASE.md`, `SCORING.md`, `UI_UX.md`, `PLANS.md` |
| **OD-09** | UI Theme (M1) | **Dark-only Obsidian theme** for v1.0 (CSS tokens ready for future light theme) | `AGENTS.md`, `SPEC.md`, `UI_UX.md`, `PLANS.md` |

### Unresolved Technical & Product Risks Carried Into M1–M8

Tracked in full in [PLANS.md §4](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md):
- **Technical:** OEM battery killers throttling WorkManager (`R-01`), `UsageStatsManager` retention & `queryEvents()` edge cases (`R-02`), SQLite WAL naive-copy corruption (`R-04`), Tailscale HTTPS setup/cert friction (`R-05`), forgotten Vault passcode & verifying Ubuntu LUKS is enabled (`R-06`), Android 13+ sideloaded Restricted Settings (`R-09`), React 19 + Recharts/Tailwind v4 peer-dep quirks (`R-10`). *(Host Python `3.14.4` risk `R-03` is mitigated by `OD-01`.)*
- **Product:** Scoring calibration drift after real usage (`R-07`), scope creep across 10 modules (`R-08`), and manual logging fatigue on high-frequency trackers (`R-11`).

---

## 6. Cross-Document Consistency Audit (Finalized 2026-12-21)

Automated read-only verification executed across all 8 documentation files (`git status`: 8 untracked markdown docs only, `0` commits, `0` tags, `0` application code files):

| Check | Result | Notes |
| :--- | :---: | :--- |
| Exact file set (8 root `.md` files only) | **PASS** | `AGENTS.md`, `ARCHITECTURE.md`, `DATABASE.md`, `PLANS.md`, `PROGRESS.md`, `SCORING.md`, `SPEC.md`, `UI_UX.md` |
| Stale pending / draft / open-decision strings | **PASS** | `0` hits across all 8 documents |
| Decision & risk traceability (`OD-01`–`OD-09`, `SC-01`–`SC-06`, `R-01`–`R-11`) | **PASS** | Every approved decision and unresolved risk propagated and cross-referenced |
| Canonical `category_key` (10) & `data_status` (4) | **PASS** | Verbatim match between `DATABASE.md` and `SCORING.md` |
| Database schema count & ER diagram coverage | **PASS** | 26 tables (17 core + 9 supporting), all present in Mermaid `erDiagram` |
| Modules `M01`–`M10`, 11 UI routes, milestones `M0`–`M8` | **PASS** | Fully consistent across owning documents |
| Strict Mermaid syntax validation | **PASS** | 7 diagrams validated (supported types, balanced fences/`subgraph`/`end`/`alt`/`end`, clean ER lines, no unquoted `()`) |
| Internal file references & `file://` links | **PASS** | 48/48 links resolve cleanly to existing workspace files |
| Approved decision propagation spot-checks | **PASS** | Python `3.12`, LUKS + AES-256-GCM, Tailscale HTTPS, sideloaded APK, `normalize_active`, visible `partial` badge, vault signal OFF by default, non-hardcoded editable targets, dark-only Obsidian v1.0 |

---

## 7. M1 Implementation Checklist (Branch `milestone/m1-foundation`)

- [x] Create `milestone/m1-foundation` branch from `m0-complete` (`af0b0e8`) and record M0 completion + Amendments A–B in docs (`DATABASE.md`, `ARCHITECTURE.md`, `AGENTS.md`, `PLANS.md`, `PROGRESS.md`, `M1_PLAN.md`).
- [x] **Stage 1 — Backend Foundation:** `.gitignore`, `backend/.python-version` (`3.12`), `pyproject.toml`, `uv.lock`, `.env.example`, `app/core/` (config, logging redaction, timezones, error envelope, SQLite WAL/FK + `0o700`/`0o600` permissions, `/api/v1/health`), Stage 1 tests + `ruff` + `mypy --strict` (`a4c4db3`).
- [x] **Stage 2 — Database & Migrations:** 5 core SQLAlchemy 2.0 models (`users`, `auth_sessions`, `user_settings`, `daily_records`, `scoring_formula_versions`), Alembic `render_as_batch=True` + `0001_initial_core_tables` with `v1.0.0` seed, upgrade/downgrade/upgrade round-trip test (`b04c11b`).
- [x] **Stage 3 — Authentication & Core Settings API:** Argon2id hashing, HS256 access JWT, persistent `auth_sessions` hashed opaque refresh cookie (rotation, family-wide reuse detection, persistent logout revocation, expiry), `/api/v1/setup/*`, `/api/v1/auth/*`, `/api/v1/settings` (`user_id` isolation, optimistic concurrency), full backend tests (`20/20`) + `ruff` + `mypy --strict` (`e2263bb`).
- [x] **Stage 4 — Frontend Foundation:** React 19.3.1 + TS 6.0.3 + Vite 8.4.4 + Tailwind v4.3.5 `@theme` Obsidian shell, strict peer-dep check (0 errors, 0 vulnerabilities), `package-lock.json`, reusable UI primitives, `ScoreRing`, Recharts 3.11.3 `ChartCard`, responsive navigation for all 11 routes, `Cmd/Ctrl+K`, clearly labelled synthetic Sample Data Dashboard (`/`), route stubs, Stage 4 `Vitest` (`5/5`) + lint/typecheck/build (`b2886e9`).
- [x] **Stage 5 — API Integration:** In-memory access token `apiClient` with silent refresh, `AuthProvider`, `/setup` wizard, `/login`, live `/settings`, `scripts/dev.sh`, Stage 5 `Vitest` (`9/9`) + lint/typecheck/build (`c718c86`).
- [x] **Stage 6 — Final Verification & Review:** Full backend (`20/20 pytest`, `ruff`, `mypy --strict`), full frontend (`9/9 Vitest`, `eslint`, `prettier`, `tsc --noEmit`, `vite build`), live smoke test (`WAL`, `FK=1`, `0o700`/`0o600`, rotation/reuse/logout), RSS memory **`125.9 MiB`** (`<= 500 MiB` budget). Ready for user review before merge & `m1-complete` tag.

## 8. Next Steps

1. Complete M1 Stages 1–6 on `milestone/m1-foundation` with Git checkpoints after each stage.
2. Evaluate `gocryptfs` or equivalent user-space encrypted storage before starting M2 Private Vault.
3. Present final M1 verification report and await user review before merging to `master` and tagging `m1-complete`.
