# M2_PLAN.md — SANKALPA Milestone 2 Implementation Plan (Core Platform Engine)

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Milestone:** **M2 — Core Platform Engine (`0002_configurable_platform_core`, 10 tables)**  
> **Status:** **Corrected Design — Pending Approval of Proposed `ARD-09`–`ARD-12` & `ARD-08` Gate (ZERO code written)**  
> **Baseline Checkpoints Preserved:** `M0` (`af0b0e8`, tag `m0-complete` on `master`) · `M1` (`8f21e00` on `milestone/m1-foundation` — **NOT yet merged or tagged `m1-complete` per modified `ARD-08`**)  
> **Date:** 2026-12-21  
> **Canonical References:** [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) · [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) · [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md)

---

## 0. Preconditions, Gates & Scope Guardrails

### 0.1 Mandatory Pre-Execution Gates
1. **Modified `ARD-08` (M1 Release Gate):** Do **NOT** begin M2 implementation, merge `milestone/m1-foundation`, or tag `m1-complete` until:
   - Pending M1 manual browser verification is completed.
   - Any discovered M1 issues are resolved.
   - Working tree and branch history are verified clean.
   - Final M1 readiness report is presented and explicitly approved by the user.
2. **Branching Rule (After Approval):** Create `milestone/m2-platform-core` from the approved checkpoint. Never rewrite `0001_initial_core_tables.py`.
3. **`ARD-07` / `R-06` Vault Gate:** Private Vault (`private_vault_entries`, `000x_private_vault`) stays **strictly excluded** from M2 until the separate `gocryptfs` (or equivalent user-space encrypted storage) evaluation is approved.

### 0.2 Strict M2 Scope Boundaries *(Updated per Proposed `ARD-09`–`ARD-12`)*

| In Scope for M2 | Explicitly Out of Scope (Deferred to M3+) |
| :--- | :--- |
| Additive Alembic migration `0002_configurable_platform_core` (**`10` tables** + `10` `system_starter` template seeds + new `trackers`/`tracker_daily_summaries` columns) | Private Vault encryption/table/routes (`ARD-07` / `R-06` gate) |
| `workspaces` & `tracker_categories` (max 1-level subcategory, reserved core slugs, soft-archive/restore) | 52–53 week Yearly GitHub Heatmap & Weekly Tracker × 7-Day Matrix UI (M3) |
| Guided **Add Tracker** wizard (`AddTrackerModal` / `/trackers/new`) + separate **`+ Create Workspace`** flow, `trackers` & `tracker_fields` Builder (all 10 `ARD-02` field types, `status_config_json`, immutable `field_key`) | Interactive drag/pin/reorder bento grid UI on `/` (M3) |
| **Per-Tracker Configurable Rating Engine (`ARD-09`):** `range_tiers` (8th declarative rule) + 6 single-field rules, configurable `scale_min`/`scale_max`, overlap/gap validation, `NULL` missing data, `rating_explanation_json`, `POST /api/v1/trackers/rating-preview` | Dynamic `Cmd/Ctrl + K` indexing active standard trackers, workspaces & date jumps (M3) |
| **Calendar-First Foundation (`ARD-10`):** `calendar_status_presets` (lazy-seeded `green`/`yellow`/`red`/`neutral` + custom), `calendar_day_marks` (zero-tracker overall + per-tracker marks + notes), working `/calendar` (Monthly view), `/daily/:date` Inspector, separate Per-Tracker Calendar, `tracker_daily_summaries` upsert & deterministic rebuild (`POST /api/v1/calendar/rebuild`) | Overall Daily Performance Score `v2.0.0` engine, `0003`, `daily_scores`, `tracker_score_snapshots`, `composite_weighted`, `reflections` (M4) |
| **Private User-Created Trackers (`ARD-11`):** `visibility='private'`, strict default-exclusion across lists/Overall Calendar/Dashboard(`422`)/`Cmd/Ctrl+K`/Analytics/Default Exports, separate calendar, `scoring_enabled=false` until explicit confirmation, log/error redaction in `core/logging.py` & `core/errors.py` | Cross-tracker analytics, Pearson `r`, `gamification_events` (M5) |
| Strict dynamic Pydantic v2 entry validator (`trackers/validator.py`, exact `Decimal`, hard caps, zero `eval()`), `tracker_entries` CRUD (`single_daily`/`multi_entry`, partial-unique `client_entry_id`, `source`) | Android Kotlin companion, `0005`, `UsageStatsManager` sync (M6–M7) |
| `tracker_templates` (10 starters incl. `starter.goal_completion` + user "Save as Template" + 1-click instantiate) & `dashboard_widgets` API foundation | PWA service worker & IndexedDB offline outbox (M7) |
| **Navigation, Dashboard & Settings Redesign (`ARD-12`):** Retire/redirect legacy M1 fixed domain routes (`/study`, `/screen-time`, `/nutrition`, `/fitness`, `/finance`, `/habits`, `/goals`), update `MobileBottomNav`/`MoreDrawer`/`CommandPalette`, replace synthetic 10-category sample `/` preview with clean onboarding, redesign `/settings` with sticky bottom Save/Discard bar, dirty indicator, inline validation, and collapsible legacy `targets_json` accordion (`GET/PATCH /api/v1/settings` 100% backward-compatible) | Safe backup/restore scripts, Playwright E2E, PostgreSQL dry-run (M8), file/image attachments, rich-text field editors, arbitrary nested trees, light theme (`OD-09`) |

---

## 1. Exact Proposed Repository Additions & Modifications (M2)

