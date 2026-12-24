# PLANS.md — SANKALPA Milestone Roadmap & Execution Strategy

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Strategy:** Milestone-Gated Vertical Slices (Solo Developer, CPU-Only Ubuntu Laptop + Android)  
> **Architecture Baseline:** Platform Revision v2.0 (`ARD-01`–`ARD-15` & `Q1`–`Q12` approved, `2026-12-21`)  
> **Last Updated:** 2026-12-24 *(M0–M7 completed; M7 merged into `master` @ `046874cd4ea5a9944645366d0eb89e5ab6eb0f73`; tags: `m0-complete`, `m2-complete`; no `v1.0.0` tag yet)*  
> **Related Docs:** [AGENTS.md](AGENTS.md) · [PRODUCT_ARCHITECTURE_REVISION.md](PRODUCT_ARCHITECTURE_REVISION.md) · [M2_PLAN.md](M2_PLAN.md) · [M5_PLAN.md](M5_PLAN.md) · [M6_PLAN.md](M6_PLAN.md) · [PROGRESS.md](PROGRESS.md)

---

## 1. Delivery Philosophy

- **Vertical Slices:** Every milestone delivers a working, tested, runnable increment — never disconnected plumbing.
- **No Premature Complexity:** Single modular monolith on SQLite 3 (WAL) → PostgreSQL 16+; zero microservices, Redis, Celery, Kubernetes, GraphQL, or LLM frameworks.
- **Gate Discipline:** Do not begin `M(n+1)` until `M(n)` meets all Acceptance Criteria, passes verification, and receives explicit user approval.

---

## 2. Milestone Dependency Graph

```mermaid
flowchart LR
    M0["M0: Research &\nArchitecture"] --> M1["M1: Foundation &\nCore App"]
    M1 --> M2["M2: Core Platform\nEngine"]
    M2 --> M3["M3: Calendar &\nDashboard Widgets"]
    M3 --> M4["M4: Scoring v2.0.0\n& Reflections"]
    M4 --> M5["M5: Analytics &\nIntelligence"]
    M5 --> M6["M6: Desktop App, Backups,\nExport, Account & Read-Only PWA"]
    M6 --> M7["M7: Security Audit, E2E,\nPG Dry-Run & Desktop v1.0.0"]
    M7 --> M8["M8: Android Companion,\nTelemetry & Sync (v1.1.0)"]
    Gate["Vault Gate\n(ARD-07 / R-06)"] -.-> V["Private Vault\n(000x_private_vault)"]
```

---

## 3. Milestone Specifications (`M0`–`M8`)

### M0: Research and Architecture
- **Status:** **Completed (`af0b0e8`, tag `m0-complete` on `master`)**
- **Summary:** Initial research, feasibility validation, competitor analysis, baseline docs, and `OD-01`–`OD-09` approvals. Zero application code.

### M1: Project Foundation and Core Application
- **Status:** **Completed & Integrated on `master` (`66ec757`)**
- **Completed Work:**
  - `0001_initial_core_tables` (`users`, `auth_sessions`, `user_settings`, `daily_records`, `scoring_formula_versions` + `v1.0.0` seed), SQLite WAL + `FK=1` + `0o700`/`0o600` permissions.
  - Setup wizard, Argon2id auth, HS256 JWT + persistent `auth_sessions` rotating refresh cookie, `SEC-M1`/`SEC-L1`–`SEC-L4` security hardening (`837a846`), frontend Web Locks cross-tab refresh coordination (`8f21e00`), offline local CLI recovery (`app.cli.recover_account` + atomic reset-token revocation fix `997a3ae`), SVG favicon (`11f5c84`), and `docs/ACCOUNT_RECOVERY.md`.
  - Obsidian dark-only shell (`OD-09`), live `/settings`, `scripts/dev.sh`.
  - Original branch `milestone/m1-foundation` preserved at `26f243e`.

