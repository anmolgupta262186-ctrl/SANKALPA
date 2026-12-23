# PROGRESS.md — SANKALPA Project Status & Decision Log

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Active State:** **M1/M2 Integration Reconciliation — Completed & Verified on `reconcile/m1-m2-integration` (`93` pytest, `25` Vitest, ruff/ruff-format/mypy strict, eslint/prettier/tsc/vite build, Alembic `0001 -> 0002a -> 0002b`, live API + CLI recovery regression, real Chrome `159.0.8154.58` `/favicon.svg` `200` / `0` `/favicon.ico` `404`s — NO merge into `master` / NO `m1-complete` tag yet)**  
> **M0 Checkpoint:** `af0b0e825ce7cf4af3ffb70a5acf8bc62cc6ec4b` (tag `m0-complete` on `master`)  
> **M1 Branch:** `milestone/m1-foundation` (`26f243e`, preserved unchanged; favicon `9aa9e8a` cherry-picked to `11f5c84` & `docs/ACCOUNT_RECOVERY.md` ported/updated on `reconcile/m1-m2-integration`) — **NOT yet merged or tagged `m1-complete`**  
> **M2 Branch & Tag:** `milestone/m2-platform-core` @ `d84a02d` (tag `m2-complete`, preserved unchanged; base of `reconcile/m1-m2-integration`)  
> **Last Updated:** 2026-12-23

---

## 1. Milestone Tracker

| Milestone | Title | Status | Notes |
| :---: | :--- | :--- | :--- |
| **M0** | Research & architecture | **Completed (`m0-complete`)** | Committed at `af0b0e8`, tagged `m0-complete` on `master` |
| **M1** | Project foundation & core app | **Verified & Reconciled on `reconcile/m1-m2-integration` — Awaiting Sign-Off** | Original `milestone/m1-foundation` preserved at `26f243e`. `ARD-08` verification completed; SVG favicon (`9aa9e8a` -> `11f5c84`), CLI recovery reset-token revocation fix (`997a3ae`), and M1/M2-updated `docs/ACCOUNT_RECOVERY.md` integrated on `reconcile/m1-m2-integration`. **Awaiting explicit user approval before merging to `master` or tagging `m1-complete`.** |
| **M2** | Core platform engine (`0002a` [`1`] + `0002b` [`10`] = `11` tables; `25` total) | **Tagged `m2-complete` (`d84a02d`) & Reconciled on Branch** | Original `milestone/m2-platform-core` and tag `m2-complete` preserved at `d84a02d` (10/10 Chrome CDP flows passed). Reconciled on `reconcile/m1-m2-integration` (`93` pytest, `25` Vitest, ruff/mypy/eslint/prettier/tsc/build, Alembic `0001 -> 0002a -> 0002b`, live API + CLI recovery regression, Chrome 159 `/favicon.svg` `200`). **Awaiting explicit approval before merging to `master`** *(Vault gated independently per `Q9`)* |
| **M3** | Full calendar suite & dashboard widgets | Not Started | 52–53w Yearly GitHub Heatmap, Weekly Matrix, interactive `sm`/`md`/`lg` widgets, dynamic `Cmd/Ctrl+K` (excludes private/Vault) |
| **M4** | Scoring `v2.0.0` & reflections (`0003`) | Not Started | `ARD-05` 8 conditions, configurable coverage, `v1.0.0` preserved, core reflections |
| **M5** | Analytics & intelligence (`0004`) | Not Started | Trends, comparisons, Pearson `r` (`n >= 14`), XP/streaks |
| **M6** | Android companion & telemetry (`0005`) | Not Started | Kotlin `minSdk 29`, sideloaded APK (`OD-04`), Tailscale HTTPS (`OD-03`), `connector_key` |
| **M7** | Notifications, PWA offline & sync | Not Started | WorkManager, IndexedDB outbox (`client_entry_id`), quiet-hours reminders |
| **M8** | Security, backups, E2E & release `v1.0.0` | Not Started | `sqlite3.backup()`, portable export, Playwright E2E, PG 16+ dry-run |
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
| [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md) | Executed | Executed 8-stage M2 plan (`0002a`/`0002b`, `ARD-01`–`ARD-15`, `Q1`–`Q12`; tagged `m2-complete` at `d84a02d`, reconciled on `reconcile/m1-m2-integration`, awaiting merge approval) |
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
- [ ] **Remaining Sign-Off Gate:** Explicit user approval before merging `reconcile/m1-m2-integration` into `master`, creating the `m1-complete` tag, or starting M3.

---

## 6. Next Steps

1. **M1/M2 Sign-Off Gate:** Review the `reconcile/m1-m2-integration` reconciliation report (`m2-complete` preserved at `d84a02d`; `milestone/m1-foundation` preserved at `26f243e`; `master` preserved at `af0b0e8`) and await explicit user approval before merging to `master`, creating `m1-complete`, pushing, or starting M3.
2. **Optional M2 UX Polish (Non-Blocking):** Consider inline category rename in `CategoryManagerModal`, percentage formatting (`50.0%` vs `0.5000`) for `yes_no` achievement rate, wider `Calendar view` select label, and deduplicating top-bar vs sticky bottom `Save Changes` button on `/settings`.
3. **Independent Vault Gate (`ARD-07` / `R-06` / `Q9`):** Evaluate `gocryptfs` independently without blocking M1/M2 sign-off before designing `000x_private_vault`.