### 1.1 Backend (`backend/`)
```text
backend/
├── alembic/versions/
│   └── 0002_configurable_platform_core.py       # 10 tables + partial unique indexes + 10 starter seeds
├── app/
│   ├── main.py                                  # [MODIFY] Mount workspaces, trackers, templates, calendar, dashboard routers
│   ├── core/
│   │   ├── logging.py                           # [MODIFY] Extend sensitive key redaction (notes, values_json, private tracker metadata)
│   │   └── errors.py                            # [MODIFY] Ensure validation 422/500 envelopes never echo sensitive field values/notes
│   ├── models/
│   │   └── registry.py                          # [MODIFY] Import M2 ORM models (10 tables) for Alembic metadata
│   └── modules/
│       ├── workspaces/
│       │   ├── __init__.py
│       │   ├── models.py                        # Workspace, TrackerCategory
│       │   ├── constants.py                     # RESERVED_CORE_SLUGS, ALLOWED_ICONS, COLOR_TOKENS
│       │   ├── schemas.py                       # Create/Update/Read/Reorder DTOs
│       │   ├── repository.py                    # Strict user_id scoping + cross-FK ownership checks
│       │   ├── service.py                       # Slug guard, depth<=1 & cycle checks, archive/restore
│       │   └── router.py                        # /api/v1/workspaces*, /api/v1/categories*
│       ├── trackers/
│       │   ├── __init__.py
│       │   ├── models.py                        # Tracker (visibility, rating_*), TrackerField, TrackerEntry
│       │   ├── schemas.py                       # Tracker, Field, StatusConfig, RatingConfig, RangeTier, Entry DTOs
│       │   ├── validator.py                     # Dynamic Pydantic v2 validator for 10 types + caps + Decimal
│       │   ├── rating_engine.py                 # [ARD-09] Declarative range_tiers + 6 rules, overlap/gap check, explanation trace
│       │   ├── status_resolver.py               # status_config_json -> status_key/status_kind/color resolver
│       │   ├── repository.py                    # Strict user_id + visibility default-exclusion + cursor pagination
│       │   ├── service.py                       # Field immutability, single_daily upsert, archive, summary + rating hook
│       │   └── router.py                        # /api/v1/trackers*, /api/v1/trackers/rating-preview, /api/v1/entries*
│       ├── templates/
│       │   ├── __init__.py
│       │   ├── models.py                        # TrackerTemplate
│       │   ├── starter_seeds.py                 # Exact 10 system_starter JSON definitions (incl. starter.goal_completion)
│       │   ├── schemas.py                       # TemplateRead, SaveAsTemplateRequest, InstantiateRequest
│       │   ├── repository.py                    # system_starter (read-only) + user_custom (user_id scoped)
│       │   ├── service.py                       # Transactional instantiate & save-from-tracker (zero personal entries)
│       │   └── router.py                        # /api/v1/templates*
│       ├── calendar/
│       │   ├── __init__.py
│       │   ├── models.py                        # TrackerDailySummary (computed_rating*), CalendarStatusPreset, CalendarDayMark
│       │   ├── schemas.py                       # DailySummaryRead, Preset*, DayMark*, MonthRead, DayFlagsUpdate, Rebuild*
│       │   ├── repository.py                    # Strict user_id + excludes private trackers on overall calendar queries
│       │   ├── presets_service.py               # [ARD-10] Lazy-seed green/yellow/red/neutral, max 20 active, soft-archive
│       │   ├── marks_service.py                 # [ARD-10] Overall (zero-tracker) & per-tracker manual marks + snapshots
│       │   ├── summary_service.py               # Pure deterministic recompute_daily_summary + rating_engine + rebuild
│       │   └── router.py                        # /api/v1/calendar/*, /api/v1/trackers/{id}/calendar/*
│       └── dashboard/
│           ├── __init__.py
│           ├── models.py                        # DashboardWidget
│           ├── schemas.py                       # WidgetCreate/Update/Reorder/Read (sm/md/lg allowlist)
│           ├── repository.py                    # Strict user_id scoping + config_json FK verification
│           ├── service.py                       # Starter widget seeding, rejects private trackers (422)
│           └── router.py                        # /api/v1/dashboard/widgets*
└── tests/
    ├── test_migration_0002.py                   # 0001 -> 0002 -> 0001 -> 0002 round-trip + 10 tables + 10 starter seeds
    ├── test_workspaces_and_categories.py        # Reserved slugs, depth<=1, cycles, archive/restore, IDOR
    ├── test_tracker_field_validator.py          # All 10 field types, Decimal, caps, 32 KiB, zero eval/regex
    ├── test_rating_engine.py                    # [ARD-09] Screen Time range_tiers, custom scales, overlap/gap/inversion 422, NULL missing, explanation
    ├── test_trackers_and_entries.py             # single_daily vs multi_entry, client_entry_id idempotency, immutability, archive
    ├── test_private_trackers_isolation.py       # [ARD-11] Default-exclusion, Overall Calendar, Dashboard 422, separate calendar, log/error redaction, IDOR 404
    ├── test_calendar_marks_and_presets.py       # [ARD-10] Zero-tracker overall marks, custom labels/colors, snapshots, clear mark, unlogged vs missed
    ├── test_templates.py                        # 10 starters instantiate, save-as-template excludes entries, read-only guards
    ├── test_daily_summaries_rebuild.py          # Transactional upsert + marks + ratings + wipe & deterministic rebuild parity
    └── test_dashboard_widgets.py                # CRUD, pin/reorder, sm/md/lg validation, private tracker 422, cross-user rejection
```