### M2: Core Platform Engine (`0002a_password_reset_tokens` [`1`] + `0002b_configurable_platform_core` [`10`] = `11` M2 Tables; `25` Canonical Total)
- **Status:** **Completed, Tagged `m2-complete` (`d84a02d`), & Integrated on `master` (`66ec757`)**
- **Approved M2 Scope (`ARD-01`–`ARD-15`):**
  - Additive linear migrations `0002a_password_reset_tokens` (`down_revision = "0001_initial_core_tables"`, `1` table: `password_reset_tokens`) → `0002b_configurable_platform_core` (`down_revision = "0002a_password_reset_tokens"`, `10` tables: `workspaces`, `tracker_categories`, `trackers`, `tracker_fields`, `tracker_entries`, `tracker_daily_summaries`, `tracker_templates` + `10` starter seeds incl. `starter.goal_completion`, `dashboard_widgets`, `calendar_status_presets`, `calendar_day_marks`).
  - Workspaces, Categories, and optional **1-level** Subcategories (`ARD-03`) with reserved core-slug protection (incl. `forgot-password`, `reset-password`).
  - Custom Tracker Builder with all **10 core field types (`ARD-02`)**, strict runtime Pydantic v2 validator (`Decimal`, payload caps, zero `eval()`), immutable `field_key`, `single_daily` upsert returning **`200 OK` (`Q8`)**, transactional `tracker_daily_summaries` upsert & deterministic rebuild (`POST /api/v1/calendar/rebuild`).
  - **Per-Tracker Configurable Rating Engine (`ARD-09`):** `range_tiers` (8th declarative rule) + 6 single-field rules, configurable `scale_min`/`scale_max`, overlap/gap validation, missing ≠ `0`, `rating_explanation_json`, `POST /api/v1/trackers/rating-preview` — independent of overall Daily Performance Score.
  - **Calendar-First Foundation (`ARD-10`):** `calendar_status_presets` (lazy-seeded `green`/`yellow`/`red`/`neutral` + custom), `calendar_day_marks` (overall zero-tracker marks + per-tracker marks + notes), working `/calendar` Monthly view, `/daily/:date` Inspector, separate Per-Tracker Calendar.
  - **Private User-Created Trackers (`ARD-11` / `Q7`):** `visibility = 'private'` using **session authentication, `hide_private_mode`, and strict backend authorization** (NOT encryption and NOT a separate security boundary); excluded from default lists/Overall Calendar/Dashboard (`422`)/`Cmd/Ctrl+K`/Analytics/Default Exports; separate calendar; `scoring_enabled = false` until explicit confirmation; log/error redaction.
  - **Navigation, Dashboard & Settings Redesign (`ARD-12`):** Retire M1 hardcoded domain routes (`/study`, `/screen-time`, `/nutrition`, `/fitness`, `/finance`, `/habits`, `/goals` → redirect to `/trackers?tab=templates`), update `MobileBottomNav`/`MoreDrawer`/`CommandPalette`, replace synthetic 10-category sample `/` preview with clean onboarding, redesign `/settings` with sticky bottom Save/Discard bar, dirty indicator, inline validation, and collapsible legacy `targets_json` accordion (100% backward-compatible with M1 `GET/PATCH /api/v1/settings`).
  - **Optional Email Password Recovery via Resend (`ARD-13`, `Q2`, `Q3`):** `Forgot password?` on `/login`, `/forgot-password`, `/reset-password`, `EmailProvider` + `ResendEmailProvider` (**`httpx`**), SHA-256 hashed single-use expiring tokens (**`30`-min TTL default**), disabled by default (`EMAIL_RECOVERY_ENABLED=false`), anti-enumeration (`503` pre-DB when disabled; uniform `202` when enabled even on outage), full `auth_sessions` revocation, credentials strictly in gitignored `.env`, offline M1 CLI fallback preserved.
  - **Complete Custom Workspace, Category & Tracker Lifecycle (`ARD-14`, `Q4`, `Q5`):** **Archive is default reversible operation**; confirmed permanent `DELETE /trackers/{id}` (cascade + preserve immutable `tracker_score_snapshots` + clean widgets), `DELETE /categories/{id}` (`SET NULL`), `DELETE /workspaces/{id}` (`409 WORKSPACE_NOT_EMPTY`, **no force delete**), nullable `trackers.workspace_id` + inline creation, `tracker_daily_summaries.status_label_snapshot` & deterministic custom status precedence.
  - **Flexible Multi-Entry Tracking, Universal Modes & Reusable Aggregation Engine (`ARD-15`, `Q10`–`Q12` — `0` New Tables):** Universal tracking modes (`trackers.tracking_mode`: `manual_input` / `yes_no` orthogonal to `entry_mode`), discriminated `trackers.target_config_json` (nullable for `simple_binary` `yes_no` & default `manual_input`; 6 operators `lt`/`lte`/`gt`/`gte`/`eq`/`neq` for `threshold_condition`, zero `eval()`, `422 INVALID_TARGET_CONFIG`, `409 TRACKING_MODE_LOCKED`), XOR authoritative entry rule (`422 AMBIGUOUS_TARGET_INPUT`/`OBSERVED_VALUE_UNSUPPORTED`, `422 RESERVED_FIELD_KEY`), storage split (`observed_value` & `evaluation_source` in `values_json`; frozen target metadata only in `target_snapshot_json`; `primary_boolean_value` canonical), deterministic `multi_entry` `yes_no` rollup (`partial`/`mixed_achieved` default), `ARD-09` `422 INCOMPATIBLE_RATING_RULE` & `ARD-11` `condition_label` redaction, `tracker_daily_summaries.status_source` (achieved/mixed/not achieved/manually marked/exemption/unlogged), `tracker_daily_summaries.field_aggregates_json` (incl. `unit_snapshot`), refined `tracker_entries` chronological index, reusable `trackers/target_evaluator.py` + `trackers/aggregation_engine.py`, `GET /api/v1/trackers/{id}/aggregations` for exact `Decimal` (zero float) `SUM`/`AVG`/`MIN`/`MAX`/`COUNT`/`latest`, unit & mode compatibility validation (`422 INCOMPATIBLE_AGGREGATION_MODE`), deterministic `daily`/`weekly`/`monthly`/`custom` (`<= 400d`) reports, dynamic `group_by_field_key` (disjoint vs non-disjoint `multi_select` w/ `overlap_notice`), empty-period `null` vs explicit `0`, enriched manual `starter.nutrition` seed, reusable `TrackerEntriesList`/`TrackerAggregationSummary` UI, dual-date PATCH & final-delete summary reset, forward-only config evolution w/ `409 ENTRY_MODE_CONFLICT` on unsafe downgrade, strict `user_id`/`ARD-11` authz. Strictly independent of global scoring; Expense & Nutrition remain configurable templates only.
