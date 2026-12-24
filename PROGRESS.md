# PROGRESS.md — SANKALPA Project Status & Decision Log

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Active State:** **M7 remediated on branch `milestone/m7-security-polish-v1` ([M7_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M7_PLAN.md)) — Desktop `v1.0.0` RC ready for final independent audit (NOT merged to `master`, NO M3–M7 tags, NOT pushed)**  
> **M0 Checkpoint:** `af0b0e825ce7cf4af3ffb70a5acf8bc62cc6ec4b` (tag `m0-complete` on `master`)  
> **Integrated Baseline (`master`):** `580c5ac2cddf3bc2eadb0726fc249eba10df90d6` (`merge: integrate M6 desktop and data sovereignty`; M5 merge @ `82a59e9`, docs @ `9609a3d`; `m2-complete` preserved unchanged @ `d84a02d`; `milestone/m6-desktop-sovereignty-pwa` preserved @ `3d572fb`; `milestone/m5-analytics-gamification` preserved @ `e114084`; `milestone/m4-scoring-reflection` preserved @ `85574d8`; `milestone/m3-dashboard-calendar` preserved @ `25861e5`; `milestone/m1-foundation` preserved @ `26f243e`; `reconcile/m1-m2-integration` preserved @ `bf05a58`)  
> **M4 Branch:** `milestone/m4-scoring-reflection` (preserved @ `85574d8`, merged via `--no-ff` into `master` @ `619528f`)  
> **M5 Branch:** `milestone/m5-analytics-gamification` (preserved @ `e114084`, merged via `--no-ff` into `master` @ `82a59e9`)  
> **M6 Branch:** `milestone/m6-desktop-sovereignty-pwa` (preserved @ `3d572fb`, merged via `--no-ff` into `master` @ `580c5ac`; zero migrations, no M6 tag created, not pushed)  
> **Last Updated:** 2026-12-24

---

## 1. Milestone Tracker