### 1.2 Frontend (`frontend/`)
```text
frontend/
├── src/
│   ├── app/
│   │   ├── routes.ts                            # [MODIFY] Core System (Dashboard, Daily, Calendar, Tracker Studio, Analytics) + System (Telemetry, Settings); retire fixed domain routes
│   │   ├── router.tsx                           # [MODIFY] Mount /calendar, /daily/:date, /trackers, /trackers/new, /trackers/:id, /w/:slug; redirect legacy M1 routes -> /trackers?tab=templates
│   │   └── layout/
│   │       ├── Sidebar.tsx                      # [MODIFY] Quick Actions (+ Add Tracker, + Create Workspace) + Core System + My Workspaces + System
│   │       ├── MobileBottomNav.tsx              # [MODIFY] Home, Calendar, + Quick Action FAB, Workspaces, More
│   │       └── MoreDrawer.tsx                   # [MODIFY] Daily, Tracker Studio, Analytics, Telemetry, Settings (no fixed domain links)
│   ├── components/
│   │   └── CommandPalette.tsx                   # [MODIFY] Remove hardcoded domain entries; never index private trackers or Vault
│   ├── lib/
│   │   └── platformTypes.ts                     # Shared TypeScript interfaces matching M2 OpenAPI schemas
│   └── features/
│       ├── dashboard/
│       │   └── DashboardPage.tsx                # [MODIFY] Replace synthetic 10-Category Snapshot with calm onboarding (+ Add Tracker / + Create Workspace / Starter Templates)
│       ├── settings/
│       │   ├── SettingsPage.tsx                 # [MODIFY] Sticky bottom Save/Discard bar, dirty indicator, inline validation, scroll-visible banners, 409 recovery
│       │   ├── ScoringTargetsSection.tsx        # [MODIFY] Move legacy 10-category fields (incl. sleep_min/max_full_minutes) into collapsible backward-compatible accordion
│       │   └── PrivacySection.tsx               # [MODIFY] Separate ordinary Private Trackers from gated Vault (ARD-07); remove stale "deferred until M2" copy
│       ├── onboarding/
│       │   └── OnboardingChoiceCard.tsx         # Blank Workspace vs Cherry-Pick Starter Templates (shown when 0 trackers)
│       ├── workspaces/
│       │   ├── WorkspacePage.tsx                # /w/:slug — categories, 1-level subcategories, standard tracker cards, archive
│       │   ├── WorkspaceFormModal.tsx           # Distinct Create/Edit Workspace modal (slug validation, icon/color allowlist)
│       │   └── CategoryManagerModal.tsx         # Create/edit/archive categories & 1-level subcategories
│       ├── trackers/
│       │   ├── TrackersStudioPage.tsx           # /trackers — Active / Templates / Private (hideable) / Archived tabs + Add Tracker CTA
│       │   ├── AddTrackerModal.tsx              # [NEW] Guided 5-step wizard (Identity/Visibility, 10-type Fields, Schedule/Statuses, Optional Rating, Optional Scoring)
│       │   ├── TrackerDetailPage.tsx            # /trackers/:id — Fields, Statuses, Rating, Scoring (M4), Separate Calendar, Entries & History
│       │   ├── FieldBuilderModal.tsx            # Add/edit all 10 field types + primary metric + aggregation
│       │   ├── StatusConfigEditor.tsx           # Custom labels, validated hex/tokens mapped to 5 status_kind buckets
│       │   ├── RatingRuleEditor.tsx             # [ARD-09] Visual range_tiers editor, scale config, overlap/gap inline errors, live rating-preview tester
│       │   ├── PrivateTrackerCalendarView.tsx   # [ARD-11] Dedicated separate calendar for visibility='private' trackers + R-06 notice
│       │   ├── TrackerEntryForm.tsx             # Dynamic typed form renderer for all 10 field types (tabular-nums)
│       │   └── QuickLogEntryModal.tsx           # Fast <10s modal logging active tracker entries
│       ├── calendar/
│       │   ├── CalendarPage.tsx                 # [ARD-10] /calendar — Overall (excl. private) vs Standard Tracker dropdown, Monthly view, Quick-Mark popover
│       │   ├── ManualMarkPopover.tsx            # Pick green/yellow/red/custom preset, optional note, Clear mark
│       │   ├── StatusPresetManagerModal.tsx     # Create/edit/reorder/archive custom status labels & #RRGGBB colors
│       │   └── DailyInspectorPage.tsx           # /daily/:date — day flags, overall mark + note, tracker logs, per-tracker rating explanation
│       └── templates/
│           └── TemplateGallery.tsx              # 10 Starter Templates + user templates, 1-click instantiate modal
└── tests/
    ├── TrackerEntryForm.test.tsx                # Renders & submits all 10 field types + Decimal formatting
    ├── AddTrackerModal.test.tsx                 # Guided wizard, range_tiers live preview/overlap error, private visibility toggle, vs Create Workspace
    ├── CalendarPage.test.tsx                    # Overall manual date mark without trackers, custom presets, notes, clear mark, unlogged vs missed
    ├── WorkspacesAndNav.test.tsx                # Core vs My Workspaces, legacy route redirects, mobile nav cleanup, reserved slug error
    ├── TrackersStudio.test.tsx                  # Blank-or-template onboarding, Private tab hidden when hide_private_mode=true, archive preserves history
    ├── TemplateGallery.test.tsx                 # Instantiate starter template & Save as Template flow
    └── SettingsPage.test.tsx                    # [UPDATE] Sticky Save/Discard bar, dirty indicator, Discard reset, inline validation, reload persistence, 409 conflict
```

---

## 2. Migration `0002_configurable_platform_core` Specification