- **Explicitly Excluded:** Private Vault (`ARD-07` / `R-06` gate, evaluated independently per `Q9`), 52–53w Yearly GitHub Heatmap & Weekly 7-Day Matrix UI (M3, `Q6`), interactive widget bento grid & dynamic `Cmd/Ctrl + K` (M3), Scoring `v2.0.0` overall engine & reflections (M4).
- **Acceptance Criteria:**
  - `0002a` (`1` table) & `0002b` (`10` tables) upgrade/downgrade cleanly in linear order (`0001 -> 0002a -> 0002b`; `25` canonical total) without modifying `0001`; all existing M1 tests stay green.
  - All 10 field types validate strictly; standalone custom trackers work with `workspace_id = NULL`; `single_daily` duplicate `POST` upserts (`200 OK`); Archive is default while confirmed permanent tracker delete preserves immutable `tracker_score_snapshots`; non-empty workspace delete returns `409` with no force delete.
  - Password reset tokens store SHA-256 hashes only (`30m` TTL), consume atomically once, revoke all `auth_sessions`, prevent email enumeration (`503` disabled / uniform `202` enabled), keep credentials out of source control, remain disabled by default, and preserve the offline CLI.
  - `range_tiers` rejects overlapping/inverted/contradictory ranges, treats missing as `NULL`, and explains ratings accurately.
  - Overall manual calendar marks work with zero trackers; `unlogged` is distinguished from `missed`; `POST /api/v1/calendar/rebuild` reproduces identical `tracker_daily_summaries` with `status_label_snapshot`.
  - Private trackers never leak into default lists, Overall Calendar, Dashboard widgets (`422`), `Cmd/Ctrl+K`, logs, or error envelopes, and UI honestly states session auth + `hide_private_mode` + backend authz (not encryption).
  - Settings sticky Save/Discard bar stays visible while scrolled, discards cleanly, validates inline, and persists across reloads with full backward compatibility; legacy M1 fixed domain routes redirect cleanly.
  - Multi-entry, universal modes & reusable aggregation (`ARD-15`, `Q10`–`Q12`): `manual_input` & `yes_no` (`simple_binary` nullable + `threshold_condition`) work domain-agnostically (`422 INVALID_TARGET_CONFIG`, `422 AMBIGUOUS_TARGET_INPUT`, `422 OBSERVED_VALUE_UNSUPPORTED`, `422 RESERVED_FIELD_KEY`, `409 TRACKING_MODE_LOCKED`, `observed_value`/`evaluation_source` in `values_json`, frozen target metadata only in `target_snapshot_json`, `primary_boolean_value` canonical, `multi_entry` `yes_no` `partial`/`mixed_achieved` default rollup, `422 INCOMPATIBLE_RATING_RULE`, `condition_label` redaction, `status_source` distinguishing achieved/partial/not achieved/manually marked/unlogged); exact `Decimal` (zero float for currency), unit/mode compatibility `422`, `unit_snapshot` & zero silent historical reinterpretation, `multi_entry → single_daily` returns `409` when multi-entry days exist, non-disjoint `multi_select` emits `overlap_notice`, empty periods return `null` while explicit `0` stays valid, deterministic reports respect `user_id`/private authz/timezone boundaries, and Expense/Nutrition remain templates only.