| Milestone | Title | Status | Notes |
| :---: | :--- | :--- | :--- |
| **M0** | Research & architecture | **Completed (`m0-complete`)** | Committed at `af0b0e8`, tagged `m0-complete` on `master` |
| **M1** | Project foundation & core app | **Completed & Integrated on `master` (`66ec757`)** | Original `milestone/m1-foundation` preserved at `26f243e`. Reconciled with M2 (`reconcile/m1-m2-integration` @ `bf05a58`) and integrated into `master` at `66ec757` (SVG favicon `11f5c84`, CLI reset-token revocation `997a3ae`, `docs/ACCOUNT_RECOVERY.md`). |
| **M2** | Core platform engine (`0002a` [`1`] + `0002b` [`10`] = `11` tables; `25` total) | **Tagged `m2-complete` (`d84a02d`) & Integrated on `master` (`66ec757`)** | Original `milestone/m2-platform-core` and tag `m2-complete` preserved unchanged at `d84a02d`. Integrated into `master` at `66ec757` *(Vault gated independently per `Q9`)*. |
| **M3** | Full calendar suite & dashboard widgets | **Completed & Integrated on `master` (`51118b8`)** | Original `milestone/m3-dashboard-calendar` preserved at `25861e5`. Integrated via `--no-ff` merge at `51118b8c9310a0530d57818de61e7472fdb89797` (no M3 tag created). Post-merge checks passed: `98` pytest, `32` Vitest, ruff/mypy/eslint/prettier/tsc/build, Alembic round-trip, real Chrome CDP desktop & mobile (`0` errors, `390/390`). |
| **M4** | Scoring `v2.0.0` & reflections (`0003`) | **Completed & Integrated on `master` (`619528f`)** | Original `milestone/m4-scoring-reflection` preserved at `85574d8` (6 feature/test/doc commits + pre-merge hardening commit). Integrated via `--no-ff` merge at `619528f7ae53946fcc1b43953bddf0c959e436c0` (no M4 tag created). Migration `0003_scoring_v2_and_reflections` (`19` active tables, `v1.0.0` preserved + `v2.0.0` seeded). Post-merge verified: `110` pytest, `38` Vitest, ruff/ruff-format/mypy strict (`85` files), eslint (`0` errors/`0` warnings)/prettier/tsc/vite build, Alembic `upgrade -> downgrade -> upgrade`, real Chrome `159.0.8154.58` CDP `19/19` desktop & mobile (`0` errors, `390/390`, real DB untouched). |
| **M5** | Analytics & intelligence (`0004`) | **Completed & Integrated on `master` (`82a59e9`)** | Original `milestone/m5-analytics-gamification` preserved at `e114084` (incl. route/tab/chart lazy code splitting). Integrated via `--no-ff` merge at `82a59e9b7d7fdf235238874c1d0a39337d9c73c6` (no M5 tag created, not pushed). Migration `0004_gamification_events` (`20` active tables). Post-merge verified: `119` pytest, `43` Vitest (`16` files), ruff/ruff-format (`134` files)/mypy strict (`128` source files), eslint (`0`/`0`)/prettier/tsc/vite build (`478ms`), Alembic `upgrade -> downgrade -> upgrade` (`20` tables, `quick_check: ok`), real Chrome `159.0.8154.58` CDP `21/21` desktop & mobile (`0` errors, `390/390`, real DB untouched). |
| **M6** | Desktop, backups, export, account & read-only PWA | **Completed & Integrated on `master` (`580c5ac`)** | Original `milestone/m6-desktop-sovereignty-pwa` preserved @ `3d572fb` (zero DB migrations, `0004` stays head, `20` domain tables; no M6 tag created, not pushed). Post-merge verified: `149` pytest (`5/5` targeted backup integrity/sidecar/restore tests), `79` Vitest (`18` files), ruff/ruff-format (`150` files)/mypy strict (`144` files), eslint (`0` errors, `1` pre-existing warning)/prettier/tsc/build (`367ms`, `PWA v2.0.0`, `145` precache entries), isolated Alembic round-trip (`quick_check: ok`, `fk_check: []`), real DB untouched. Real Chrome `159.0.8154.58` CDP SW/purge/mobile checks (`0` errors, `0` external fonts, `390/390`) verified pre-merge on M6 branch. |
| **M7** | Security audit, UX polish & desktop `v1.0.0` RC | **Remediated on `milestone/m7-security-polish-v1`** | Zero DB migrations (`0004` single head). OWASP headers/CSP, production OpenAPI disable, bounded rate limiting (`429` + `Retry-After`), `X-Request-ID` validation, Alembic `NullPool` + fail-closed URL resolution, authoritative `SANKALPA_ENV_FILE` isolation & consistent systemd/launcher scripts, UX/a11y polish (`0` ESLint warnings), release docs (`README.md`, `UBUNTU_DESKTOP.md`, `RELEASE_CHECKLIST.md`, `RELEASE_NOTES_v1.0.0.md`), and honest real-DB incident disclosure in `M7_PLAN.md`. Verified: `165` pytest, `84` Vitest, ruff/mypy/eslint/prettier/tsc/build clean. **NOT merged to `master`, NO tag, NOT pushed; ready for final independent audit.** |
| **M8** | Android companion, telemetry & sync (`0005`, `v1.1.0`) | Not Started | Kotlin `minSdk 29`, sideloaded APK (`OD-04`), Tailscale HTTPS (`OD-03`), `connector_key`, deferred offline mutation outbox & WorkManager sync |
| **Gate** | Private Vault (`000x_private_vault`) | **Gated (`ARD-07` / `R-06`)** | Blocked until separate `gocryptfs`/encrypted-storage evaluation is approved |

---

## 2. Canonical Documentation Set (Revised 2026-12-21)