- **Base Revision:** `down_revision = "0001_initial_core_tables"` (`render_as_batch=True` enabled in `alembic/env.py`). **`0001_initial_core_tables.py` is never modified.**
- **Tables Created (`10`):** `workspaces`, `tracker_categories`, `trackers` *(includes `visibility`, `rating_enabled`, `rating_config_json`, `'range_tiers'` in `scoring_rule_type` CHECK, `idx_trackers_user_vis`)*, `tracker_fields`, `tracker_entries`, `tracker_daily_summaries` *(includes `computed_rating`, `rating_scale_max`, `rating_explanation_json`)*, `tracker_templates`, `dashboard_widgets`, `calendar_status_presets`, `calendar_day_marks`. (Exact columns, types, and `CHECK` constraints match [DATABASE.md §3.2](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md).)
- **SQLite & PostgreSQL Safe Partial Unique Indexes:**
  1. `uq_tracker_fields_primary_metric`: `ON tracker_fields (tracker_id) WHERE is_primary_metric = true AND is_archived = false`.
  2. `uq_tracker_entries_user_client_id`: `ON tracker_entries (user_id, client_entry_id) WHERE client_entry_id IS NOT NULL`.
  3. `uq_tracker_templates_system_key`: `ON tracker_templates (template_key) WHERE scope = 'system_starter'`.
  4. `uq_tracker_templates_user_key`: `ON tracker_templates (user_id, template_key) WHERE scope = 'user_custom'`.
  5. `uq_calendar_day_marks_overall`: `ON calendar_day_marks (user_id, record_date) WHERE scope_type = 'overall'`.
  6. `uq_calendar_day_marks_tracker`: `ON calendar_day_marks (user_id, tracker_id, record_date) WHERE scope_type = 'tracker'`.
- **10 Seeded `system_starter` Templates (`starter_seeds.py`):**
  1. `starter.study_productivity` (`multi_entry`, suggested workspace `Learning & Work`)
  2. `starter.digital_discipline` (`single_daily`, `connector_key='android_app_usage'`, `Digital Wellbeing`)
  3. `starter.nutrition` (`multi_entry`, `Health`)
  4. `starter.fitness_activity` (`multi_entry`, `Health`)
  5. `starter.sleep_recovery` (`single_daily`, `Health`)
  6. `starter.personal_habits` (`single_daily`, `Daily Habits`)
  7. `starter.financial_discipline` (`multi_entry`, `Finance`)
  8. `starter.goal_completion` (`multi_entry`, `Planning` — *Goals begin here per `ARD-04`*)
  9. `starter.time_management` (`single_daily`, `Learning & Work`)
  10. `starter.self_discipline_reflection` (`single_daily`, `Reflections`)