### M3: Full Calendar Intelligence Suite & Dashboard Customization
- **Status:** **Completed & Integrated on `master` (`51118b8`, no M3 tag yet)**
- **Migrations:** **Zero new database migrations** (`0002b_configurable_platform_core`).
- **Implemented Scope:**
  - **Yearly Activity Heatmap** (`GET /api/v1/calendar/heatmap`, `GET /api/v1/trackers/{id}/calendar/heatmap`): 365/366-day leap-year-aware GitHub-style grid, overall & per-tracker views, year switcher, hover/focus tooltip readout, click-to-inspect daily detail panel, keyboard arrow navigation, clear legend, unlogged ≠ missed, private tracker exclusion (`422` on overall endpoint; owner-only dedicated tab with blur shield).
  - **Weekly Tracking Matrix** (`GET /api/v1/calendar/week`): Monday–Sunday rows × 7 days, prev/next/Today navigation, workspace filter, `include_archived` toggle (never shows private trackers), clickable cells opening `WeeklyCellModal` with existing entries + entry creation + manual override, responsive desktop table & mobile stacked cards.
  - **Monthly Calendar Enhancements:** Unified `Month | Year | Week` tabs synced with URL (`?view=`), widened `Calendar view` selector, Today shortcut, multi-entry counts, timezone-aware today (`local_today`), and responsive `SelectedDayDetailPanel` with batched entries (`include_entries=true`), day flags, and inline manual mark editor.
  - **Dashboard Widget Customization** (`GET /api/v1/dashboard/today`, `POST /api/v1/dashboard/widgets/reset` + existing widget CRUD/reorder): Responsive `sm`/`md`/`lg` bento presets, Customize mode (add/remove/pin/unpin/resize/reorder/restore defaults), single batched read (no duplicate per-widget requests), `MAX_WIDGETS_PER_USER = 24`, strict server/UI private-tracker & private-note exclusion.
  - **Dynamic `Cmd/Ctrl + K` Palette:** Indexes active standard trackers, workspaces, calendar views, Today/Yesterday, and valid `YYYY-MM-DD` jumps; strictly excludes private trackers and Private Vault.
  - **M2 UX Polish Fixes:** Inline category rename + restore (`CategoryManagerModal`), exact `%` formatting for Achievement Rate (`TrackerAggregationSummary`), widened Calendar view selector, and single sticky bottom `Save Changes` bar (`SettingsPage` duplicate top-bar Save removed).
- **Dependencies:** `M2` (integrated at `66ec757`).
- **Verification Results:** Integrated on `master` at `51118b8c9310a0530d57818de61e7472fdb89797` (`milestone/m3-dashboard-calendar` preserved at `25861e5`). Post-merge checks passed: `98` pytest, `32` Vitest, ruff/ruff-format/mypy strict, eslint (`0` errors, `0` warnings)/prettier/tsc/vite build, Alembic round-trip, real Chrome CDP desktop `1440×900` & mobile `390×844` (`0` console/page/HTTP errors, `390/390` zero horizontal overflow, real DB untouched).

### M4: Configurable Scoring Engine (`v2.0.0`) & Core Reflections (`0003_scoring_v2_and_reflections`)
- **Status:** **Completed & Integrated on `master` (`619528f`, no M4 tag yet)**
- **Implemented Scope:**
  - Migration `0003_scoring_v2_and_reflections` (`19` active tables): batch-added `user_settings.scoring_min_coverage_pct` (`DEFAULT 50.00`, `CHECK 0..100`), seeded `'v2.0.0'` preserving `'v1.0.0'` untouched, created `daily_scores`, `tracker_score_snapshots` (`ON DELETE SET NULL` survival), and `reflections`. Downgrade resets `active_formula_version = 'v2.0.0'` back to `'v1.0.0'`.
  - Pure declarative exact-`Decimal` (`ROUND_HALF_UP`) Scoring `v2.0.0` engine supporting all **8 whitelisted rules** (incl. `range_tiers` & `composite_weighted`), Euclidean `_mod1440` circular minute math for midnight-wrapping `time_of_day` bands, anti-double-counting guardrails, missing-data neutrality (`neutral_baseline` consistent for excluded `partial` trackers), genuine `0.00` vs insufficient data (`None`), `consistency_index_14d`, `output_quality_index`, workspace/category summaries, immutable snapshots, custom formula versions, explicit `POST /api/v1/scoring/recalculate`, and private tracker masking (`hide_private_mode`, including historical snapshots after `standard → private` transition).
  - Core System Reflections (`daily`/`weekly`/`monthly`) with lookup (`200`), upsert (`PUT`), delete (`DELETE`), search, optimistic concurrency, private tracker rejection in `missed_targets_json`, and log redaction.
  - Obsidian UI: `/scoring` Studio (`scoring` reserved core slug), upgraded live `ScoreRing`, `ScoreBreakdownCard`, `TrackerScoringConfigEditor` (free-form `range_tiers` JSON editor), `DailyReflectionCard`, `ReflectionHistoryPanel`, live Dashboard `score_ring` & reflection integration, and `/settings` `scoring_min_coverage_pct`.