| Document | Status | Summary |
| :--- | :---: | :--- |
| [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) | Updated | Platform v2.0 layout, declarative/validation rules, cross-FK isolation, secret/reset-token rules, `ARD-08` gate |
| [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) | Updated | Approved `ARD-01`–`ARD-08` + §14 UX Gap Audit (`ARD-09`–`ARD-12`) + §15 M2 Requirements (`ARD-13`–`ARD-14`) + §16 Multi-Entry & Aggregation (`ARD-15`, `Q10`–`Q12`) |
| [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) | Updated | Platform v2.0 (`P01`–`P12`), `US-P1`–`US-P19`, Resend email recovery, unrestricted trackers/delete, multi-entry aggregation (`ARD-15`), `range_tiers`, manual marks, private trackers, Settings UX |
| [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) | Updated | Preserved research (A–E), 8 core mechanisms (incl. optional Resend recovery & reusable aggregation engine `ARD-15`), API map, platform-aligned §8.2–§8.3 |
| [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) | Updated | Schema v2.2.0 (**`25` approved canonical tables**), linear `0001 -> 0002a -> 0002b -> 0003..0005`, `field_aggregates_json` & refined chronological index (`ARD-15`), `tracker_categories.workspace_id` `NN CASCADE`, `trackers.workspace_id` nullable `SET NULL` |
| [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) | Updated | Two-layer rating vs scoring (`ARD-09` approved), 8th rule `range_tiers`, aggregation independence (`ARD-15`), delete snapshot preservation (`ARD-14`), `v1.0.0` preserved |
| [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) | Updated | Auth recovery UX (`ARD-13`), zero hardcoded domain nav, reusable multi-entry & aggregation UI (`ARD-15`), Archive vs Delete modal (`ARD-14`), Calendar-first, Private Trackers (`Q7`), Settings sticky Save/Discard |
| [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) | Updated | Approved M2 (`11` tables; `25` total, `ARD-01`–`ARD-15`) vs M3 split (`Q6`), `ARD-08`/`ARD-07` gates, risk register (`R-01`–`R-18`) |
| [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md) | Updated | Current status, approved `ARD-01`–`ARD-15` (w/ rationale & consequences), resolved `Q1`–`Q12`, `25`-table accounting, M1 gate, next steps |
| [M1_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M1_PLAN.md) | Preserved | Executed M1 foundation checkpoint reference (unmodified) |
| [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md) | Executed | Executed 8-stage M2 plan (`0002a`/`0002b`, `ARD-01`–`ARD-15`, `Q1`–`Q12`; tagged `m2-complete` at `d84a02d`, integrated on `master` @ `66ec757`) |
| [M5_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M5_PLAN.md) | Executed | Executed M5 Analytics, Trends, Correlations & Gamification plan (`0004_gamification_events`, `milestone/m5-analytics-gamification` preserved @ `e114084`, integrated on `master` @ `82a59e9`) |
| [M6_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M6_PLAN.md) | Executed | All 6 M6 stages implemented, security-hardened & integrated on `master` @ `580c5ac` (`milestone/m6-desktop-sovereignty-pwa` preserved @ `3d572fb`; zero migrations) |
| [docs/ACCOUNT_RECOVERY.md](file:///home/anmol-gupta/Projects/SANKALPA/docs/ACCOUNT_RECOVERY.md) | **Ported & Updated** | Local-only CLI recovery (`backend/app/cli/recover_account.py`), WAL-aware backup, Argon2id update, atomic session & reset-token revocation, M1-only compatibility, and optional M2 Resend email recovery (`ARD-13`, `EMAIL_RECOVERY_ENABLED=false` default) |

---

## 3. Approved ARD Decisions Log (`ARD-01`–`ARD-08`, Approved 2026-12-21)

| ID | Decision | Status | Key Terms / Conditions |
| :--- | :--- | :---: | :--- |
| **ARD-01** | Hybrid Relational Core + Typed JSON Entry Payload + Materialized `tracker_daily_summaries` | **Approved** | Summaries deterministically rebuildable from canonical records |
| **ARD-02** | All 10 proposed core field types for v1.0 | **Approved** | `boolean`, `number`, `duration`, `rating`, `checklist`, `text`, `select`, `multi_select`, `currency`, `time_of_day` |
| **ARD-03** | Workspaces → Categories → optional 1-level Subcategories | **Approved** | Max depth 1, cycle-free, reserved core-slug protection |
| **ARD-04** | Daily Reflection core; Goals optional Starter Template | **Approved** | Reflection on `/daily/:date`; Goals in `starter.goal_completion` |
| **ARD-05** | Configurable Scoring `v2.0.0` | **Approved w/ Conditions** | (1) Independent tracking/calendar/scoring; (2) missing ≠ failure; (3) configurable `scoring_min_coverage_pct`; (4) immutable snapshots & versions; (5) optional opt-in participation; (6) anti-double-counting; (7) declarative rules only (zero `eval()`/user code); (8) `v1.0.0` historically preserved |
| **ARD-06** | Dashboard customization | **Approved** | Add/remove/pin/reorder + responsive `sm`/`md`/`lg` presets (`dashboard_widgets`) |
| **ARD-07** | Private Vault gating | **Approved** | Remains gated on separate encrypted-storage evaluation (`gocryptfs` or equivalent per `R-06`) |
| **ARD-08** | M1 release & Git sequence | **Approved (Modified)** | **Do NOT merge M1 or tag `m1-complete` yet.** Complete manual browser verification → fix issues → verify working tree & branch history → present final M1 readiness report → wait for explicit user approval |

### Individually Approved ARD Amendments (`ARD-09`–`ARD-15`, Approved 2026-12-21)

| ID | Amendment | Status | Rationale | Consequences |
| :--- | :--- | :---: | :--- | :--- |
| **ARD-09** | Per-Tracker Rating Engine & `range_tiers` | **Approved (2026-12-21)** | Intuitive bracketed ratings on custom scales without forcing global Daily Performance Score or unsafe scripts | Adds `rating_*` & `'range_tiers'` CHECK on `trackers`, `computed_rating`/`rating_scale_max`/`rating_explanation_json` on summaries, `POST /trackers/rating-preview` |
| **ARD-10** | Manual Calendar Date Marking & Status Presets | **Approved (2026-12-21)** | Calendar-first marking/notes without creating unrelated trackers | Adds `calendar_status_presets` & `calendar_day_marks` (`+2` tables in `0002b`), historical snapshots, `unlogged` vs `missed` |
| **ARD-11** | Private User-Created Trackers (`Q7`) | **Approved (2026-12-21)** | Low-friction UI/query separation for sensitive habits prior to Vault evaluation | Uses **session auth + `hide_private_mode` + backend authz** (**NOT encryption and NOT a separate security boundary**); log/error redaction; `R-06` notice |
| **ARD-12** | M2/M3 Split, Nav Cleanup & Settings Redesign | **Approved (2026-12-21)** | Ships focused M2 while resolving M1 UX audit gaps | Retires legacy domain routes; sticky Save/Discard bar w/ legacy `targets_json` compat; **Yearly Heatmap & Weekly Matrix stay in M3 (`Q6`)** |
| **ARD-13** | Optional Email Password Recovery via Resend (`Q2`, `Q3`) | **Approved (2026-12-21)** | Modern self-service reset while preserving offline local-first operation | Adds `0002a_password_reset_tokens` (`+1` table, **`30`-min TTL**); promotes **`httpx`** runtime dep; disabled by default (`EMAIL_RECOVERY_ENABLED=false`); anti-enumeration (`503`/`202`); offline CLI preserved |
| **ARD-14** | Complete Custom Workspace, Category & Tracker Lifecycle (`Q4`, `Q5`, `Q8`) | **Approved (2026-12-21)** | Full user control without forced hierarchy or accidental bulk deletion | **Archive default**; confirmed `DELETE /trackers/{id}` preserves immutable `tracker_score_snapshots`; `DELETE /categories/{id}` `SET NULL`; `DELETE /workspaces/{id}` `409` (**no force delete**); nullable `trackers.workspace_id`; `status_label_snapshot`; `single_daily` upsert **`200 OK`** |
| **ARD-15** | Flexible Multi-Entry Tracking, Universal Modes (`manual_input`/`yes_no`) & Reusable Aggregation Engine (`Q10`–`Q12`) | **Approved (2026-12-21)** | Full Expense, Nutrition, Study, Water & custom tracking (manual values, simple binary Yes/No, or declarative threshold Yes/No) without hardcoded modules or extra tables | **`0` new tables / `0` additional columns** (`11` M2 / `25` canonical total preserved). `4` justified columns in `0002b`: `trackers.tracking_mode`, `trackers.target_config_json` (nullable for `simple_binary` `yes_no`; 6 operators for `threshold_condition`; zero `eval()`, `422 INVALID_TARGET_CONFIG`, `409 TRACKING_MODE_LOCKED`), `tracker_entries.target_snapshot_json` (frozen target metadata only — `observed_value` & `evaluation_source` stored in `values_json`, `primary_boolean_value` canonical, XOR rule `422 AMBIGUOUS_TARGET_INPUT`/`OBSERVED_VALUE_UNSUPPORTED`, `422 RESERVED_FIELD_KEY`), `tracker_daily_summaries.status_source` (achieved/mixed `partial`/not achieved/manually marked/exemption/unlogged) + `field_aggregates_json` (w/ `unit_snapshot`), refined chronological index, `trackers/target_evaluator.py`, `trackers/aggregation_engine.py`, `GET /api/v1/trackers/{id}/aggregations` (`SUM`/`AVG`/`MIN`/`MAX`/`COUNT`/`latest`, **exact `Decimal` / zero float**, `422 INCOMPATIBLE_AGGREGATION_MODE`, deterministic `daily`/`weekly`/`monthly`/`custom` `<= 400d`, `group_by_field_key` w/ `overlap_notice`), `ARD-09` `422 INCOMPATIBLE_RATING_RULE` & `ARD-11` `condition_label` redaction, tz-safe `record_date`, dual-date PATCH & final-delete reset, forward-only config (`409 ENTRY_MODE_CONFLICT`), `user_id`/`ARD-11` authz, scoring independence, enriched manual `starter.nutrition` seed (Expense & Nutrition templates only), reusable `TrackerEntriesList`/`TrackerAggregationSummary` UI |

### Resolved M2 Open Decisions (`Q1`–`Q12`, Approved 2026-12-21)

| ID | Topic | Approved Decision |
| :---: | :--- | :--- |
| **Q1** | `ARD-09`–`ARD-14` | Recorded individually as **Approved** with rationale & consequences |
| **Q2** | Resend transport | Promote **`httpx`** to runtime dependency |
| **Q3** | Reset token TTL | **`30` minutes** default (`10..60` configurable) |
| **Q4** | Standalone trackers | Allow **`trackers.workspace_id = NULL`** (`tracker_categories.workspace_id` remains `NOT NULL CASCADE`) |
| **Q5** | Non-empty workspace delete | Keep **`409 WORKSPACE_NOT_EMPTY`** (**no force deletion**) |
| **Q6** | Yearly Heatmap & Weekly Matrix | Keep in **M3** |
| **Q7** | Ordinary private trackers (`ARD-11`) | **Session auth + `hide_private_mode` + strict backend authz** (NOT encryption or separate security boundary) |
| **Q8** | `single_daily` duplicate `POST` | **Upsert** returning **`200 OK`** |
| **Q9** | `gocryptfs` evaluation (`ARD-07`) | Evaluate **independently** without blocking M1 sign-off or M2 planning |
| **Q10** | `entry_mode` transitions (`ARD-15`) | Approve `single_daily → multi_entry` forward-only; reject `multi_entry → single_daily` with **`409 ENTRY_MODE_CONFLICT`** whenever any date has `> 1` entry; never auto-delete, merge, or overwrite historical entries |
| **Q11** | `group_by_field_key` behavior (`ARD-15`) | Single-valued fields = disjoint partitions (`is_disjoint_partition: true`, `share_pct` sums to `100.00%`); `multi_select` = non-disjoint partitions (**`is_disjoint_partition: false`, `share_pct: null`**) w/ explicit `overlap_notice` & UI warning not to sum overlapping group totals |
| **Q12** | Empty periods vs explicit zero (`ARD-15`) | Empty periods return `has_entries: false`, `entry_count: 0`, `count: 0`, `sum/avg/min/max: null`; explicit numerical zero stays a valid logged entry (`has_entries: true`, `entry_count: 1`, `count: 1`, `sum: "0.00"`) |

> [!NOTE]
> **Reconciled Table-Count Accounting (`25` Active Approved Canonical Tables):** `ARD-01`–`ARD-08` baseline = `22` tables (`5` M1 + `8` `0002b` + `3` M4 + `1` M5 + `4` M6–M7 + `1` gated Vault). With approved **`ARD-10`** (`+2` calendar tables in `0002b`) and approved **`ARD-13`** (`+1` `password_reset_tokens` table in `0002a`), the **active approved canonical target is `25` tables** (`11` in M2 across linear `0001 -> 0002a -> 0002b`). Historical matrix: `22` (base) / `23` (+`ARD-13`) / `24` (+`ARD-10`) / **`25` (active approved)**.

### 10 Additional Architectural Requirements Tracked
1. `tracker_fields` validate every entry payload. · 2. Archived trackers/fields preserve history. · 3. User-customizable calendar status labels & colors. · 4. Individual & overall calendar views. · 5. Blank workspace or optional templates on start. · 6. User-created modules separate from Core System. · 7. DB + API ownership/isolation enforcement. · 8. Minimal complexity with SQLite initial DB. · 9. Rebuildable materialized daily summaries. · 10. Future Android tracking & sync without schema redesign.

---

## 4. Preserved M0 Decisions (`OD-01`–`OD-09`, Approved 2026-12-21)

| ID | Area | Approved Decision |
| :---: | :--- | :--- |
| **OD-01** | Environment | **Python `3.12`** pinned via `uv` (`.python-version`) |
| **OD-02** | Security | `R-06` amendment: host `ext4` preserved, `0o700`/`0o600` OS perms (not encryption at rest), **no `sqlcipher3`**, Vault gated on `gocryptfs`/equivalent (`ARD-07`) + AES-256-GCM |
| **OD-03** | Sync Transport | **Tailscale HTTPS** for Android-to-laptop sync |
| **OD-04** | Android Distro | **Personal sideloaded APK** (`minSdk = 29`) for v1.0 |
| **OD-05** | Missing Data | **`normalize_active`** default (`missing` never defaults to `0`) |
| **OD-06** | Partial Inputs | Include `partial` immediately with a **visible `partial` badge** |
| **OD-07** | Vault Signal | Anonymized restraint signal **OFF by default**, opt-in in `/settings` |
| **OD-08** | Targets & History | Editable configurable targets (zero hardcoding); formula versioning preserved; midnight study → start date |
| **OD-09** | UI Theme | **Dark-only Obsidian theme** for v1.0 (tokenized for future light theme) |

---

## 5. M1 Status Checklist & Integration Reconciliation

- [x] Branch created from `m0-complete` (`af0b0e8`).
- [x] Stages 1–5 implemented (`a4c4db3`, `b04c11b`, `e2263bb`, `b2886e9`, `c718c86`, `c11cc07`).
- [x] Post-Stage-6 security hardening (`837a846`: `SEC-M1`, `SEC-L1`–`SEC-L4`).
- [x] Cross-tab refresh coordination via Web Locks (`8f21e00`).
- [x] Local-only emergency account recovery CLI (`3f9f262`).
- [x] **Reconciliation (`reconcile/m1-m2-integration`):** SVG favicon (`9aa9e8a`) cherry-picked cleanly as `11f5c84` (`frontend/public/favicon.svg`, `frontend/index.html`).
- [x] **Reconciliation (`reconcile/m1-m2-integration`):** CLI recovery revokes active password-reset tokens atomically on M2+ schemas while preserving M1-only compatibility (`997a3ae`, regression tests included).
- [x] **Reconciliation (`reconcile/m1-m2-integration`):** Ported and updated [docs/ACCOUNT_RECOVERY.md](file:///home/anmol-gupta/Projects/SANKALPA/docs/ACCOUNT_RECOVERY.md) for M1 CLI + optional M2 Resend email recovery (`ARD-13`).
- [x] **`ARD-08` Verification Completed:** `93` pytest, `25` Vitest, `ruff`/`ruff format`/`mypy --strict`, `eslint`/`prettier`/`tsc`/`vite build`, Alembic `0001 -> 0002a -> 0002b`, live API + CLI recovery regression, and real Chrome `159.0.8154.58` CDP favicon verification (`/favicon.svg` `200` `image/svg+xml`, `0` `/favicon.ico` `404`s, `0` console/page errors; only expected unauthenticated `POST /api/v1/auth/refresh` `401` on `/login`; real `backend/data/sankalpa.db` untouched).
- [x] **Integration Merge (`master` @ `66ec757`):** Verified M1 + M2 reconciliation merged cleanly into `master` (`m2-complete` preserved at `d84a02d`; `milestone/m1-foundation` preserved at `26f243e`).
- [x] **M3 Implementation & Verification (`milestone/m3-dashboard-calendar`):**
  - Zero new DB migrations (`0002b_configurable_platform_core` remains head).
  - Backend: `local_today()` tz helper, `GET /api/v1/calendar/heatmap`, `GET /api/v1/trackers/{id}/calendar/heatmap`, `GET /api/v1/calendar/week`, `include_entries=true` on `GET /api/v1/calendar/day/{date}/summaries`, `GET /api/v1/dashboard/today` batched read, `POST /api/v1/dashboard/widgets/reset`, `MAX_WIDGETS_PER_USER = 24`.
  - Frontend: `HeatmapGrid`, `SelectedDayDetailPanel`, `YearlyHeatmapView`, `WeeklyCellModal`, `WeeklyMatrixView`, unified `CalendarPage` (`Month | Year | Week`), `PrivateTrackerCalendarView` (`Month | Year`), `WidgetCard`, `AddWidgetModal`, `DashboardWidgets`, upgraded `DashboardPage`, dynamic `CommandPalette`, and all 4 M2 UX polish fixes (inline category rename/restore, `%` Achievement Rate, widened Calendar view select, single sticky Settings Save bar).
  - Verification: `98` pytest, `32` Vitest, ruff/ruff-format/mypy strict, eslint (`0` errors, `0` warnings)/prettier/tsc/vite build, Alembic `upgrade -> downgrade -> upgrade`, real Chrome `159.0.8154.58` desktop (`1440×900`) & mobile (`390×844`) (`0` console/page/network errors, `390/390` overflow-free, real `backend/data/sankalpa.db` untouched).
  - Performance (10 trackers × 365 days = 3,650 rows): heatmap `73.8ms`, week matrix `68.3ms`, dashboard today `31.8ms` (small seeded DB: `12.2ms`, `8.6ms` leap, `7.4ms`, `23.0ms`).
- [x] **M3 Integration Merge (`master` @ `51118b8`):** `milestone/m3-dashboard-calendar` preserved at `25861e5` and integrated via `--no-ff` merge (no M3 tag created).
- [x] **M4 Pre-Merge Review, Hardening & Integration (`milestone/m4-scoring-reflection` @ `85574d8` → `master` @ `619528f`):**
  - Pre-merge review fixes (`85574d8`): Euclidean `_mod1440` circular minute math (fixes midnight-wrapping `time_of_day` `target_band` & default `max_deviation`), `neutral_baseline` consistency for excluded `partial` trackers across overall & group summaries, unknown `field_key` `422` validation, exact `int` `score_bands`, half-configured scoring rule guard on create/update, historical snapshot masking after `standard → private` transition, deterministic history ordering (`is_current DESC`), `0003` downgrade resetting `active_formula_version` `v2.0.0 → v1.0.0`, free-form `range_tiers` JSON editor buffer, and component keys on date/snapshot switches.
  - Post-merge verification on `master` @ `619528f`: `110` pytest, `38` Vitest, ruff/ruff-format/mypy strict (`85` files), eslint (`0` errors/`0` warnings)/prettier/tsc/vite build, Alembic single-head `upgrade → downgrade → upgrade` (`19` tables, `v1.0.0` + `v2.0.0`), and real Chrome `159.0.8154.58` CDP `19/19` desktop (`1440×900`) & mobile (`390×844`) (`0` console/page/HTTP errors, `390/390` overflow-free, real `backend/data/sankalpa.db` untouched).
- [x] **M5 Implementation, Code Splitting & Integration (`milestone/m5-analytics-gamification` @ `e114084` → `master` @ `82a59e9`):**
  - Migration `0004_gamification_events` (`20` active tables, `uq_gamification_user_code`, `milestone_bonus`, `user_settings.gamification_enabled`, `dashboard_widgets` `'analytics_trend'`, `idx_tss_user_daily_score`).
  - Read-only exact-`Decimal` Analytics & Pearson `r` (`n >= 14`) engine, decoupled append-only Gamification engine (`XP`, levels, non-punishing streaks w/ 1/7d grace token, 22 catalog rewards), `/analytics` (6 tabs), live Dashboard `streak_xp` & `analytics_trend` widgets, Settings `gamification_enabled` toggle, route/tab/chart lazy code splitting (`e114084`), and 3 M4 UI polish fixes.
  - Post-merge verification on `master` @ `82a59e9`: `119` pytest, `43` Vitest (`16` files), ruff/ruff-format (`134` files)/mypy strict (`128` source files: `app` + `tests`), eslint (`0` errors/`0` warnings)/prettier/tsc/vite build (`478ms`), isolated Alembic single-head `upgrade → downgrade → upgrade` (`20` tables, `quick_check: ok`), and real Chrome `159.0.8154.58` CDP `21/21` desktop (`1440×900`) & mobile (`390×844`) (`0` console/page/HTTP errors, `390/390` overflow-free, real `backend/data/sankalpa.db` untouched).
- [x] **M6 Implementation, Security Hardening & Integration (`milestone/m6-desktop-sovereignty-pwa` @ `3d572fb` → `master` @ `580c5ac`):**
  - Zero new DB migrations (`0004_gamification_events` remains single head, `20` active domain tables + `alembic_version`); zero new Python runtime dependencies.
  - Stage 1: Single-origin SPA serving (`backend/app/core/static_spa.py`, `_NonApiSpaRoute` preserving `/api` `404`/`405`, traversal/symlink guards, immutable `/assets`, allowlisted root PWA files).
  - Stage 2: Online SQLite backups (`backend/app/modules/backups/`) + CLI backup/restore (`app/cli/backup.py`, `app/cli/restore.py`), `sqlite3.Connection.backup()`, `0o700`/`0o600`, `fcntl.flock` `409`, SHA-256 `manifest.json`, retention pruning, no HTTP restore endpoint, `pre_restore_*.db` safety copy.
  - Stage 3: Portable JSON & CSV ZIP export (`backend/app/modules/exports/`), 20-table accounting, exact `Decimal` strings, `ARD-11` default private exclusion + `422 PRIVATE_EXPORT_CONFIRMATION_REQUIRED`, CSV formula-injection neutralization preserving pure negative numeric decimals, `Cache-Control: no-store`.
  - Stage 4: Account self-service (`AuthenticatedSession`, `/api/v1/auth/change-password` rotating to a new `family_id`, `/auth/sessions`, `/auth/sessions/{id}`, `/auth/sessions/revoke-others`, `DELETE /api/v1/account` with Argon2id + email + phrase check, `ON DELETE CASCADE`, `PRAGMA wal_checkpoint(TRUNCATE)` + `VACUUM`, and honest SQLite erasure notice).
  - Stage 5: Self-hosted `@fontsource/inter` & `@fontsource/jetbrains-mono` (`0` Google Fonts links, `40` `.woff2` files), `vite-plugin-pwa@2.0.0` (`generateSW`, `precache 145 entries`, `manifest.webmanifest`, `sw.js`, PNG icons), strict read-only `sankalpa-readonly-api-v1` Workbox allowlist + logout/expiry/delete cache purge, `OFFLINE_READ_ONLY` mutation guard, offline badge/banner, reorganized non-nested Settings UI (`BackupExportSection`, `AccountSecuritySection`, `UpcomingSections`).
  - Stage 6: Ubuntu desktop packaging (`packaging/linux/*.{service.in,timer,desktop.in}`) & scripts (`scripts/{sankalpa-desktop.sh,install_desktop.sh,uninstall_desktop.sh}`), with loopback `APP_HOST` enforcement, fallback chain (`google-chrome` → `chromium` → `xdg-open`), foreign-port detection, clean `--stop` shutdown, and data-preserving uninstall.
  - Post-merge verification on `master` @ `580c5ac`: `149` pytest (`5/5` targeted backup integrity/sidecar/restore tests), `79` Vitest (`18` files), `ruff check`/`ruff format --check` (`150` files), `mypy --strict` (`144` files), `eslint` (`0` errors, `1` pre-existing warning), `prettier --check`, `tsc --noEmit`, `vite build` (`367ms`, `PWA v2.0.0`, `145` precache entries), isolated Alembic round-trip (`0004_gamification_events` single head, `20` domain tables, `quick_check: ok`, `fk_check: []`), real `backend/data/sankalpa.db` untouched (`c08eddebf1333bc1d9fc95f0a956a00b18797fd2cc0a6b862dcd60084d7f60c9`). Real Chrome `159.0.8154.58` CDP SW/purge/mobile checks (`0` errors, `0` external fonts, `390/390`) verified pre-merge on M6 branch.
  - Known limitations & remaining risks: unencrypted `ext4` host (Vault gated under `ARD-07`/`R-06`); offline writes & sync deferred to M8; SQLite `VACUUM` logical compaction vs SSD wear-leveling erasure notice; OWASP headers/CSP, rate limiting, Playwright E2E, and PG 16+ dry-run scheduled for M7; 1 pre-existing ESLint warning (`react-refresh/only-export-components`) and 1 pre-existing `StarletteDeprecationWarning`.
- [x] **M7 Pre-Merge Audit Remediation (`milestone/m7-security-polish-v1`):** Authoritative `SANKALPA_ENV_FILE` isolation with deterministic relative path resolution, fail-closed Alembic URL resolution (removed `alembic.ini` fallback), deduplicated `/usr/bin/env` launcher execution, systemd `Environment="SANKALPA_ENV_FILE=..."` (avoiding `EnvironmentFile=` inline-comment issues), live `FragmentPath` mismatch checks, fail-closed missing/empty explicit env checks, `.desktop` env/port propagation, base-10 `APP_PORT` & loopback `APP_HOST` validation, backup-before-upgrade env handling, `rate_limit_enabled` guard on failed-login recording, strengthened env/launcher & rate-limit regression tests, and corrected release docs (incl. honest real-DB incident disclosure in `M7_PLAN.md`).
- [ ] **Remaining Gate:** Final independent audit sign-off and explicit user approval before merging M7 to `master`, creating M3–M7 / `v1.0.0` tags, or pushing.

---

## 6. Next Steps

1. **M7 Final Independent Audit (`v1.0.0` RC on `milestone/m7-security-polish-v1`):** Re-audit remediation fixes (`SANKALPA_ENV_FILE` isolation, fail-closed Alembic, rate-limit regression tests, and corrected release docs) before merging to `master` or tagging `v1.0.0`.
2. **Optional Live Desktop Install:** Run `scripts/install_desktop.sh` (optionally `--with-backup-timer`) once ready to install SANKALPA into `~/.config/systemd/user/` and GNOME Applications.
3. **Independent Vault Gate (`ARD-07` / `R-06` / `Q9`):** Evaluate `gocryptfs` independently before designing `000x_private_vault`.
4. **Optional Tagging / Push:** Awaiting explicit user approval to merge M7, create M3–M7 / `v1.0.0` tags, or push `master` to GitHub.