- **All Starter Templates default to `visibility = 'standard'`, `rating_enabled = false`, `scoring_enabled = false`** (`ARD-05` #5: explicit user opt-in only) and carry editable starting target suggestions (zero hardcoded personal targets in code per `OD-08`).
- **Backward Compatibility:** `GET /api/v1/settings` and `PATCH /api/v1/settings` (including `targets_json`, `version` optimistic concurrency, and all M1 auth/settings tests) remain 100% intact. No existing user data is rewritten or deleted.
- **`downgrade()`:** Drops partial unique indexes and tables in reverse FK dependency order (`calendar_day_marks`, `calendar_status_presets`, `dashboard_widgets`, `tracker_templates`, `tracker_daily_summaries`, `tracker_entries`, `tracker_fields`, `trackers`, `tracker_categories`, `workspaces`).

---

## 3. Backend Core Services & Security Invariants

### 3.1 `workspaces` & `tracker_categories` (`ARD-03`)
- **Reserved Core Slugs:** `{"calendar", "daily", "analytics", "trackers", "settings", "vault", "telemetry", "login", "setup", "w", "api", "health", "new"}` — case-insensitive match rejected with `422 RESERVED_SLUG`.
- **Slug Normalization:** Strict regex `^[a-z0-9]+(?:-[a-z0-9]+)*$`, length `2..80`.
- **1-Level Subcategory Guard:** When setting `parent_category_id`:
  - Must belong to same `user_id` AND same `workspace_id` (`404`/`422` otherwise).
  - Parent itself must have `parent_category_id IS NULL` (rejects depth `> 1` with `422 MAX_CATEGORY_DEPTH`).
  - Category cannot be its own parent or become a parent while already having children (`422 CATEGORY_CYCLE`).
- **Soft Archive:** Archiving a workspace hides it from active lists without deleting child categories, trackers, entries, or summaries.

### 3.2 `trackers/validator.py` (Dynamic Runtime Payload Validation)
- Enforces **hard platform caps**: max `20` active fields/tracker, `50` checklist items/field, `30` options/`select`/`multi_select`, `4,000` chars/`text` or `notes`, `32 KiB` serialized `values_json`.
- **All 10 Field Types (`ARD-02`):**
  - `boolean`: Python `bool` strictly (rejects `0`/`1`/strings).
  - `number`: Parsed as exact `Decimal` (rejects `NaN`/`Inf`/`float` drift), validated against `min`, `max`, `decimals (0..4)`, serialized as canonical string (e.g. `"125.50"`).
  - `duration`: Integer minutes `0..1440` (or configured `min_minutes..max_minutes`).
  - `rating`: Integer inside `[min, max]` (default `1..5`, max `1..10`).
  - `checklist`: List of `{id, done: bool}` matching declared item IDs (no duplicates, no unknown IDs).
  - `text`: String checked against `min_length` / `max_length <= 4000` (zero user-supplied regex execution!).
  - `select`: String key present in declared `options[].key`.
  - `multi_select`: Unique list of option keys, validated against `min_items` / `max_items`.
  - `currency`: Exact `Decimal` (`>= 0`, `2` decimal places default), serialized as string (e.g. `"340.00"`).
  - `time_of_day`: Strict 24h `HH:MM` (`00:00`–`23:59`).
- **Non-Destructive Historical Editing:**
  - `field_key` (`^[a-z][a-z0-9_]{0,63}$`) becomes **immutable** once `COUNT(tracker_entries WHERE tracker_id=...) > 0` (`409 FIELD_KEY_LOCKED`).
  - Incompatible `field_type` change rejected (`409 FIELD_TYPE_LOCKED`); UI directs user to archive old field & add new field.
  - On `PATCH /entries/{id}`, previously stored archived field keys are retained read-only without failing validation; new unknown keys are strictly rejected (`422 UNKNOWN_FIELD_KEY`).
- **Declarative Metadata Safety:** Zero `eval()`, `exec()`, or expression strings. `scoring_rule_type` & `scoring_config_json` validated strictly against the 7 whitelisted rule schemas (even before M4 computes scores). `icon` checked against curated Lucide allowlist; `color_token` checked against token allowlist or `^#[0-9a-fA-F]{6}$`.

### 3.3 `trackers/rating_engine.py` (Configurable Per-Tracker Rating Engine — Proposed `ARD-09`)
- **Decoupled from Overall Scoring:** Runs whenever `tracker.rating_enabled = true` even when `scoring_enabled = false`.
- **Supported Rules:** `range_tiers` (8th whitelisted declarative rule) plus 6 single-field rules (`binary`, `threshold_linear`, `cap_decay`, `target_band`, `scale_linear`, `checklist_ratio`) over exact Python `Decimal` and configurable `scale_min`/`scale_max` (`0 <= scale_min < scale_max <= 1000`). Zero `eval()`, `exec()`, or user scripts.
- **Interval Validation:** Rejects ratings outside `[scale_min, scale_max]`, inverted/empty ranges, duplicate unbounded endpoints, overlapping/contradictory boundaries (`422 RATING_RULE_OVERLAP`), and unintended gaps (`gap_policy='reject'` → `422 RATING_RULE_GAP`; recognizes integer-step contiguity for `duration`/`rating` so `[0,60]` + `[61,120]` + `>240` is valid).
- **Missing Data Neutrality & Explainability:** Unlogged/exempt/missing-field inputs return `computed_rating = None` (never `0`) with structured `rating_explanation_json` stored on `tracker_daily_summaries` and returned by `POST /api/v1/trackers/rating-preview`.

### 3.4 `calendar/summary_service.py`, `presets_service.py` & `marks_service.py` (Proposed `ARD-10`)
- **Custom Status Presets (`presets_service.py`):** Lazy-seeds 4 defaults (`green` `"On Track"`, `yellow` `"Partial"`, `red` `"Missed"`, `neutral` `"Rest / Neutral"`), enforces max 20 active presets per user, validates `#RRGGBB` or token colors, soft-archives without erasing historical mark snapshots.
- **Manual Date Marks (`marks_service.py`):** Overall marks (`scope_type='overall'`, `tracker_id=NULL`) require zero trackers and store `status_label_snapshot` + `color_token_snapshot` + optional `notes` (`<= 4,000` chars). Per-tracker marks (`scope_type='tracker'`) trigger transactional `recompute_daily_summary`. Unmarked/unlogged dates render `unlogged` (`#1F2631`), never `missed`.
- **Single-Day Pure Function (`recompute_daily_summary`):**
  1. Loads `tracker`, active/primary `tracker_fields`, `tracker_entries`, per-tracker `calendar_day_marks`, and `daily_records` flags for `(user_id, tracker_id, record_date)`.
  2. Evaluates `is_scheduled`, `is_exempt`, and `aggregation_mode` (`sum`, `avg`, `latest`, `max`, `min`, `count`) using exact `Decimal`.
  3. Resolves `status_key`, `status_kind` (`complete`/`partial`/`missed`/`neutral`/`unlogged`), and `status_color_token` (explicit mark/override > `entry_count == 0` → `neutral` or **`unlogged`** [never `missed`!] > `status_config_json` thresholds).
  4. Computes `computed_rating`, `rating_scale_max`, and `rating_explanation_json` via `rating_engine.py` when `rating_enabled = true`.
  5. Upserts `tracker_daily_summaries` row **inside the same DB transaction**.
- **Deterministic Rebuild (`rebuild_tracker_summaries`):** Caps single request to `400` days; deletes and deterministically regenerates summaries from canonical records via `POST /api/v1/calendar/rebuild`.

### 3.5 Private Trackers Isolation & Log/Error Redaction (Proposed `ARD-11`)
- **Default Exclusion:** `GET /api/v1/trackers` filters `visibility = 'standard'` by default; private trackers return only with explicit `?include_private=true` or `?visibility=private`.
- **Overall Calendar & Dashboard Isolation:** Overall `/calendar/*` queries strictly exclude `visibility = 'private'` trackers, summaries, and marks. `dashboard_widgets` rejects binding a private tracker (`422 PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD`).
- **Scoring & Log Safety:** `scoring_enabled` forced `false` on private tracker creation (explicit user confirmation required to enable). `core/logging.py` and `core/errors.py` scrub `notes`, `values_json`, private tracker names/descriptions, and raw validation input echoes so sensitive content never enters logs or error envelopes.
- **Explicit Distinction:** Ordinary private trackers are NOT AES-256-GCM ciphertext (`R-06` unencrypted `ext4` host notice shown); the gated Private Vault (`ARD-07`) remains completely separate.

### 3.6 `templates`, `dashboard` & Android Sync Readiness
- **`templates`:** `system_starter` rows are immutable (`403 SYSTEM_TEMPLATE_READONLY` on edit/archive). `POST /templates/{id}/instantiate` atomically creates (or reuses) workspace + category + tracker + fields (with `scoring_enabled=false`, `rating_enabled=false` unless explicitly passed and validated). `POST /templates` ("Save as Template") copies schema/status/rating/scoring defaults only — **zero** `tracker_entries`.
- **`dashboard`:** Seeds 3 calm starter widgets (`score_ring`, `calendar_heatmap`, `streak_xp`) on first read if none exist. Verifies every `tracker_id` / `workspace_id` inside `config_json` belongs to `current_user_id` and is not `visibility = 'private'`.
- **Android Integration Hooks:** `tracker_entries.client_entry_id` enforces idempotent dedup for offline/Android retries; `source` distinguishes `'manual'`, `'timer'`, `'telemetry'`, `'import'`; `trackers.connector_key` reserves bindings like `'android_app_usage'` for M6 without altering schema.

---

## 4. M2 API Contracts & Error Semantics (`/api/v1/*`)

All endpoints require Bearer JWT (`get_current_user` backed by M1 `auth_sessions` check), return M1 standard `{error: {code, message, details, request_id}}` on errors (never echoing sensitive notes/values), enforce `user_id` isolation (`404` on cross-user IDs), and return `409 VERSION_CONFLICT` on stale `version`. Existing `GET /api/v1/settings` and `PATCH /api/v1/settings` remain **100% backward-compatible**.

| Method & Path | Purpose | Key Codes |
| :--- | :--- | :--- |
| `GET /workspaces` · `POST /workspaces` | List (optional `?include_archived=`) / Create workspace | `200`, `201`, `409 DUPLICATE_SLUG`, `422 RESERVED_SLUG` |
| `GET /workspaces/{id}` · `PATCH /workspaces/{id}` | Fetch / Update workspace (optimistic `version`) | `200`, `404`, `409`, `422` |
| `POST /workspaces/{id}/archive` · `POST /workspaces/{id}/restore` | Soft-archive / restore | `200`, `404` |
| `PUT /workspaces/reorder` | Batch update `sort_order` | `200`, `404` |
| `GET /workspaces/{id}/categories` · `POST /workspaces/{id}/categories` | List tree / Create category or 1-level subcategory | `200`, `201`, `404`, `422 MAX_CATEGORY_DEPTH` |
| `PATCH /categories/{id}` · `POST /categories/{id}/archive` · `POST /categories/{id}/restore` | Update / archive / restore category | `200`, `404`, `409`, `422 CATEGORY_CYCLE` |
| `GET /trackers` · `POST /trackers` | List (**defaults `visibility='standard'`; opt-in `?include_private=true`**) / Create tracker + fields + rating rule | `200`, `201`, `404`, `422` |
| `POST /trackers/rating-preview` | Validate `rating_config_json` (`range_tiers`, scale, bounds) & evaluate test input | `200`, `422 RATING_RULE_OVERLAP`, `422 RATING_RULE_GAP` |
| `GET /trackers/{id}` · `PATCH /trackers/{id}` | Read tracker + fields / Update metadata, visibility, schedule, status, rating, scoring config | `200`, `404`, `409`, `422` |
| `POST /trackers/{id}/archive` · `POST /trackers/{id}/restore` | Non-destructive archive / restore | `200`, `404` |
| `POST /trackers/{id}/fields` · `PATCH /trackers/{id}/fields/{field_id}` | Add / edit field (`field_key` locked after 1st entry) | `201`, `200`, `409 FIELD_KEY_LOCKED`, `422` |
| `POST /trackers/{id}/fields/{field_id}/archive` · `PUT /trackers/{id}/fields/reorder` | Soft-archive field (preserves history) / reorder | `200`, `404`, `422` |
| `GET /trackers/{id}/entries?from=&to=&limit=&cursor=` | Paginated entries (includes archived field values read-only) | `200`, `404` |
| `POST /trackers/{id}/entries` | Dynamic-validated entry write (`single_daily` upsert / `client_entry_id` dedup) + rollup + rating | `201`/`200`, `404`, `422 PAYLOAD_TOO_LARGE` |
| `PATCH /entries/{id}` · `DELETE /entries/{id}` | Edit / delete entry + transactional summary & rating recompute | `200`/`204`, `404`, `409`, `422` |
| `GET /templates?scope=` · `POST /templates` | List templates / Save tracker as `user_custom` template | `200`, `201`, `404` |
| `POST /templates/{id}/instantiate` · `POST /templates/{id}/archive` | 1-click install / archive user template | `201`/`200`, `403 SYSTEM_TEMPLATE_READONLY`, `404` |
| `GET /calendar/status-presets` · `POST /calendar/status-presets` · `PATCH /calendar/status-presets/{id}` · `POST .../archive` · `PUT .../reorder` | Manage custom status labels & colors (lazy-seeds 4 defaults, max 20 active) | `200`, `201`, `404`, `409`, `422` |
| `GET /calendar/marks?scope=&tracker_id=&from=&to=` | List manual marks (overall excludes private trackers) | `200`, `404`, `422` |
| `PUT /calendar/marks/{date}` · `DELETE /calendar/marks/{date}` | Upsert / clear **overall zero-tracker** manual date mark + note | `200`/`204`, `409`, `422` |
| `PUT /trackers/{id}/calendar/marks/{date}` · `DELETE /trackers/{id}/calendar/marks/{date}` | Upsert / clear per-tracker mark + transactional summary recompute | `200`/`204`, `404`, `409`, `422` |
| `GET /calendar/month?year=&month=` · `GET /calendar/day/{date}/summaries` · `PUT /calendar/day/{date}/flags` | Monthly overall view (excl. private) / daily summaries / `daily_records` flags | `200`, `422` |
| `GET /trackers/{id}/calendar/month?year=&month=` | Separate per-tracker calendar (supports private trackers by owner) | `200`, `404` |
| `POST /calendar/rebuild` | Deterministically rebuild `tracker_daily_summaries` (incl. marks & ratings) | `200`, `422` |
| `GET /dashboard/widgets` · `POST /dashboard/widgets` | List (auto-seeds 3 calm defaults) / Add widget (rejects private trackers) | `200`, `201`, `404`, `422 PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD` |
| `PATCH /dashboard/widgets/{id}` · `DELETE /dashboard/widgets/{id}` · `PUT /dashboard/widgets/reorder` | Update (`title`, `size`, `is_pinned`, `config_json`) / remove / reorder | `200`/`204`, `404`, `409`, `422` |

---

## 5. M2 Frontend Design & Component Architecture

1. **Coherent Navigation & Legacy Cleanup (`Sidebar.tsx`, `MobileBottomNav.tsx`, `MoreDrawer.tsx`, `CommandPalette.tsx`):**
   - Sidebar top quick actions: **`+ Add Tracker`** and **`+ Create Workspace`** (two distinct discoverable actions).
   - Three groups: **Core System** (`Dashboard`, `Daily`, `Calendar`, `Tracker Studio`, `Analytics [M5 placeholder]`), **My Workspaces** (dynamic `/w/:slug`), **System** (`Telemetry [M6 placeholder]`, `Settings`).
   - Retire M1 hardcoded domain routes (`/study`, `/screen-time`, `/nutrition`, `/fitness`, `/finance`, `/habits`, `/goals`) via redirect to `/trackers?tab=templates`.
   - Mobile bottom nav: `Home`, `Calendar`, **`+` Quick Action FAB**, `Workspaces`, `More`. `CommandPalette` never indexes private trackers or Vault.
2. **Clean Dashboard Onboarding (`DashboardPage.tsx`):** Replaces synthetic `10-Category Snapshot` with calm onboarding CTAs (`+ Add Tracker`, `+ Create Workspace`, `Browse 10 Starter Templates`, `Mark Today on Calendar`).
3. **Guided Add Tracker Wizard (`AddTrackerModal.tsx`) & Rating Rule Editor (`RatingRuleEditor.tsx`):** 5-step flow (Identity/Workspace/Visibility → 10-type Fields → Schedule/Statuses → Optional Rating Rules with visual `range_tiers` editor + live `rating-preview` → Optional Scoring Opt-In).
4. **Calendar-First Monthly & Daily Views (`CalendarPage.tsx`, `ManualMarkPopover.tsx`, `StatusPresetManagerModal.tsx`, `DailyInspectorPage.tsx`):** Click any date to set Green/Yellow/Red/custom status + note without creating a tracker; manage presets inline; distinguish `Unlogged` (`#1F2631`) from `Missed` (`#F43F5E`); view rating calculation explanation trace.
5. **Private Trackers (`TrackersStudioPage.tsx`, `PrivateTrackerCalendarView.tsx`):** Isolated `Private` tab (hidden if `hide_private_mode = true`), dedicated separate calendar, optional blur, honest `R-06` ext4 disclosure.
6. **Redesigned Settings Page (`SettingsPage.tsx`):** Sticky bottom Save/Discard bar when dirty (`Unsaved changes` indicator, `Discard Changes`, `Save Changes`), inline validation, scroll-visible success/error feedback, `409 VERSION_CONFLICT` recovery, and collapsible **"Legacy v1.0.0 / Starter Default Targets"** accordion preserving `targets_json` API compatibility.
7. **Typed Entry Form (`TrackerEntryForm.tsx`):** Dynamic form using `JetBrains Mono` `tabular-nums`, exact decimal string submission, star/segmented `rating`, inline checklist, pill selectors, inline validation errors + `request_id`.

---

## 6. Staged M2 Implementation Breakdown (Stages 1–7)

| Stage | Focus | Deliverables | Verification Gate |
| :---: | :--- | :--- | :--- |
| **Stage 1** | **Database Schema & Migration `0002`** | 10 SQLAlchemy 2.0 models, `starter_seeds.py` (10 starters), `0002_configurable_platform_core.py`, `core/logging.py` & `errors.py` redaction expansion | `pytest test_migration_0002.py` (round-trip + 10 tables + 10 seeds) + all M1 tests green + `ruff` + `mypy --strict` |
| **Stage 2** | **Workspaces & Categories API** | `modules/workspaces/` (slug guard, depth `<=1`, cycles, archive/restore, cross-FK checks) + router mount | `pytest test_workspaces_and_categories.py` + `ruff` + `mypy --strict` |
| **Stage 3** | **Trackers, 10-Type Validator, Rating Engine & Entries API** | `modules/trackers/` (`validator.py`, `rating_engine.py`, `status_resolver.py`, `visibility='private'` isolation, `rating-preview`, `field_key` immutability, `client_entry_id`) | `pytest test_tracker_field_validator.py test_rating_engine.py test_trackers_and_entries.py test_private_trackers_isolation.py` + `ruff` + `mypy --strict` |
| **Stage 4** | **Calendar Presets, Manual Marks, Rebuild, Templates & Widgets API** | `modules/calendar/` (`presets_service`, `marks_service`, `summary_service` + `rebuild`), `modules/templates/`, `modules/dashboard/` (private tracker `422` guard) | `pytest test_calendar_marks_and_presets.py test_daily_summaries_rebuild.py test_templates.py test_dashboard_widgets.py` + `ruff` + `mypy --strict` |
| **Stage 5** | **Frontend Navigation, Onboarding, Settings Redesign & Tracker Studio** | Coherent nav + legacy route redirects, `DashboardPage` onboarding, `SettingsPage` sticky Save/Discard + collapsible legacy targets, `AddTrackerModal` + `RatingRuleEditor`, `WorkspacePage`, `TrackersStudioPage`, `PrivateTrackerCalendarView`, `TemplateGallery` | `Vitest` (`AddTrackerModal`, `WorkspacesAndNav`, `TrackersStudio`, `TemplateGallery`, `TrackerEntryForm`, updated `SettingsPage`) + `eslint` + `prettier` + `tsc --noEmit` |
| **Stage 6** | **Calendar-First Monthly & Daily Inspector UI** | `CalendarPage` (Monthly + Overall vs standard tracker), `ManualMarkPopover`, `StatusPresetManagerModal`, `DailyInspectorPage` (rating explanation drawer, day flags, rebuild) | `Vitest` (`CalendarPage.test.tsx` + all suites) + `eslint` + `prettier` + `tsc --noEmit` + `vite build` |
| **Stage 7** | **Full Verification & M2 Readiness Review** | End-to-end API smoke test (blank start → manual overall mark w/ 0 trackers → instantiate template → create custom Screen Time `range_tiers` tracker → log & verify explanation → create private tracker & confirm isolation/log redaction → wipe & rebuild summaries → Settings sticky save/reload), RSS check (`<= 500 MiB`), docs sync (`PROGRESS.md`) | All backend & frontend suites green; live smoke report presented before merge/tag |

---

## 7. Verification Matrix, Risks & Open Questions

### 7.1 Mandatory Test Scenarios
- **Migration safety:** `0001` untouched; `0002` (10 tables) round-trips cleanly (`0001 -> 0002 -> 0001 -> 0002`) with `PRAGMA foreign_keys = ON`.
- **Tenant & IDOR isolation:** User B gets `404` when linking User A's `workspace_id`, `category_id`, `parent_category_id`, `tracker_id`, `preset_id`, or `dashboard_widgets.config_json` target.
- **All 10 field types & payload hardening:** Valid + invalid boundaries (exact `Decimal`), rejects 21st active field, 51st checklist item, 31st option, `>4,000` chars text, `>32 KiB` `values_json`, unknown keys, invalid hex colors, non-whitelisted icons, reserved workspace slugs.
- **Rating Engine (`test_rating_engine.py`):** Worked Screen Time example (`0–60=10`, `61–120=8`, `121–180=6`, `181–240=3`, `>240=0`), custom rating scales (`0–5`, `0–100`) normalized cleanly to `0–10`, rejects overlapping/inverted/contradictory/gapped brackets (`422`), missing/unlogged/exempt yields `NULL` (never `0`), explanation trace verified, works with `scoring_enabled=false`.
- **Manual Calendar Marks & Presets (`test_calendar_marks_and_presets.py`):** Overall mark works with zero trackers, custom labels/colors/notes persist, historical label/color snapshots survive preset edit/archive, clearing a mark returns date to `unlogged`, `unlogged` never treated as `missed`, deterministic rebuild parity across entries + marks + ratings.
- **Private Trackers Isolation (`test_private_trackers_isolation.py`):** Excluded from default `GET /trackers`, excluded from Overall Calendar, rejected by Dashboard widgets (`422`), accessible on separate per-tracker calendar by owner only, `scoring_enabled=false` on creation, `notes`/`values_json`/names absent from logs & `422`/`500` error envelopes, `hide_private_mode=true` hides UI entrypoints.
- **Settings UX (`SettingsPage.test.tsx`):** Sticky bottom Save/Discard bar visible on edit, `Unsaved changes` indicator, `Discard Changes` resets draft, inline validation catches invalid `hard_cap`/`HH:MM`/`Decimal`, `PATCH /api/v1/settings` persists across reload (incl. legacy `targets_json`), `409 VERSION_CONFLICT` recovery works.
- **Navigation & Onboarding (`WorkspacesAndNav.test.tsx`, `AddTrackerModal.test.tsx`, `CalendarPage.test.tsx`):** Legacy M1 routes redirect cleanly, Add Tracker vs Create Workspace are distinct flows, remaining placeholder pages (`Analytics`, `Telemetry`) remain explicitly labelled upcoming.
- **Offline/Android readiness:** Submitting the same `client_entry_id` twice returns the existing entry without creating duplicates.

### 7.2 M2 Risks & Mitigations
| Risk | Mitigation |
| :--- | :--- |
| SQLite partial unique index reflection quirks in `render_as_batch=True` | Verify `0002` explicitly via `upgrade -> downgrade -> upgrade` on temp SQLite DB with `PRAGMA foreign_keys = ON` |
| `values_json` / rating precision loss via JS `Number` | Backend stores & returns `Decimal` strings; frontend submits exact decimal strings |
| Ambiguous `range_tiers` boundaries or silent `0` ratings | Strict validator (`RATING_RULE_OVERLAP` / `RATING_RULE_GAP`), live preview, `NULL` for unlogged/missing |
| Private tracker metadata/notes leaking via logs or 422 echoes | Scrub `notes`/`values_json`/private tracker titles in `core/logging.py` & `core/errors.py` + automated tests |
| Rebuild latency on large multi-year histories | Cap single-request rebuild window to `400` days; batch-load entries/marks/flags (zero N+1) |

### 7.3 Open Questions for User Approval Before M2 Start
1. **Q1 — Approve Proposed Amendments `ARD-09`–`ARD-12`?** Confirm approval of `range_tiers` independent rating engine, `calendar_status_presets` & `calendar_day_marks`, `visibility='private'` trackers, and M2/M3 split + nav cleanup + Settings redesign.
2. **Q2 — Yearly Heatmap & Weekly Matrix Timing:** Keep 52–53w **Yearly GitHub Heatmap** and **Weekly 7-Day Matrix** in **M3** (while shipping Monthly Calendar + Daily Inspector + Manual Marks + Per-Tracker Calendar in M2), or pull Yearly Heatmap into M2? *(Recommended: keep Yearly Heatmap & Weekly Matrix in M3 to keep M2 shippable.)*
3. **Q3 — Optional Secondary Lock for Ordinary Private Trackers:** Should ordinary private trackers rely on standard login session + `hide_private_mode` + isolation in M2, or add a separate in-app passcode gate later? *(Recommended: session + `hide_private_mode` + isolation in M2; full cryptographic passcode belongs in gated Private Vault `ARD-07`.)*
4. **Q4 — `single_daily` Duplicate `POST` Semantics:** Upsert (`200 OK`) or `409 Conflict` when posting a second entry on the same date for a `single_daily` tracker? *(Recommended: upsert for `<10s` daily check-in UX.)*
5. **Q5 — `gocryptfs` Evaluation Timing (`ARD-07`):** Schedule immediately after M1 readiness sign-off or decoupled in parallel before opening the gated Vault track? *(Recommended: decoupled so M2 isn't delayed, while keeping Vault strictly blocked until approved.)*