- **Dependencies:** `M3` (integrated at `51118b8`).
- **Verification Results:** Integrated on `master` at `619528f7ae53946fcc1b43953bddf0c959e436c0` (`milestone/m4-scoring-reflection` preserved at `85574d8`). Post-merge checks passed: `110` pytest, `38` Vitest, ruff/ruff-format/mypy strict (`85` files), eslint (`0` errors, `0` warnings)/prettier/tsc/vite build, Alembic single-head `upgrade → downgrade → upgrade` (`19` tables, `v1.0.0` + `v2.0.0`), and real Chrome `159.0.8154.58` CDP `19/19` desktop `1440×900` & mobile `390×844` (`0` console/page/HTTP errors, `390/390` zero horizontal overflow, real DB untouched).

### M5: Analytics, Trends, Correlations & Gamification (`0004_gamification_events`)
- **Status:** **Completed & Integrated on `master` @ `82a59e9b7d7fdf235238874c1d0a39337d9c73c6` (`milestone/m5-analytics-gamification` preserved @ `e114084`; no M5 tag created, not pushed)**
- **Implemented Scope:**
  - Additive migration `0004_gamification_events` (`20` active tables): `gamification_events` (`uq_gamification_user_code`, `milestone_bonus`, `xp_delta >= 0`), `user_settings.gamification_enabled` (`DEFAULT true`), `dashboard_widgets` `'analytics_trend'`, `idx_tss_user_daily_score`.
  - Read-only exact-`Decimal` Analytics & Correlation engine (`backend/app/modules/analytics/`): `/overview`, `/trends` (`daily`/`weekly`/`monthly`/`yearly`, `week_start_day` aligned), `/breakdown`, `/compare` (presets & custom), `/correlations` (Pearson `r`, `n >= 14`, zero variance, non-causation disclaimer), `/gamification` alias. Strict private tracker exclusion (`422`), cross-user isolation (`404`), zero mutations.
  - Decoupled append-only Gamification engine (`backend/app/modules/gamification/`): `/profile`, `/history`, `/achievements` (22 rewards: 10 achievements, 6 milestones, 6 streak tiers), `/sync` idempotent backfill, empty-reflection guard, create-delete-recreate anti-farming, 1/7d grace token streaks, `gamification_enabled` pause toggle.
  - Obsidian UI, code splitting (`e114084`), & M4 polish fixes: 6-tab `/analytics`, Dashboard `analytics_trend` & live `streak_xp` widgets, route/tab/chart lazy loading + `react-vendor` chunk, Settings toggle, updated Dashboard subtitle, Sidebar `M5` footer badge, and persistent `Saved` badge in `TrackerScoringConfigEditor`.
- **Dependencies:** `M4` (integrated at `619528f`).
- **Verification Results:** Post-merge verified on `master` @ `82a59e9`: `119` pytest, `43` Vitest (`16` files), ruff/ruff-format (`134` files)/mypy strict (`128` source files: `app` + `tests`), eslint (`0` errors/`0` warnings)/prettier/tsc/vite build (`478ms`), isolated Alembic `upgrade -> downgrade -> upgrade` (single head `0004_gamification_events`, `20` tables, `quick_check: ok`), and real Chrome `159.0.8154.58` CDP desktop (`1440×900`) & mobile (`390×844`) smoke checks (`21/21` passed, `0` console/page/HTTP errors, `390/390` overflow-free, real `backend/data/sankalpa.db` untouched).

### M6: Desktop Experience, Backups, Export, Account Self-Service & Read-Only PWA
- **Status:** **Completed & Integrated on `master` @ `580c5ac2cddf3bc2eadb0726fc249eba10df90d6` (`milestone/m6-desktop-sovereignty-pwa` preserved @ `3d572fb`; no M6 tag created, not pushed)**
- **Migrations:** **Zero new database migrations** (`0004_gamification_events` remains single head, `20` active domain tables).
- **Implemented & Hardened Scope (see [M6_PLAN.md](M6_PLAN.md)):**
  - Single-origin FastAPI production SPA + API serving bound strictly to `127.0.0.1:8000`, `systemd --user` backend service (`ExecStart=/usr/bin/env` override ensuring `SERVE_FRONTEND_DIST=true` & loopback host beat `backend/.env`) + optional daily backup timer, GNOME `.desktop` icon launching Chrome `--app=` mode (with `chromium` → `xdg-open` fallback), Python-escaped template installer (safe for spaces/`&`/`|`/`%`), and hardened launcher script (loopback validation, `0600` PID+starttime file, verified process identity before signal, immediate foreign-port detection across HTTP 404/403/500 & raw TCP).
  - Online SQLite backups (`sqlite3.Connection.backup()` + `PRAGMA quick_check` + `foreign_key_check` + persisted `sha256_ok` in `manifest.json` + live `file_exists`/size validation + configurable daily/monthly retention + Settings UI); multi-user backup authorization (single-user permitted, multi-user requires `role='admin'`); **safe CLI-only restore** (no HTTP database replacement endpoint).
  - Portable JSON and CSV (ZIP) exports with exact `Decimal` string preservation, legacy float JSON preservation, CSV formula-injection neutralization (incl. leading `\n`), and `visibility = 'private'` exclusion by default (`ARD-11`, explicit opt-in confirmation).
  - Account self-service: `POST /api/v1/auth/change-password`, `GET/DELETE /api/v1/auth/sessions`, `POST /api/v1/auth/sessions/revoke-others`, and confirmed hard `DELETE /api/v1/account` (`ON DELETE CASCADE`, session close before `wal_checkpoint(TRUNCATE)` → `VACUUM` → `wal_checkpoint(TRUNCATE)` + honest SQLite erasure limitations).
  - Self-hosted `@fontsource/inter` & `@fontsource/jetbrains-mono` fonts, installable `vite-plugin-pwa` shell, strictly **read-only** offline cache with self-contained fail-closed private query normalization (`include_private` truthy variants & case-insensitive `visibility=private`), cache purge on logout/expiry/bootstrap unauthenticated-or-setup/before login & setup/account deletion, targeted scoring & `/dashboard/today` purge when `hide_private_mode` is enabled, `AppShell` keyed by `user.id`, and reorganized non-nested Settings UI. **Offline entry creation/editing, mutation outbox, and automatic sync are explicitly deferred.**
- **Verification Results:** Post-merge verified on `master` @ `580c5ac`: `149` pytest (`5/5` targeted backup integrity/sidecar/restore tests), `79` Vitest (`18` files), ruff/ruff-format (`150` files)/mypy strict (`144` files), eslint (`0` errors, `1` pre-existing warning)/prettier/tsc/vite build (`367ms`, `PWA v2.0.0`, `145` precache entries), isolated Alembic round-trip (`0004_gamification_events` single head, `20` domain tables + `alembic_version`, `quick_check: ok`, `fk_check: []`), real `backend/data/sankalpa.db` untouched (`c08eddebf1333bc1...`). Real Chrome `159.0.8154.58` CDP SW/purge/mobile checks (`0` errors, `0` external fonts, `390/390`) verified pre-merge on M6 branch.
- **Known Limitations & Remaining Risks:** The host root partition remains unencrypted `ext4` (Private Vault remains gated under `ARD-07`/`R-06`); offline entry creation/editing, mutation outbox, and automatic sync are deferred to M8; SQLite `VACUUM` performs logical compaction rather than guaranteed SSD wear-leveling erasure; global OWASP headers/CSP, auth rate limiting, production `/docs` toggle, full IDOR/log audit, Playwright E2E, and PostgreSQL 16+ dry-run remain scheduled for M7; 1 pre-existing ESLint `react-refresh/only-export-components` warning and 1 pre-existing `StarletteDeprecationWarning` remain noted.
- **Dependencies:** `M5` (integrated at `82a59e9`, docs at `9609a3d`).

### M7: Security Audit, UX Polish, Desktop Readiness & Release `v1.0.0`
- **Status:** **Completed & Merged into `master` @ `046874cd4ea5a9944645366d0eb89e5ab6eb0f73` (no `v1.0.0` tag yet; not pushed)**
- **Post-Merge Verification:** `166` pytest passed, `84` Vitest passed (`19` files), zero DB migrations (`0004_gamification_events` remains single head; `20` active domain tables).
- **Scope Delivered (see [M7_PLAN.md](M7_PLAN.md)):** Global OWASP security headers & strict `'self'` CSP, production OpenAPI auto-disable, bounded sliding-window rate limiting (`429` + `Retry-After`) on auth/setup/reset/change-password/account-delete, strict `X-Request-ID` validation, verified per-user formula scoping & multi-user backup admin guard, clean Alembic `NullPool`, upgraded Ubuntu desktop scripts (`install_desktop.sh` first-run `0600` `.env` bootstrap & upgrade restart, `sankalpa-desktop.sh` safe `SANKALPA_ENV_FILE` propagation & `--status`/`--restart`, `uninstall_desktop.sh` fallback stop & dual-flag purge), accessibility & UX polish (skip link, `G D`/`G C`/`G T`/`G S`/`G A`, `MoreDrawer` `Escape`, `Modal` focus restore, dead `sampleDashboardData.ts` removed, `0` ESLint warnings), PostgreSQL 16+ DDL compile dry-run, `v1.0.0` version alignment, and release docs (`README.md`, `docs/UBUNTU_DESKTOP.md`, `docs/RELEASE_CHECKLIST.md`, `docs/RELEASE_NOTES_v1.0.0.md`).
- **Deferred:** Playwright standalone E2E suite and live PostgreSQL server migration execution (defer to cloud staging prior to multi-user hosting).
- **Dependencies:** `M6`.

### M8: Android Companion APK, Telemetry & Cross-Device Sync (`0005_telemetry_and_sync` — `v1.1.0`)
- **Scope:** Migration `0005` (`sync_devices`, `sync_batches`, `tracked_apps`, `app_usage` → `24` active tables), `/telemetry` web UI (manual fallback, stale-sync warning `> 24h`, app classification/limits), native Kotlin APK (`minSdk = 29`, personal sideloaded APK per `OD-04`, **Tailscale HTTPS** per `OD-03`) using `UsageStatsManager.queryEvents()` clipped to local midnight, integrating into opted-in trackers via `connector_key`, deferred offline mutation outbox (`client_entry_id`) & WorkManager periodic/expedited sync with retry/backoff, and opt-in quiet-hours reminders.
- **Dependencies:** `M7`.

### Gated Security Track: Private Vault (`000x_private_vault` — `ARD-07` / `R-06`)
- **Gate:** Execute separate `gocryptfs` (or equivalent user-space encrypted storage) evaluation **before** designing/implementing `private_vault_entries` (FK only to `users.id`, AES-256-GCM with fresh 12-byte nonce + AAD, dedicated Argon2id passcode, `423 Locked`, `Hide Private Mode`, independent wipe, zero leakage).

---

## 4. Technical & Product Risk Register

| ID | Type | Risk | Likelihood | Impact | Mitigation / Action |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **R-01** | Technical | OEM Android battery killers stop WorkManager background sync | High | Medium | Buffer daily summaries in Room; prompt battery exemption; show `Stale >24h` badge |
| **R-02** | Technical | `UsageStatsManager` short retention + `queryEvents()` anomalies | Medium | Medium | Room holds 365+ days; clip unclosed sessions cleanly; sanity-check against `INTERVAL_DAILY` |
| **R-03** | Technical | Host `Python 3.14.4` wheel gaps *(mitigated by `OD-01`)* | Low | Low | Python `3.12` pinned via `uv` + `.python-version` |
| **R-04** | Technical | SQLite WAL corruption from naive `cp` backups | Medium | High | Strictly mandate `sqlite3.Connection.backup()` + `PRAGMA quick_check` |
| **R-05** | Technical | Tailscale HTTPS setup/cert renewal friction (`OD-03`) | Medium | Low | Step-by-step `tailscale serve` guide; Room queues offline gracefully |
| **R-06** | Security | The host root partition is unencrypted `ext4`; forgotten Vault passcode = unrecoverable | Observed / Medium | High | Preserve Ubuntu install; `0o700`/`0o600` OS perms (NOT encryption at rest); **gate Vault (`ARD-07`)** on `gocryptfs`/equivalent evaluation |
| **R-07** | Product | Scoring calibration drift or sparse-day gaming | Medium | Medium | Configurable `scoring_min_coverage_pct`, visible `partial` badge, forward-only versioning (`v1.0.0` preserved) |
| **R-08** | Product | Scope creep delaying usable vertical slices | High | Medium | Strict M0–M8 gates; defer attachments, nested trees, custom scripts, freeform canvas, light theme |
| **R-09** | Technical | Android 13+ sideloaded APK Restricted Settings (`OD-04`) | Medium | Low | One-time onboarding walkthrough |
| **R-10** | Technical | React 19 + Recharts / Tailwind v4 peer-dep quirks | Low | Low | Resolved cleanly in M1 (`package-lock.json` pinned, 0 errors) |
| **R-11** | Product | Manual logging fatigue | Medium | High | `<10s` typed quick-log, `Cmd/Ctrl + K`, defaults/templates |
| **R-12** | Security | Dynamic JSON payload abuse / DoS / IDOR via user-defined fields | Medium | High | Strict Pydantic v2 validator, `<=20` fields, `<=32 KiB` JSON, zero regex/`eval()`, cross-FK `user_id` checks |
| **R-13** | Integrity | Drift between `tracker_entries` and materialized `tracker_daily_summaries` | Low | High | Transactional upsert in same DB session + deterministic `POST /api/v1/calendar/rebuild` + parity tests |
| **R-14** | Product / Process | Double-counting overlapping templates or skipping M1 manual verification | Medium | Medium | Overlap warning on duplicate `template_key`/`connector_key`; strict `ARD-08` manual verification gate before M1 merge/tag |
| **R-15** | Security / Privacy | Ordinary private trackers (`visibility = 'private'`) are stored in standard SQLite on unencrypted `ext4` host (not AES-256-GCM) | Medium | High | Strict default-exclusion across APIs/UI/exports + log/error redaction + honest `R-06` notice; direct users needing cryptographic protection at rest to `gocryptfs` / gated Private Vault (`ARD-07`) |
| **R-16** | Product / Integrity | Ambiguous, overlapping, or gapped `range_tiers` rating brackets producing contradictory or silent `0` ratings | Medium | Medium | Strict interval boundary validator (`422 RATING_RULE_OVERLAP` / `RATING_RULE_GAP`), live test-value preview endpoint, `NULL` for unlogged/missing data, and explicit `rating_explanation_json` |
| **R-17** | Security / Availability | Resend email outage, credential misconfiguration, or outage-based email enumeration (`ARD-13`) | Medium | Medium | Default `EMAIL_RECOVERY_ENABLED=false`, `503` pre-DB when disabled, uniform `202` even on outage when enabled, `delivery_failed` token revocation, `APP_PUBLIC_BASE_URL` link origin lock, `.env` credential hygiene, offline M1 CLI fallback |
| **R-18** | Product / Integrity | Accidental permanent deletion of custom trackers/workspaces (`ARD-14`, `Q5`) | Low | High | Default UI to reversible **Archive**, explicit confirmation modal showing entry count on `DELETE /trackers/{id}`, `409 WORKSPACE_NOT_EMPTY` on non-empty workspace delete (**no force deletion**), preserve immutable `tracker_score_snapshots` |
| **R-19** | Security / Routing | FastAPI static SPA fallback shadows `/api/*` errors or enables path traversal (M6) | Low | High | Explicit `/api` guard returning JSON `404`; strict `resolve().is_relative_to(dist_root)` check; allowlisted root static files; dedicated traversal tests |
| **R-20** | Security / Privacy | PWA service worker caches auth, backups, exports, or private tracker responses (M6) | Low | High | Explicit read-only non-private GET allowlist; exclude `/auth/*`, `/backups*`, `/export*`, `/trackers/:id*`, and private query params; purge runtime cache on logout/expiry/delete |
| **R-21** | Operations | Desktop launcher leaves orphaned Uvicorn process or fails on port `8000` conflict (M6) | Medium | Medium | Delegate lifecycle to `systemd --user`; fallback PID file only when unit absent; verify health payload before opening Chrome; `notify-send` errors |
| **R-22** | Security / Integrity | Export leaks private trackers or permits spreadsheet formula injection (M6) | Low | High | Default `include_private=false` enforced server-side (`422` without `confirm_private=true`); CSV formula neutralization on non-numeric cells; zero sensitive payloads in logs |
| **R-23** | Data Integrity | CLI restore runs while live WAL-mode backend is active (M6) | Low | High | Refuse restore while TCP port responds or `.backup.lock` held; auto-create `pre_restore_*.db`; require `--confirm`; verify SHA-256 & `PRAGMA quick_check` before and after |
| **R-24** | Data Integrity | Verification/uninstall deletes real `backend/data/sankalpa.db` (M6) | Low | High | All automated tests and CDP checks use isolated temp DBs & ephemeral ports; `uninstall_desktop.sh` explicitly preserves `backend/data/` and `.env` |
