# M2_PLAN.md — SANKALPA Milestone 2 Implementation Plan (Core Platform Engine)

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Milestone:** **M2 — Core Platform Engine (`0002a_password_reset_tokens` [`1` table] + `0002b_configurable_platform_core` [`10` tables] = `11` M2 tables; `25` canonical schema tables total)**  
> **Status:** **Architecture Approved (`ARD-01`–`ARD-15` & `Q1`–`Q12`, 2026-12-21) — Pre-Implementation Only (Awaiting `ARD-08` M1 Gate & Explicit Start Approval; ZERO code written)**  
> **Baseline Checkpoints Preserved:** `M0` (`af0b0e8`, tag `m0-complete` on `master`) · `M1` on `milestone/m1-foundation` (branch ancestor `3f9f262` includes local-only emergency account recovery CLI — **NOT yet merged or tagged `m1-complete` per modified `ARD-08`**)  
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
3. **`ARD-07` / `R-06` Vault Gate (`Q9`):** `gocryptfs` (or equivalent user-space encrypted storage) is evaluated **independently** without blocking M1 sign-off or M2 planning. Private Vault (`private_vault_entries`, `000x_private_vault`) stays **strictly excluded** from M2 until that evaluation is approved.

### 0.2 Strict M2 Scope Boundaries *(All `ARD-01`–`ARD-15` Approved, 2026-12-21)*

| Track | In Scope for M2 | Explicitly Out of Scope (Deferred to M3+) |
| :--- | :--- | :--- |
| **Core Platform (`ARD-01`–`ARD-08`)** | Additive migration `0002b_configurable_platform_core` (`8` base tables: `workspaces`, `tracker_categories`, `trackers`, `tracker_fields`, `tracker_entries`, `tracker_daily_summaries`, `tracker_templates` + `10` starter seeds, `dashboard_widgets`); Workspaces & 1-level Categories (reserved core slugs, soft-archive/restore); Custom Tracker Builder (all 10 `ARD-02` field types, `status_config_json`, immutable `field_key`); dynamic Pydantic v2 validator (`trackers/validator.py`, exact `Decimal`, hard caps, zero `eval()`); `tracker_entries` CRUD (`single_daily` upsert returning `200 OK` [`Q8`] / `multi_entry`, partial-unique `client_entry_id`, `source`); `tracker_daily_summaries` upsert & deterministic rebuild (`POST /api/v1/calendar/rebuild`); `tracker_templates` + `dashboard_widgets` API foundation | Private Vault encryption/table/routes (`ARD-07` / `R-06` gate, `Q9`); 52–53w Yearly GitHub Heatmap & Weekly 7-Day Matrix UI (M3, `Q6`); interactive bento grid UI & dynamic `Cmd/Ctrl+K` (M3); Overall Daily Performance Score `v2.0.0`, `0003`, `daily_scores`, `tracker_score_snapshots`, `composite_weighted`, `reflections` (M4); analytics/Pearson `r`/`gamification_events` (M5); Android companion/`0005`/`UsageStatsManager` (M6–M7); PWA offline outbox (M7); backup/restore scripts, Playwright E2E, PG dry-run (M8) |
| **Approved `ARD-09`** | **Per-Tracker Configurable Rating Engine:** `range_tiers` (8th declarative rule) + 6 single-field rules, configurable `scale_min`/`scale_max`, overlap/gap validation, `NULL` missing data, `rating_explanation_json`, `POST /api/v1/trackers/rating-preview` (independent of `scoring_enabled`) | Custom user-written scripting/expression DSL (never allowed) |
| **Approved `ARD-10`** | **Calendar-First Foundation (`+2` tables in `0002b`):** `calendar_status_presets` (lazy-seeded `green`/`yellow`/`red`/`neutral` + custom, max 20 active), `calendar_day_marks` (zero-tracker overall + per-tracker marks + notes), working `/calendar` Monthly view, `/daily/:date` Inspector, separate Per-Tracker Calendar | Yearly 52–53w Heatmap & Weekly 7-Day Matrix (M3, `Q6`) |
| **Approved `ARD-11`** | **Private User-Created Trackers:** `visibility='private'`, session auth + `hide_private_mode` + strict backend authorization (**NOT encryption and NOT a separate security boundary [`Q7`]**), default-exclusion across lists/Overall Calendar/Dashboard(`422`)/`Cmd/Ctrl+K`/Analytics/Default Exports, separate calendar, `scoring_enabled=false` until explicit confirmation, log/error redaction in `core/logging.py` & `core/errors.py` | AES-256-GCM Private Vault (remains gated independently on `ARD-07` / `R-06` / `Q9`) |
| **Approved `ARD-12`** | **Nav, Dashboard & Settings Redesign:** Retire/redirect legacy M1 fixed domain routes, update `MobileBottomNav`/`MoreDrawer`/`CommandPalette`, replace synthetic 10-category sample `/` preview with clean onboarding, redesign `/settings` with sticky bottom Save/Discard bar, dirty indicator, inline validation, and collapsible legacy `targets_json` accordion (`GET/PATCH /api/v1/settings` 100% backward-compatible) | File/image attachments, rich-text field editors, arbitrary nested trees, light theme (`OD-09`) |
| **Approved `ARD-13`** | **Optional Email Password Recovery via Resend (`+1` table in `0002a_password_reset_tokens`):** `Forgot password?` on `/login`, `/forgot-password`, `/reset-password`, `EmailProvider` + `ResendEmailProvider` (**`httpx` [`Q2`]**), SHA-256 hashed single-use expiring tokens (**`30`-min TTL [`Q3`]**), disabled by default (`EMAIL_RECOVERY_ENABLED=false`), anti-enumeration (`503` pre-DB when disabled; uniform `202` when enabled even on outage), full `auth_sessions` revocation, credentials strictly in gitignored `.env`, offline M1 CLI fallback preserved | Mandatory cloud/email account, SMTP relay server, resetting Private Vault passcode |
| **Approved `ARD-14`** | **Complete Custom Workspace, Category & Tracker Lifecycle:** Archive as default reversible operation; confirmed permanent `DELETE /trackers/{id}` (cascade + preserve immutable `tracker_score_snapshots` + clean widgets), `DELETE /categories/{id}` (`SET NULL`), `DELETE /workspaces/{id}` (`409 WORKSPACE_NOT_EMPTY`, **no force delete [`Q5`]**), nullable `trackers.workspace_id` (**`Q4`**) + inline creation, `tracker_daily_summaries.status_label_snapshot` & deterministic custom status precedence | Forced bulk-delete cascade of non-empty workspaces (prohibited per `Q5`) |
| **Approved `ARD-15`** | **Flexible Multi-Entry Tracking, Universal Modes (`manual_input`/`yes_no`) & Reusable Aggregation Engine (`0` new tables; `11` M2 / `25` total preserved):** `4` justified additive columns in `0002b` (`trackers.tracking_mode`, `trackers.target_config_json` [nullable for `simple_binary` `yes_no`], `tracker_entries.target_snapshot_json` [frozen target config/metadata only — `observed_value` & `evaluation_source` stored in `values_json`, `primary_boolean_value` canonical], `tracker_daily_summaries.status_source` + `field_aggregates_json` w/ `unit_snapshot`) + refined chronological index `idx_tracker_entries_tracker_date (user_id, tracker_id, record_date, occurred_at_utc)`; declarative `target_evaluator.py` (`simple_binary` vs `threshold_condition`, 6 operators, XOR rule `422 AMBIGUOUS_TARGET_INPUT`/`OBSERVED_VALUE_UNSUPPORTED`, `422 RESERVED_FIELD_KEY`, `422 INVALID_TARGET_CONFIG`, `409 TRACKING_MODE_LOCKED`); deterministic `multi_entry` `yes_no` rollup (`partial`/`mixed_achieved` default); `ARD-09` `422 INCOMPATIBLE_RATING_RULE` & `ARD-11` `condition_label` redaction; reusable `trackers/aggregation_engine.py` + `GET /api/v1/trackers/{id}/aggregations` (`SUM`/`AVG`/`MIN`/`MAX`/`COUNT`/`latest`, **exact `Decimal` with zero float**, unit & aggregation compatibility `422 INCOMPATIBLE_AGGREGATION_MODE`, deterministic `daily`/`weekly`/`monthly`/`custom` `<= 400d`, dynamic `group_by_field_key` w/ `overlap_notice` [`Q11`], empty-period `null` vs explicit `0` [`Q12`]); omitted-`record_date` timezone derivation; cross-date edit dual recompute & final-entry delete reset; forward-only config evolution (`409 ENTRY_MODE_CONFLICT` on unsafe downgrade [`Q10`]); strict `user_id` & `ARD-11` authz; enriched manual `starter.nutrition` seed; reusable `TrackerEntriesList.tsx` & `TrackerAggregationSummary.tsx` | Separate hardcoded Expense/Nutrition modules, external nutrition databases, cross-tracker correlations/comparisons (M5) |

---

## 1. Exact Planned Repository Additions & Modifications (M2)

### 1.1 Backend (`backend/`)
```text
backend/
├── .env.example                                 # [MODIFY, ARD-13] Add EMAIL_RECOVERY_ENABLED=false, EMAIL_PROVIDER=resend, RESEND_API_KEY=, RESEND_FROM_EMAIL=, APP_PUBLIC_BASE_URL=, PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=30
├── pyproject.toml                               # [MODIFY, ARD-13 / Q2] Promote httpx from dev group to runtime dependencies for Resend HTTPS calls
├── alembic/versions/
│   ├── 0002a_password_reset_tokens.py           # [ARD-13] +1 isolated table (password_reset_tokens); down_revision="0001_initial_core_tables"
│   └── 0002b_configurable_platform_core.py      # [ARD-01..14] 10 tables (8 base + 2 ARD-10) + partial unique indexes + 10 starter seeds; down_revision="0002a_password_reset_tokens"
├── app/
│   ├── main.py                                  # [MODIFY] Mount workspaces, trackers, templates, calendar, dashboard routers; Referrer-Policy: no-referrer header on reset routes
│   ├── core/
│   │   ├── config.py                            # [MODIFY, ARD-13] Email recovery settings (SecretStr / repr=False, placeholder marker rejection when enabled)
│   │   ├── email.py                             # [NEW, ARD-13 / Q2] EmailProvider protocol + ResendEmailProvider (httpx REST POST https://api.resend.com/emails)
│   │   ├── logging.py                           # [MODIFY] Extend sensitive key redaction (notes, values_json, target_config_json, target_snapshot_json, condition_label, private tracker metadata, reset tokens, RESEND_API_KEY)
│   │   └── errors.py                            # [MODIFY] Ensure validation 422/500 envelopes never echo sensitive field values/notes/condition_label/tokens
│   ├── models/
│   │   └── registry.py                          # [MODIFY] Import M2 ORM models (11 M2 tables; 25 canonical total) for Alembic metadata
│   └── modules/
│       ├── auth/
│       │   ├── models.py                        # [MODIFY, ARD-13] PasswordResetToken ORM model
│       │   ├── repository.py                    # [MODIFY, ARD-13] Token create/supersede/atomic-consume/rate-limit queries
│       │   ├── schemas.py                       # [MODIFY, ARD-13] RecoveryStatus, ForgotPasswordRequest, ResetPasswordRequest
│       │   ├── service.py                       # [MODIFY, ARD-13] Resend dispatch, uniform 202 anti-enumeration, atomic reset + full session revocation
│       │   └── router.py                        # [MODIFY, ARD-13] GET /recovery-status, POST /forgot-password, POST /reset-password
│       ├── workspaces/
│       │   ├── __init__.py
│       │   ├── models.py                        # Workspace, TrackerCategory
│       │   ├── constants.py                     # RESERVED_CORE_SLUGS (incl. forgot-password, reset-password), ALLOWED_ICONS, COLOR_TOKENS
│       │   ├── schemas.py                       # Create/Update/Read/Reorder DTOs
│       │   ├── repository.py                    # Strict user_id scoping + cross-FK ownership checks
│       │   ├── service.py                       # Slug guard, depth<=1 & cycle checks, archive/restore, safe delete [ARD-14]
│       │   └── router.py                        # /api/v1/workspaces*, /api/v1/categories*
│       ├── trackers/
│       │   ├── __init__.py
│       │   ├── models.py                        # Tracker (nullable workspace_id [ARD-14], visibility [ARD-11], rating_* [ARD-09]), TrackerField, TrackerEntry
│       │   ├── schemas.py                       # Tracker, Field, StatusConfig, RatingConfig, RangeTier, Entry DTOs
│       │   ├── validator.py                     # Dynamic Pydantic v2 validator for 10 types + caps + Decimal
│       │   ├── target_evaluator.py              # [NEW, Approved ARD-15] Declarative simple_binary / threshold_condition / reference_target validator & XOR evaluator (zero eval)
│       │   ├── aggregation_engine.py            # [NEW, Approved ARD-15] Reusable multi-field & deterministic period/group-wise Decimal aggregation engine
│       │   ├── rating_engine.py                 # [ARD-09] Declarative range_tiers + 6 rules, overlap/gap check, explanation trace
│       │   ├── status_resolver.py               # status_config_json -> status_key/status_label_snapshot/status_kind/color resolver
│       │   ├── repository.py                    # Strict user_id + visibility default-exclusion + cursor pagination
│       │   ├── service.py                       # Field immutability, single_daily upsert, archive, delete [ARD-14], summary + rating hook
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
│       │   ├── models.py                        # TrackerDailySummary (status_label_snapshot [ARD-14], computed_rating* [ARD-09]), CalendarStatusPreset [ARD-10], CalendarDayMark [ARD-10]
│       │   ├── schemas.py                       # DailySummaryRead, Preset*, DayMark*, MonthRead, DayFlagsUpdate, Rebuild*
│       │   ├── repository.py                    # Strict user_id + excludes private trackers on overall calendar queries
│       │   ├── presets_service.py               # [ARD-10] Lazy-seed green/yellow/red/neutral, max 20 active, soft-archive
│       │   ├── marks_service.py                 # [ARD-10] Overall (zero-tracker) & per-tracker manual marks + snapshots
│       │   ├── summary_service.py               # Pure deterministic recompute_daily_summary + custom status precedence + rating_engine + rebuild
│       │   └── router.py                        # /api/v1/calendar/*, /api/v1/trackers/{id}/calendar/*
│       └── dashboard/
│           ├── __init__.py
│           ├── models.py                        # DashboardWidget
│           ├── schemas.py                       # WidgetCreate/Update/Reorder/Read (sm/md/lg allowlist)
│           ├── repository.py                    # Strict user_id scoping + config_json FK verification
│           ├── service.py                       # Starter widget seeding, rejects private trackers (422)
│           └── router.py                        # /api/v1/dashboard/widgets*
└── tests/
    ├── test_migration_0002.py                   # 0001 -> 0002a -> 0002b -> 0001 -> head round-trip + table counts + 10 starter seeds
    ├── test_password_reset.py                   # [ARD-13] SHA-256 hash-only, 30m TTL, single-use race, anti-enumeration (disabled 503 vs outage 202), session revocation, rate limit, Host poisoning, log redaction
    ├── test_workspaces_and_categories.py        # Reserved slugs (incl. reset routes), depth<=1, cycles, archive/restore, safe delete (no force delete), IDOR
    ├── test_tracker_field_validator.py          # All 10 field types, Decimal, caps, 32 KiB, zero eval/regex
    ├── test_rating_engine.py                    # [ARD-09] Screen Time range_tiers, custom scales, overlap/gap/inversion 422, NULL missing, explanation
    ├── test_trackers_and_entries.py             # single_daily upsert (200 OK, Q8) vs multi_entry, nullable workspace_id [ARD-14/Q4], client_entry_id idempotency, immutability, archive
    ├── test_multi_entry_and_aggregation.py      # [NEW, Approved ARD-15] Expense/Nutrition/Study/Water templates, exact Decimal (zero float), unit/mode 422, SUM/AVG/MIN/MAX/COUNT, group_by + overlap_notice, explicit 0 vs null, deterministic reports, tz derivation, dual-date PATCH, last-entry delete, 409 downgrade, authz, scoring independence
    ├── test_tracker_deletion_and_lifecycle.py   # [ARD-14] Permanent tracker delete cascade + widget cleanup + score snapshot preservation, category SET NULL, workspace 409 non-empty (no force)
    ├── test_private_trackers_isolation.py       # [ARD-11] Default-exclusion, Overall Calendar, Dashboard 422, separate calendar, log/error redaction, IDOR 404
    ├── test_calendar_marks_and_presets.py       # [ARD-10] Zero-tracker overall marks, custom labels/colors, snapshots, clear mark, unlogged vs missed, precedence
    ├── test_templates.py                        # 10 starters instantiate, save-as-template excludes entries, read-only guards
    ├── test_daily_summaries_rebuild.py          # Transactional upsert + marks + status_label_snapshot + ratings + wipe & deterministic rebuild parity
    └── test_dashboard_widgets.py                # CRUD, pin/reorder, sm/md/lg validation, private tracker 422, cross-user rejection
```

### 1.2 Frontend (`frontend/`)
```text
frontend/
├── src/
│   ├── app/
│   │   ├── routes.ts                            # [MODIFY] Core System (Dashboard, Daily, Calendar, Tracker Studio, Analytics) + System (Telemetry, Settings); retire fixed domain routes
│   │   ├── router.tsx                           # [MODIFY] Mount /forgot-password, /reset-password [ARD-13], /calendar, /daily/:date, /trackers, /trackers/new, /trackers/:id, /w/:slug; redirect legacy M1 routes -> /trackers?tab=templates
│   │   └── layout/
│   │       ├── Sidebar.tsx                      # [MODIFY] Quick Actions (+ Add Tracker, + Create Workspace) + Core System + My Workspaces + System
│   │       ├── MobileBottomNav.tsx              # [MODIFY] Home, Calendar, + Quick Action FAB, Workspaces, More
│   │       └── MoreDrawer.tsx                   # [MODIFY] Daily, Tracker Studio, Analytics, Telemetry, Settings (no fixed domain links)
│   ├── components/
│   │   └── CommandPalette.tsx                   # [MODIFY] Remove hardcoded domain entries; never index private trackers or Vault
│   ├── lib/
│   │   └── platformTypes.ts                     # Shared TypeScript interfaces matching M2 OpenAPI schemas
│   └── features/
│       ├── auth/
│       │   ├── LoginPage.tsx                    # [MODIFY, ARD-13] Add "Forgot password?" link to /forgot-password
│       │   ├── ForgotPasswordPage.tsx           # [NEW, ARD-13] Email request form, uniform 202 confirmation, offline CLI fallback notice
│       │   └── ResetPasswordPage.tsx            # [NEW, ARD-13] Strips ?token= via replaceState on mount, new password form, post-reset sign-in prompt
│       ├── dashboard/
│       │   └── DashboardPage.tsx                # [MODIFY] Replace synthetic 10-Category Snapshot with calm onboarding (+ Add Tracker / + Create Workspace / Starter Templates)
│       ├── settings/
│       │   ├── SettingsPage.tsx                 # [MODIFY] Sticky bottom Save/Discard bar, dirty indicator, inline validation, scroll-visible banners, 409 recovery
│       │   ├── ScoringTargetsSection.tsx        # [MODIFY] Move legacy 10-category fields (incl. sleep_min/max_full_minutes) into collapsible backward-compatible accordion
│       │   └── PrivacySection.tsx               # [MODIFY] Separate ordinary Private Trackers from gated Vault (ARD-07); remove stale "deferred until M2" copy
│       ├── onboarding/
│       │   └── OnboardingChoiceCard.tsx         # Blank Workspace vs Cherry-Pick Starter Templates (shown when 0 trackers)
│       ├── workspaces/
│       │   ├── WorkspacePage.tsx                # /w/:slug — categories, 1-level subcategories, standard tracker cards, archive & empty delete [ARD-14]
│       │   ├── WorkspaceFormModal.tsx           # Distinct Create/Edit Workspace modal (slug validation, icon/color allowlist)
│       │   └── CategoryManagerModal.tsx         # Create/edit/archive/delete [ARD-14] categories & 1-level subcategories
│       ├── trackers/
│       │   ├── TrackersStudioPage.tsx           # /trackers — Active / Templates / Private (hideable) / Archived tabs + Add Tracker CTA
│       │   ├── AddTrackerModal.tsx              # [NEW] Guided 5-step wizard (Identity/optional Workspace/inline create/Visibility, 10-type Fields, Schedule/Statuses, Optional Rating, Optional Scoring)
│       │   ├── DeleteTrackerConfirmModal.tsx    # [NEW, ARD-14] Warns about cascade, shows entry count, recommends Archive first
│       │   ├── TrackerDetailPage.tsx            # /trackers/:id — Fields, Statuses, Rating, Scoring (M4), Separate Calendar, Entries & History, Archive/Delete
│       │   ├── FieldBuilderModal.tsx            # Add/edit all 10 field types + primary metric + aggregation
│       │   ├── StatusConfigEditor.tsx           # Custom labels, validated hex/tokens mapped to 5 status_kind buckets
│       │   ├── RatingRuleEditor.tsx             # [ARD-09] Visual range_tiers editor, scale config, overlap/gap inline errors, live rating-preview tester
│       │   ├── PrivateTrackerCalendarView.tsx   # [ARD-11] Dedicated separate calendar for visibility='private' trackers + R-06 notice
│       │   ├── TrackerEntryForm.tsx             # Dynamic typed form renderer for all 10 field types (tabular-nums)
│       │   ├── TrackerEntriesList.tsx           # [NEW, Approved ARD-15] Chronological multi-entry list w/ timestamps, edit/delete & running day totals
│       │   ├── TrackerAggregationSummary.tsx    # [NEW, Approved ARD-15] Reusable Daily/Weekly/Monthly/Custom + SUM/AVG/MIN/MAX/COUNT + Group-by summary w/ overlap notice & null empty states
│       │   └── QuickLogEntryModal.tsx           # Fast <10s modal logging active tracker entries
│       ├── calendar/
│       │   ├── CalendarPage.tsx                 # [ARD-10] /calendar — Overall (excl. private) vs Standard Tracker dropdown, Monthly view, Quick-Mark popover
│       │   ├── ManualMarkPopover.tsx            # Pick green/yellow/red/custom preset, optional note, Clear mark
│       │   ├── StatusPresetManagerModal.tsx     # Create/edit/reorder/archive custom status labels & #RRGGBB colors
│       │   └── DailyInspectorPage.tsx           # /daily/:date — day flags, overall mark + note, tracker logs, per-tracker rating explanation
│       └── templates/
│           └── TemplateGallery.tsx              # 10 Starter Templates + user templates, 1-click instantiate modal
└── tests/
    ├── ForgotPasswordFlow.test.tsx              # [NEW, ARD-13] Login link, uniform 202 confirmation, disabled 503 CLI fallback, ?token= URL strip, reset submit
    ├── TrackerEntryForm.test.tsx                # Renders & submits all 10 field types + Decimal formatting
    ├── TrackerAggregation.test.tsx              # [NEW, Approved ARD-15] Multi-entry CRUD list, period/agg/group switchers, non-disjoint overlap notice, explicit 0 vs null empty buckets, tabular-nums
    ├── AddTrackerModal.test.tsx                 # Guided wizard, optional/inline workspace, range_tiers live preview/overlap error, private visibility toggle
    ├── CalendarPage.test.tsx                    # Overall manual date mark without trackers, custom presets, notes, clear mark, unlogged vs missed, custom status labels
    ├── WorkspacesAndNav.test.tsx                # Core vs My Workspaces, delete guards [ARD-14], legacy route redirects, mobile nav cleanup, reserved slug error
    ├── TrackersStudio.test.tsx                  # Blank-or-template onboarding, Private tab hidden when hide_private_mode=true, archive vs delete confirmation
    ├── TemplateGallery.test.tsx                 # Instantiate starter template & Save as Template flow
    └── SettingsPage.test.tsx                    # [UPDATE] Sticky Save/Discard bar, dirty indicator, Discard reset, inline validation, reload persistence, 409 conflict
```

---

## 2. Migrations `0002a` & `0002b` Specification *(Unambiguous Linear Order — `25` Approved Canonical Tables)*

| Historical / Approved Row | `0002a` (`ARD-13`) | `0002b` (Base + `ARD-10`) | Total M2 Tables | Total Schema Tables (`0001`–`000x`) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `ARD-01`–`ARD-08` baseline only | 0 | 8 | `8` | `22` | Superseded baseline |
| Baseline + `ARD-13` only | 1 | 8 | `9` | `23` | Reference only |
| Baseline + `ARD-10` only | 0 | 10 | `10` | `24` | Reference only |
| **Baseline + `ARD-10` + `ARD-13` (`ARD-01`–`ARD-15`)** | **1** | **10** | **`11`** | **`25`** | **Active Approved Target** |

- **Unambiguous Linear Migration Chain:**
  `0001_initial_core_tables` (`down_revision = None`) → `0002a_password_reset_tokens` (`down_revision = "0001_initial_core_tables"`) → `0002b_configurable_platform_core` (`down_revision = "0002a_password_reset_tokens"`) → `0003_scoring_v2_and_reflections` (`down_revision = "0002b_configurable_platform_core"`) → `0004_gamification_events` (`down_revision = "0003_scoring_v2_and_reflections"`) → `0005_telemetry_and_sync` (`down_revision = "0004_gamification_events"`). `render_as_batch=True` enabled in `alembic/env.py`. **`0001_initial_core_tables.py` is never modified.**
- **Isolated `0002a_password_reset_tokens` (`1` table, *Approved `ARD-13`*):** Creates `password_reset_tokens` (`token_hash` unique SHA-256 hex digest, `expires_at_utc` [default `+30 min`, `Q3`], `used_at_utc`, `revoked_at_utc`, `revoked_reason`, active-token composite index).
- **Platform `0002b_configurable_platform_core` (`10` tables = `8` base + `2` *Approved `ARD-10`*):** `workspaces`, `tracker_categories` (`workspace_id` `NOT NULL CASCADE`), `trackers` (nullable `workspace_id` `SET NULL` [`ARD-14`/`Q4`], `visibility` [`ARD-11`], `tracking_mode` & `target_config_json` *[`ARD-15` Clarification]*, `rating_enabled`/`rating_config_json`/`'range_tiers'` [`ARD-09`]), `tracker_fields` *(`0` new columns — `yes_no` reuses canonical boolean `achieved` field)*, `tracker_entries` *(index refined to `(user_id, tracker_id, record_date, occurred_at_utc)`; `target_snapshot_json` [`ARD-15` Clarification])*, `tracker_daily_summaries` (`status_label_snapshot` [`ARD-14`], `status_source` *[`ARD-15` Clarification]*, `computed_rating`/`rating_scale_max`/`rating_explanation_json` [`ARD-09`], `field_aggregates_json` *[`Approved ARD-15`, default `{}`, incl. `unit_snapshot`]*), `tracker_templates`, `dashboard_widgets`, `calendar_status_presets`, `calendar_day_marks`. *(Still **`10` tables in `0002b` / `11` M2 / `25` canonical total**; `ARD-15` + Universal Tracking Modes add `0` new tables.)* (Exact columns, types, and `CHECK` constraints match [DATABASE.md §3.1b & §3.2](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md).)
- **SQLite & PostgreSQL Safe Partial Unique Indexes:**
  1. `uq_tracker_fields_primary_metric`: `ON tracker_fields (tracker_id) WHERE is_primary_metric = true AND is_archived = false`.
  2. `uq_tracker_entries_user_client_id`: `ON tracker_entries (user_id, client_entry_id) WHERE client_entry_id IS NOT NULL`.
  3. `uq_tracker_templates_system_key`: `ON tracker_templates (template_key) WHERE scope = 'system_starter'`.
  4. `uq_tracker_templates_user_key`: `ON tracker_templates (user_id, template_key) WHERE scope = 'user_custom'`.
  5. `uq_calendar_day_marks_overall` *(Approved `ARD-10`)*: `ON calendar_day_marks (user_id, record_date) WHERE scope_type = 'overall'`.
  6. `uq_calendar_day_marks_tracker` *(Approved `ARD-10`)*: `ON calendar_day_marks (user_id, tracker_id, record_date) WHERE scope_type = 'tracker'`.
- **10 Seeded `system_starter` Templates (`starter_seeds.py`):**
  1. `starter.study_productivity` (`multi_entry`, suggested workspace `Learning & Work`)
  2. `starter.digital_discipline` (`single_daily`, `connector_key='android_app_usage'`, `Digital Wellbeing`)
  3. `starter.nutrition` (`multi_entry`, `Health` — *enriched per Approved `ARD-15` with manual `meal_type` [`select`: breakfast/lunch/snacks/dinner], `calories` [`number`, `kcal`, `sum`], and optional manual macros `protein_g`/`carbs_g`/`fat_g` [`number`, `g`, `sum`]; zero external nutrition DB; Expense & Nutrition remain configurable templates only, never hardcoded modules*)
  4. `starter.fitness_activity` (`multi_entry`, `Health`)
  5. `starter.sleep_recovery` (`single_daily`, `Health`)
  6. `starter.personal_habits` (`single_daily`, `Daily Habits`)
  7. `starter.financial_discipline` (`multi_entry`, `Finance`)
  8. `starter.goal_completion` (`multi_entry`, `Planning` — *Goals begin here per `ARD-04`*)
  9. `starter.time_management` (`single_daily`, `Learning & Work`)
  10. `starter.self_discipline_reflection` (`single_daily`, `Reflections`)
- **All Starter Templates default to `visibility = 'standard'`, `rating_enabled = false`, `scoring_enabled = false`** (`ARD-05` #5: explicit user opt-in only) and carry editable starting target suggestions (zero hardcoded personal targets in code per `OD-08`).
- **Backward Compatibility:** `GET /api/v1/settings` and `PATCH /api/v1/settings` (including `targets_json`, `version` optimistic concurrency, and all M1 auth/settings tests) remain 100% intact. No existing user data is rewritten or deleted.
- **`downgrade()`:** Drops partial unique indexes and tables in reverse FK dependency order (`0002b`: `calendar_day_marks`, `calendar_status_presets`, `dashboard_widgets`, `tracker_templates`, `tracker_daily_summaries`, `tracker_entries`, `tracker_fields`, `trackers`, `tracker_categories`, `workspaces`; `0002a`: `password_reset_tokens`).

---

## 3. Backend Core Services & Security Invariants

### 3.1 `workspaces` & `tracker_categories` (`ARD-03` + Approved `ARD-14` / `Q5`)
- **Reserved Core Slugs:** `{"calendar", "daily", "analytics", "trackers", "settings", "vault", "telemetry", "login", "setup", "forgot-password", "reset-password", "w", "api", "health", "new"}` — case-insensitive match rejected with `422 RESERVED_SLUG`.
- **Slug Normalization:** Strict regex `^[a-z0-9]+(?:-[a-z0-9]+)*$`, length `2..80`.
- **1-Level Subcategory Guard:** When setting `parent_category_id`:
  - Must belong to same `user_id` AND same `workspace_id` (`404`/`422` otherwise).
  - Parent itself must have `parent_category_id IS NULL` (rejects depth `> 1` with `422 MAX_CATEGORY_DEPTH`).
  - Category cannot be its own parent or become a parent while already having children (`422 CATEGORY_CYCLE`).
- **Soft Archive & Safe Delete (`Approved ARD-14` / `Q5`):**
  - **Archive is the default reversible operation** — hides workspace/category from active lists without deleting child categories, trackers, entries, or summaries.
  - `DELETE /api/v1/categories/{id}` safely sets `trackers.category_id = NULL` and child subcategories' `parent_category_id = NULL` (`ON DELETE SET NULL`) — never destroys trackers or entries.
  - `DELETE /api/v1/workspaces/{id}` returns `409 WORKSPACE_NOT_EMPTY` while any tracker (active or archived) remains assigned (**no force deletion — `?force=true` prohibited per `Q5`**); cleans up workspace-bound `dashboard_widgets` transactionally when empty deletion succeeds.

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
  - On `PATCH /entries/{id}`, previously stored archived field keys are retained read-only without failing validation; new unknown keys are strictly rejected (`422 UNKNOWN_FIELD_KEY`). Untouched legacy values (e.g., previously valid, later-removed `select` option keys) are preserved read-only on partial edits *(Approved `ARD-15`)*.
  - Field unit & aggregation-mode validation *(Approved `ARD-15`)*: `unit` validated `<= 20` chars (`currency` requires valid ISO 4217 code match; never silently sum mismatched units/currencies); `aggregation_mode` validated compatible with `field_type` (`422 INCOMPATIBLE_AGGREGATION_MODE`: `sum`/`avg`/`min`/`max` restricted to `number`, `duration`, `currency`, `rating`; non-numeric types `boolean`, `text`, `select`, `multi_select`, `checklist`, `time_of_day` allow `count`/`latest` only).
  - Changing `unit`, `currency_code`, `aggregation_mode`, `is_primary_metric`, `validation_json`, `status_config_json`, `rating_config_json`, or `target_config_json` applies forward-only without silently mutating or reinterpreting historical `tracker_entries` (`target_snapshot_json` stays frozen at log time), `tracker_daily_summaries` (`unit_snapshot` preserved), or `daily_scores` *(Approved `ARD-15`)*. Changing `tracking_mode` (`manual_input` ↔ `yes_no`) once entries exist returns **`409 TRACKING_MODE_LOCKED`** (archive and create a new tracker instead). Switching `entry_mode` from `single_daily` → `multi_entry` is approved forward-only; switching `multi_entry` → `single_daily` returns **`409 ENTRY_MODE_CONFLICT`** whenever any historical date contains `> 1` entry — never automatically deleting, merging, or overwriting historical entries *(Approved `ARD-15` / `Q10`)*.
  - Universal Tracking Modes, Subtypes, XOR Rule & Storage Split *(Approved `ARD-15` Clarification, `trackers/target_evaluator.py`)*: `tracking_mode` is orthogonal to `entry_mode`.
    - `yes_no` supports **`simple_binary`** (`target_config_json = NULL` or `{"kind":"simple_binary","condition_label"?}` — forbids `operator`/`target_value`/`unit` w/ `422 INVALID_TARGET_CONFIG`) and **`threshold_condition`** (`{"kind":"threshold_condition","operator":"lt"|"lte"|"gt"|"gte"|"eq"|"neq","target_value":DecimalString,"unit","condition_label"?}` — zero `eval()`; `422 INVALID_TARGET_CONFIG`). Auto-provisions/validates canonical boolean field `achieved` (`is_required=true`, `is_primary_metric=true`, `aggregation_mode='latest'` or `'count'`). Reserved keys `achieved`, `observed_value`, `evaluation_source` cannot be shadowed by custom fields on `yes_no` (`422 RESERVED_FIELD_KEY`).
    - **Single-authoritative-outcome XOR rule:** `simple_binary` accepts `values_json.achieved: bool` only (`evaluation_source='direct_answer'`; rejects `observed_value` w/ **`422 OBSERVED_VALUE_UNSUPPORTED`**). `threshold_condition` accepts **either** `values_json.achieved: bool` alone (`evaluation_source='direct_answer'`) **or** `values_json.observed_value: DecimalString` alone (`evaluation_source='observed_value'`; server computes `achieved` + `primary_boolean_value` via exact `Decimal`); sending both returns **`422 AMBIGUOUS_TARGET_INPUT`**.
    - **Storage split:** `observed_value` and `evaluation_source` live alongside `achieved` inside **`tracker_entries.values_json`**; `tracker_entries.primary_boolean_value` is the canonical evaluated outcome; **`tracker_entries.target_snapshot_json`** freezes **only** target config & evaluation metadata (never `observed_value`). Editing `observed_value` via `PATCH /entries/{id}` re-evaluates `achieved`/`primary_boolean_value` strictly against the entry's **frozen `target_snapshot_json`**.
    - `manual_input` allows optional `target_config_json` (`{"kind":"reference_target",...,"auto_evaluate_status":false}`) as informational reference without forcing success/failure.
  - When `record_date` is omitted on `POST`, derive deterministically via `occurred_at_utc.astimezone(ZoneInfo(user_settings.timezone)).date()`; reject naive datetimes (`422`). `PATCH /entries/{id}` preserves `occurred_at_utc` and `created_at_utc` unless `occurred_at_utc` is explicitly changed; changing `record_date` (`D1` → `D2`) transactionally recomputes summaries for **both** `D1` and `D2` *(Approved `ARD-15`)*.
- **Permanent Tracker Deletion, Nullable Workspace & `single_daily` Upsert (`Approved ARD-14`, `Q4`, `Q8`):**
  - `trackers.workspace_id` is nullable (`ON DELETE SET NULL`, **`Q4`**) so users can create standalone custom trackers with zero predefined workspaces or categories. Whenever `category_id` is set, service validates `tracker.workspace_id == category.workspace_id`.
  - Duplicate `POST /api/v1/trackers/{id}/entries` on `entry_mode = 'single_daily'` for the same `(user_id, tracker_id, record_date)` performs an atomic **upsert returning `200 OK`** (`Q8`).
  - `DELETE /api/v1/trackers/{id}` cascades child `tracker_fields`, `tracker_entries`, `tracker_daily_summaries`, and per-tracker `calendar_day_marks` (`ON DELETE CASCADE`), transactionally deletes `dashboard_widgets` referencing that `tracker_id`, and **preserves immutable `tracker_score_snapshots`** (`ON DELETE SET NULL` + `tracker_name_snapshot`). Soft-archive (`POST .../archive`) remains the default reversible action.
- **Declarative Metadata Safety:** Zero `eval()`, `exec()`, or expression strings. `scoring_rule_type` & `scoring_config_json` validated strictly against the 8 whitelisted rule schemas (incl. approved `range_tiers`, even before M4 computes scores). `icon` checked against curated Lucide allowlist; `color_token` checked against token allowlist or `^#[0-9a-fA-F]{6}$`.

### 3.3 `trackers/rating_engine.py` (Configurable Per-Tracker Rating Engine — Approved `ARD-09`)
- **Decoupled from Overall Scoring:** Runs whenever `tracker.rating_enabled = true` even when `scoring_enabled = false`.
- **`yes_no` Compatibility Guardrail (`ARD-09` + `ARD-15`):** On `yes_no` trackers, only the `binary` rating rule is permitted; numeric-only rules (`range_tiers`, `threshold_linear`, `cap_decay`, `target_band`, `scale_linear`) return **`422 INCOMPATIBLE_RATING_RULE`**. On conflicting `multi_entry` `yes_no` days (`0 < A < N`), computes deterministic proportional exact `Decimal` rating `scale_min + (A/N) * (scale_max - scale_min)` with explicit `rating_explanation_json` trace (e.g., `"2 of 3 achieved -> 6.67/10"`).
- **Supported Rules:** `range_tiers` (8th whitelisted declarative rule) plus 6 single-field rules (`binary`, `threshold_linear`, `cap_decay`, `target_band`, `scale_linear`, `checklist_ratio`) over exact Python `Decimal` and configurable `scale_min`/`scale_max` (`0 <= scale_min < scale_max <= 1000`). Zero `eval()`, `exec()`, or user scripts.
- **Interval Validation:** Rejects ratings outside `[scale_min, scale_max]`, inverted/empty ranges, duplicate unbounded endpoints, overlapping/contradictory boundaries (`422 RATING_RULE_OVERLAP`), and unintended gaps (`gap_policy='reject'` → `422 RATING_RULE_GAP`; recognizes integer-step contiguity for `duration`/`rating` so `[0,60]` + `[61,120]` + `>240` is valid).
- **Missing Data Neutrality & Explainability:** Unlogged/exempt/missing-field inputs return `computed_rating = None` (never `0`) with structured `rating_explanation_json` stored on `tracker_daily_summaries` and returned by `POST /api/v1/trackers/rating-preview`.

### 3.3b `trackers/aggregation_engine.py` (Reusable Multi-Entry & Period/Group Aggregation — *Approved `ARD-15`, `Q10`–`Q12`, 2026-12-21*)
- **Domain-Agnostic Reuse:** One engine serves Expense (`starter.financial_discipline`), Nutrition (`starter.nutrition`), Study, Water, and any custom tracker using **exact Python `Decimal` arithmetic (`ROUND_HALF_UP`) — zero floating-point arithmetic (`float` or SQLite `REAL`)** for currency or numeric aggregation. Expense and Nutrition remain configurable templates only, never hardcoded modules; zero external databases.
- **Supported Operations, Unit Safety & Determinism (`GET /api/v1/trackers/{id}/aggregations`):**
  - `period`: `'daily' | 'weekly' | 'monthly' | 'custom'` over inclusive `[from, to]` (max `400` days per request).
  - Groups strictly by persisted `tracker_entries.record_date` (never re-converting historical `occurred_at_utc` with a newer timezone). Weekly buckets align strictly to `user_settings.week_start_day` (default `1` = Monday); monthly buckets align to calendar months.
  - Deterministic, testable report ordering: ascending period buckets, deterministic group ordering with `group_key` tie-breaker, explicit `uncategorized` (`null`) bucket, and `Decimal` strings rounded via `ROUND_HALF_UP`.
  - Aggregations: `sum`, `avg`, `min`, `max`, `count` (plus `latest`), defaulting to each field's `aggregation_mode` while allowing read-only query overrides validated against `field_type` (`422 INCOMPATIBLE_AGGREGATION_MODE` if e.g. `sum` requested on `text`/`select`/`boolean`). `yes_no` trackers expose `count`, `latest`, `achieved_count`, `not_achieved_count`, and `achievement_rate` (excluding unlogged periods per `Q12`; explicit `achieved: false` yields `achievement_rate: "0.0000"`), reject `sum`/`avg`/`min`/`max` on boolean `achieved`, and **do not silently aggregate `values_json.observed_value` as a numeric metric** (units/targets may evolve forward-only). Never silently sum mismatched units or ISO 4217 currency codes.
  - Dynamic `group_by_field_key` (`Q11`): supports `select`, `boolean`, `rating`, `text` (trimmed value) as **disjoint partitions** (`is_disjoint_partition: true`, `share_pct` sums to `100.00%`) **and** `multi_select` tag attribution as **non-disjoint partitions** (`is_disjoint_partition: false`, `share_pct: null`, plus explicit `overlap_notice` warning that group totals may overlap and **must not be added together** as independent categories).
  - Empty-bucket neutrality (`Q12`): buckets with `entry_count == 0` return `has_entries: false`, `entry_count: 0`, `count: 0`, and `sum/avg/min/max: null`. An explicitly entered numerical zero (e.g., `0.00` expense or `0 kcal`) remains a valid logged entry (`has_entries: true`, `entry_count: 1`, `count: 1`, `sum: "0.00"`) and is never confused with missing data.
- **Ownership, Privacy & Scoring Decoupling:** Enforces strict `user_id` ownership (`404` on cross-user IDs) and `ARD-11` private tracker authorization (owner-only via tracker-scoped endpoint; excluded from overall/cross-tracker views & logs). Works with `scoring_enabled = false` and `rating_enabled = false` (strictly independent of `ARD-05` & `ARD-09`). Preserves `25` canonical / `11` M2 tables (`0` new tables).

### 3.4 `calendar/summary_service.py`, `presets_service.py` & `marks_service.py` (Approved `ARD-10`)
- **Custom Status Presets (`presets_service.py`):** Lazy-seeds 4 defaults (`green` `"On Track"`, `yellow` `"Partial"`, `red` `"Missed"`, `neutral` `"Rest / Neutral"`), enforces max 20 active presets per user, validates `#RRGGBB` or token colors, soft-archives without erasing historical mark snapshots.
- **Manual Date Marks (`marks_service.py`):** Overall marks (`scope_type='overall'`, `tracker_id=NULL`) require zero trackers and store `status_label_snapshot` + `color_token_snapshot` + optional `notes` (`<= 4,000` chars). Per-tracker marks (`scope_type='tracker'`) trigger transactional `recompute_daily_summary`. Unmarked/unlogged dates render `unlogged` (`#1F2631`), never `missed`.
- **Single-Day Pure Function (`recompute_daily_summary`):**
  1. Loads `tracker`, active/primary `tracker_fields`, `tracker_entries`, per-tracker `calendar_day_marks`, and `daily_records` flags for `(user_id, tracker_id, record_date)`.
  2. Evaluates `is_scheduled`, `is_exempt`, and `aggregation_mode` (`sum`, `avg`, `latest`, `max`, `min`, `count`) using exact `Decimal` — populating `aggregated_value` (primary metric) and per-field daily stats (incl. `unit_snapshot`) in `field_aggregates_json` *(Approved `ARD-15`)*. Deleting the final entry on a date resets `entry_count = 0`, `aggregated_value = NULL`, `field_aggregates_json = {}`, `completion_ratio = NULL`, and `computed_rating = NULL` while preserving explicit `calendar_day_marks` / `daily_records` exemptions (else `unlogged`).
  3. Resolves `status_key`, `status_label_snapshot` *(Approved `ARD-14`)*, `status_kind` (`complete`/`partial`/`missed`/`neutral`/`unlogged`), `status_source` *(`entry`/`manual_mark`/`exemption`/`unlogged`, `ARD-15` Clarification)*, and `status_color_token` using strict deterministic precedence: (a) explicit per-tracker `calendar_day_marks` (`status_source='manual_mark'`; never mutates `tracker_entries`) or entry `status_override_key` (`status_source='entry'`), (b) day exemption (`daily_records`) → `neutral` (`status_source='exemption'`), (c) evaluated `trackers.status_config_json` / `yes_no` deterministic rollup for `N = entry_count`, `A = count(achieved=true)`, `F = count(achieved=false)` (`N==0` → `unlogged`; `A==N` → `complete`/`achieved`/`1.0000`; `F==N` → `missed`/`not_achieved`/`0.0000`; conflicting `A>0 & F>0` → default `multi_entry_conflict_policy='partial'`: `status_kind='partial'`, `status_key='mixed_achieved'`, `completion_ratio = Decimal(A)/Decimal(N)` `ROUND_HALF_UP`, 4 dp; optional declarative override in `status_config_json`: `'all_achieved'` | `'any_achieved'` | `'latest'`; `status_source='entry'`), (d) unscheduled + `entry_count == 0` → `neutral` (`status_source='unlogged'`), (e) otherwise **`unlogged`** (`status_source='unlogged'`, `#1F2631`, never `missed`!).
  4. Computes `computed_rating`, `rating_scale_max`, and `rating_explanation_json` via `rating_engine.py` when `rating_enabled = true`.
  5. Upserts `tracker_daily_summaries` row **inside the same DB transaction**.
- **Deterministic Rebuild (`rebuild_tracker_summaries`):** Caps single request to `400` days; deletes and deterministically regenerates summaries from canonical records via `POST /api/v1/calendar/rebuild`.

### 3.5 Private Trackers Isolation & Log/Error Redaction (Approved `ARD-11` / `Q7`)
- **Access Model (`Q7`):** Uses **session authentication, `hide_private_mode`, and strict backend authorization**. It is **NOT encryption and NOT a separate security boundary**.
- **Default Exclusion:** `GET /api/v1/trackers` filters `visibility = 'standard'` by default; private trackers return only with explicit `?include_private=true` or `?visibility=private`.
- **Overall Calendar & Dashboard Isolation:** Overall `/calendar/*` queries strictly exclude `visibility = 'private'` trackers, summaries, and marks. `dashboard_widgets` rejects binding a private tracker (`422 PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD`).
- **Scoring & Log Safety:** `scoring_enabled` forced `false` on private tracker creation (explicit user confirmation required to enable). `core/logging.py` and `core/errors.py` scrub `notes`, `values_json`, `target_config_json`, `target_snapshot_json`, `condition_label`, private tracker names/descriptions, and raw validation input echoes so sensitive content never enters logs or error envelopes.
- **Explicit Distinction:** Ordinary private trackers are stored in standard SQLite tables on unencrypted `ext4` (`R-06` notice shown) and are NOT AES-256-GCM ciphertext; the gated Private Vault (`ARD-07` / `Q9`) remains completely separate.

### 3.6 `templates`, `dashboard` & Android Sync Readiness
- **`templates`:** `system_starter` rows are immutable (`403 SYSTEM_TEMPLATE_READONLY` on edit/archive). `POST /templates/{id}/instantiate` atomically creates (or reuses) workspace + category + tracker + fields (with `scoring_enabled=false`, `rating_enabled=false` unless explicitly passed and validated). `POST /templates` ("Save as Template") copies schema/status/rating/scoring defaults only — **zero** `tracker_entries`.
- **`dashboard`:** Seeds 3 calm starter widgets (`score_ring`, `calendar_heatmap`, `streak_xp`) on first read if none exist. Verifies every `tracker_id` / `workspace_id` inside `config_json` belongs to `current_user_id` and is not `visibility = 'private'`.
- **Android Integration Hooks:** `tracker_entries.client_entry_id` enforces idempotent dedup for offline/Android retries; `source` distinguishes `'manual'`, `'timer'`, `'telemetry'`, `'import'`; `trackers.connector_key` reserves bindings like `'android_app_usage'` for M6 without altering schema.

### 3.7 Optional Email Password Recovery Service (`core/email.py` & `modules/auth/*` — *Approved `ARD-13`, `Q2`, `Q3`*)
- **Provider Abstraction (`Q2`):** `EmailProvider` protocol with `ResendEmailProvider` posting JSON to `https://api.resend.com/emails` via **`httpx`** (promoted from dev to runtime dep in `backend/pyproject.toml`). Zero heavy third-party email SDK; provider remains cleanly swappable.
- **Credential & Origin Hygiene (`Q3`):** Configured strictly via gitignored `backend/.env` (`EMAIL_RECOVERY_ENABLED=false` default, `EMAIL_PROVIDER=resend`, `RESEND_API_KEY` as `SecretStr`/`repr=False` with placeholder-marker rejection when enabled, `RESEND_FROM_EMAIL`, `APP_PUBLIC_BASE_URL`, `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=30` [`10..60`]). Reset links are built **solely** from `APP_PUBLIC_BASE_URL` (never request `Host`/`Origin`/`X-Forwarded-Host`). `RESEND_API_KEY` and raw reset tokens are scrubbed from logs/errors.
- **Token Lifecycle (`password_reset_tokens`):** Generates 256-bit `secrets.token_urlsafe(32)`, stores **only** SHA-256 hex digest in `token_hash`. Requesting a new token supersedes prior active tokens (`revoked_reason='superseded'`). Reset consumption (`POST /api/v1/auth/reset-password`) runs inside **one DB transaction**: atomic conditional `UPDATE` setting `used_at_utc` only where `used_at_utc IS NULL AND revoked_at_utc IS NULL AND expires_at_utc > now`, Argon2id password update (`10..128` chars), revoking remaining reset tokens, and revoking **all active `auth_sessions`** (`revoked_reason='password_changed'`, immediately killing refresh cookies AND JWT access tokens via M1 `SEC-M1`), plus clearing the refresh cookie on the response.
- **Anti-Enumeration & Unavailability Behavior:**
  - `GET /api/v1/auth/recovery-status` returns only global non-sensitive `{"email_recovery_enabled": bool}`.
  - When `EMAIL_RECOVERY_ENABLED=false`: `POST /api/v1/auth/forgot-password` returns `503 EMAIL_RECOVERY_UNAVAILABLE` **before** any DB lookup (zero enumeration), directing local owners to the M1 CLI (`python -m app.cli.recover_account --email <email>`).
  - When `EMAIL_RECOVERY_ENABLED=true`: `POST /api/v1/auth/forgot-password` **always** returns uniform `202 Accepted` with generic copy whether the email exists, is inactive, or hits a transient Resend/network outage. On delivery failure, the newly created token is revoked (`revoked_reason='delivery_failed'`) and a sanitized error is logged server-side.
  - `POST /api/v1/auth/reset-password` returns uniform `400 INVALID_OR_EXPIRED_RESET_TOKEN` for invalid, expired, used, or revoked tokens.
- **Rate Limiting & Referrer Protection:** Lightweight DB/in-process rate limits (max 3 emails/account/15m, max 10 requests/IP/15m — zero Redis). Reset page emits `Referrer-Policy: no-referrer`, strips `?token=` from browser URL via `window.history.replaceState` on mount, and submits token inside the `POST` JSON body.
- **Local-First & Privacy Disclosure:** Core SANKALPA needs zero internet or Resend account. Email recovery requires outbound HTTPS internet access and a configured Resend sender; only recipient email and reset link leave the host. Resetting login password does **not** reset or unlock the separate Private Vault passcode (`ARD-07`).

---

## 4. M2 API Contracts & Error Semantics (`/api/v1/*`)

Existing M1 endpoints (`/health`, `/setup/*`, `/auth/*`, `/settings`) remain **100% backward-compatible**. All authenticated endpoints require Bearer JWT (`get_current_user` backed by M1 `auth_sessions` check), return M1 standard `{error: {code, message, details, request_id}}` on errors (never echoing sensitive notes/values/tokens), enforce `user_id` isolation (`404` on cross-user IDs), and return `409 VERSION_CONFLICT` on stale `version`.

| Method & Path | Status Tag | Purpose | Key Codes |
| :--- | :---: | :--- | :--- |
| `GET /auth/recovery-status` | Approved (`ARD-13`) | Public global `{"email_recovery_enabled": bool}` (zero user data) | `200` |
| `POST /auth/forgot-password` | Approved (`ARD-13`) | Request reset email (`503` pre-DB when disabled; uniform `202` when enabled) | `202`, `422`, `429`, `503 EMAIL_RECOVERY_UNAVAILABLE` |
| `POST /auth/reset-password` | Approved (`ARD-13`) | Consume single-use `30m` token, update password, revoke all `auth_sessions` | `200`, `400 INVALID_OR_EXPIRED_RESET_TOKEN`, `422` |
| `GET /workspaces` · `POST /workspaces` | Approved | List (optional `?include_archived=`) / Create workspace | `200`, `201`, `409 DUPLICATE_SLUG`, `422 RESERVED_SLUG` |
| `GET /workspaces/{id}` · `PATCH /workspaces/{id}` | Approved | Fetch / Update workspace (optimistic `version`) | `200`, `404`, `409`, `422` |
| `DELETE /workspaces/{id}` | Approved (`ARD-14`/`Q5`) | Delete empty workspace only (**no force delete**; cleans targeting widgets) | `204`, `404`, `409 WORKSPACE_NOT_EMPTY` |
| `POST /workspaces/{id}/archive` · `POST /workspaces/{id}/restore` | Approved | Soft-archive / restore (default lifecycle op) | `200`, `404` |
| `PUT /workspaces/reorder` | Approved | Batch update `sort_order` | `200`, `404` |
| `GET /workspaces/{id}/categories` · `POST /workspaces/{id}/categories` | Approved | List tree / Create category or 1-level subcategory | `200`, `201`, `404`, `422 MAX_CATEGORY_DEPTH` |
| `PATCH /categories/{id}` · `POST /categories/{id}/archive` · `POST /categories/{id}/restore` | Approved | Update / archive / restore category | `200`, `404`, `409`, `422 CATEGORY_CYCLE` |
| `DELETE /categories/{id}` | Approved (`ARD-14`) | Delete category (`SET NULL` on trackers & child subcategories) | `204`, `404` |
| `GET /trackers` · `POST /trackers` | Approved (`ARD-11`/`14`/`15`/`Q4`) | List (**defaults `visibility='standard'`; opt-in `?include_private=true`**) / Create tracker (nullable `workspace_id`, `tracking_mode`, nullable `target_config_json`, fields, rating rule) | `200`, `201`, `404`, `422 INVALID_TARGET_CONFIG`, `422 INCOMPATIBLE_RATING_RULE` |
| `POST /trackers/rating-preview` | Approved (`ARD-09`) | Validate `rating_config_json` (`range_tiers`, scale, bounds) & evaluate test input | `200`, `422 RATING_RULE_OVERLAP`, `422 RATING_RULE_GAP`, `422 INCOMPATIBLE_RATING_RULE` |
| `GET /trackers/{id}` · `PATCH /trackers/{id}` | Approved (`ARD-09`/`11`/`14`/`15`) | Read tracker + fields / Update metadata, workspace, visibility, `target_config_json` (forward-only), schedule, status, rating, scoring config (`tracking_mode` locked once entries exist) | `200`, `404`, `409 TRACKING_MODE_LOCKED`, `422 INVALID_TARGET_CONFIG`, `422 INCOMPATIBLE_RATING_RULE` |
| `DELETE /trackers/{id}` | Approved (`ARD-14`) | Permanently delete tracker (confirmed; cascade children, clean widgets, preserve `tracker_score_snapshots`) | `204`, `404` |
| `POST /trackers/{id}/archive` · `POST /trackers/{id}/restore` | Approved | Non-destructive archive / restore (recommended default) | `200`, `404` |
| `POST /trackers/{id}/fields` · `PATCH /trackers/{id}/fields/{field_id}` | Approved | Add / edit field (`field_key` locked after 1st entry; reserved `yes_no` keys rejected) | `201`, `200`, `409 FIELD_KEY_LOCKED`, `422 RESERVED_FIELD_KEY` |
| `POST /trackers/{id}/fields/{field_id}/archive` · `PUT /trackers/{id}/fields/reorder` | Approved | Soft-archive field (preserves history) / reorder | `200`, `404`, `422` |
| `GET /trackers/{id}/entries?from=&to=&limit=&cursor=` | Approved | Paginated entries (includes archived field values read-only) | `200`, `404` |
| `POST /trackers/{id}/entries` | Approved (`Q8`/`ARD-15`) | Dynamic-validated entry write (`single_daily` upsert → **`200 OK`** / `multi_entry` → `201` / `client_entry_id` dedup; `yes_no` XOR rule) + rollup + rating | `201`/`200`, `404`, `422 AMBIGUOUS_TARGET_INPUT`, `422 OBSERVED_VALUE_UNSUPPORTED`, `422 PAYLOAD_TOO_LARGE` |
| `PATCH /entries/{id}` · `DELETE /entries/{id}` | Approved (`ARD-15`) | Edit / delete entry + transactional summary & rating recompute (re-evaluates `observed_value` against frozen `target_snapshot_json`; dual-date on `record_date` change & reset on final delete) | `200`/`204`, `404`, `409`, `422 AMBIGUOUS_TARGET_INPUT`, `422 OBSERVED_VALUE_UNSUPPORTED` |
| `GET /trackers/{id}/aggregations?period=&from=&to=&fields=&aggregation=&group_by_field_key=` | Approved (`ARD-15`) | Read-only deterministic exact `Decimal` period (`daily`/`weekly`/`monthly`/`custom` `<= 400d`) & dynamic category/group-wise summaries (`SUM`/`AVG`/`MIN`/`MAX`/`COUNT`/`latest`, `overlap_notice` on non-disjoint `multi_select`, `null` empty periods vs explicit `0`); honors `user_id` & `ARD-11` owner-only isolation | `200`, `404`, `422 INCOMPATIBLE_AGGREGATION_MODE` |
| `GET /templates?scope=` · `POST /templates` | Approved | List templates / Save tracker as `user_custom` template | `200`, `201`, `404` |
| `POST /templates/{id}/instantiate` · `POST /templates/{id}/archive` | Approved | 1-click install / archive user template | `201`/`200`, `403 SYSTEM_TEMPLATE_READONLY`, `404` |
| `GET /calendar/status-presets` · `POST /calendar/status-presets` · `PATCH /calendar/status-presets/{id}` · `POST .../archive` · `PUT .../reorder` | Approved (`ARD-10`) | Manage custom status labels & colors (lazy-seeds 4 defaults, max 20 active) | `200`, `201`, `404`, `409`, `422` |
| `GET /calendar/marks?scope=&tracker_id=&from=&to=` | Approved (`ARD-10`) | List manual marks (overall excludes private trackers) | `200`, `404`, `422` |
| `PUT /calendar/marks/{date}` · `DELETE /calendar/marks/{date}` | Approved (`ARD-10`) | Upsert / clear **overall zero-tracker** manual date mark + note | `200`/`204`, `409`, `422` |
| `PUT /trackers/{id}/calendar/marks/{date}` · `DELETE /trackers/{id}/calendar/marks/{date}` | Approved (`ARD-10`) | Upsert / clear per-tracker mark + transactional summary recompute | `200`/`204`, `404`, `409`, `422` |
| `GET /calendar/month?year=&month=` · `GET /calendar/day/{date}/summaries` · `PUT /calendar/day/{date}/flags` | Approved (`ARD-10`/`11`) | Monthly overall view (excl. private) / daily summaries / `daily_records` flags | `200`, `422` |
| `GET /trackers/{id}/calendar/month?year=&month=` | Approved (`ARD-11`) | Separate per-tracker calendar (supports private trackers by owner) | `200`, `404` |
| `POST /calendar/rebuild` | Approved | Deterministically rebuild `tracker_daily_summaries` (incl. labels, marks & ratings) | `200`, `422` |
| `GET /dashboard/widgets` · `POST /dashboard/widgets` | Approved (`ARD-11`) | List (auto-seeds 3 calm defaults) / Add widget (rejects private trackers) | `200`, `201`, `404`, `422 PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD` |
| `PATCH /dashboard/widgets/{id}` · `DELETE /dashboard/widgets/{id}` · `PUT /dashboard/widgets/reorder` | Approved | Update (`title`, `size`, `is_pinned`, `config_json`) / remove / reorder | `200`/`204`, `404`, `409`, `422` |

---

## 5. M2 Frontend Design & Component Architecture

1. **Coherent Navigation & Legacy Cleanup (`Sidebar.tsx`, `MobileBottomNav.tsx`, `MoreDrawer.tsx`, `CommandPalette.tsx`):**
   - Sidebar top quick actions: **`+ Add Tracker`** and **`+ Create Workspace`** (two distinct discoverable actions).
   - Three groups: **Core System** (`Dashboard`, `Daily`, `Calendar`, `Tracker Studio`, `Analytics [M5 placeholder]`), **My Workspaces** (dynamic `/w/:slug`), **System** (`Telemetry [M6 placeholder]`, `Settings`).
   - Retire M1 hardcoded domain routes (`/study`, `/screen-time`, `/nutrition`, `/fitness`, `/finance`, `/habits`, `/goals`) via redirect to `/trackers?tab=templates`.
   - Mobile bottom nav: `Home`, `Calendar`, **`+` Quick Action FAB**, `Workspaces`, `More`. `CommandPalette` never indexes private trackers or Vault.
2. **Clean Dashboard Onboarding (`DashboardPage.tsx`):** Replaces synthetic `10-Category Snapshot` with calm onboarding CTAs (`+ Add Tracker`, `+ Create Workspace`, `Browse 10 Starter Templates`, `Mark Today on Calendar`).
3. **Guided Add Tracker Wizard (`AddTrackerModal.tsx`) & Rating Rule Editor (`RatingRuleEditor.tsx`):** 5-step flow (Identity/Workspace/Visibility/**Tracking Mode: `Manual Input` vs `Yes/No`** → Fields & Declarative Target Config [10-type fields + optional non-forcing `reference_target` for `manual_input`; **`Simple Yes/No` (prompt only, no numeric target required)** vs **`Threshold Condition` (6-operator builder + exact `Decimal` target + unit)** for `yes_no`] → Schedule/Statuses [incl. optional `multi_entry_conflict_policy` for `yes_no`] → Optional Rating Rules [`binary` only on `yes_no`; visual `range_tiers` editor + live `rating-preview` on `manual_input`] → Optional Scoring Opt-In).
4. **Calendar-First Monthly & Daily Views (`CalendarPage.tsx`, `ManualMarkPopover.tsx`, `StatusPresetManagerModal.tsx`, `DailyInspectorPage.tsx`):** Click any date to set Green/Yellow/Red/custom status + note without creating a tracker; manage presets inline; distinguish **Achieved** (`entry`+`complete`), **Mixed / Partial** (`entry`+`partial`, `mixed_achieved` e.g. `2/3`), **Not Achieved** (`entry`+`missed`), **Manually Marked** (`manual_mark` badge), and **Unlogged** (`unlogged` `#1F2631`, never `missed`) via `status_source` with paired text/ARIA labels; view rating calculation explanation trace.
5. **Private Trackers (`TrackersStudioPage.tsx`, `PrivateTrackerCalendarView.tsx`):** Isolated `Private` tab (hidden if `hide_private_mode = true`), dedicated separate calendar, optional blur, honest `R-06` ext4 disclosure.
6. **Redesigned Settings Page (`SettingsPage.tsx`):** Sticky bottom Save/Discard bar when dirty (`Unsaved changes` indicator, `Discard Changes`, `Save Changes`), inline validation, scroll-visible success/error feedback, `409 VERSION_CONFLICT` recovery, and collapsible **"Legacy v1.0.0 / Starter Default Targets"** accordion preserving `targets_json` API compatibility.
7. **Typed Entry Form (`TrackerEntryForm.tsx`):** For `manual_input`, dynamic form using `JetBrains Mono` `tabular-nums`, exact decimal string submission, star/segmented `rating`, inline checklist, pill selectors, optional non-forcing reference target hint. For `simple_binary` `yes_no`, renders prompt with 1-tap **Yes (Achieved)** / **No (Not Achieved)** buttons + optional note. For `threshold_condition` `yes_no`, offers an explicit **XOR toggle**: **Answer Yes/No** *or* **Enter Measured Value** (`observed_value`, auto-evaluated declaratively against active target). Inline validation errors + `request_id`.
8. **Auth Password Recovery UX (`LoginPage.tsx`, `ForgotPasswordPage.tsx`, `ResetPasswordPage.tsx` — *Approved `ARD-13`*):** `Forgot password?` link below password input on `/login`; `/forgot-password` calls `/auth/recovery-status` and shows uniform confirmation copy (plus local CLI fallback note when disabled or if no email arrives); `/reset-password` strips `?token=` via `window.history.replaceState` on mount, accepts new password (`10..128` chars), and redirects to `/login` with confirmation banner.
9. **Archive vs. Permanent Delete UX & Unrestricted Creation (`DeleteTrackerConfirmModal.tsx` — *Approved `ARD-14`*):** Add Tracker allows leaving workspace/category empty or creating one inline. Tracker menus default to **Archive** (reversible); **Delete Permanently** opens a confirmation modal displaying entry count, warning that history/summaries will be removed (immutable `tracker_score_snapshots` retained), and recommending Archive first.
10. **Multi-Entry Timeline & Reusable Aggregation Summary UI (`TrackerEntriesList.tsx`, `TrackerAggregationSummary.tsx` — *Approved `ARD-15`, `Q11`–`Q12`, 2026-12-21*):** Rendered inside `/trackers/:id` (and entry list inside `/daily/:date`) with zero hardcoded Expense or Nutrition pages (both remain configurable templates). Shows chronological entries with preserved local/UTC timestamps, frozen `target_snapshot_json` condition alongside `values_json.observed_value` (when present) for `yes_no` history, inline/modal edit, delete, and live day totals, plus `Daily`/`Weekly`/`Monthly`/`Custom` switcher, `SUM`/`AVG`/`MIN`/`MAX`/`COUNT` selector (only valid modes enabled per `field_type`), dynamic `Group by` field selector, and exact `JetBrains Mono` `tabular-nums` breakdown. Clearly displays an overlap warning banner on non-disjoint `multi_select` groups (`share_pct: null`) stating totals may overlap and **must not be added together**, and renders unlogged empty periods as calm neutral empty states distinct from explicit `0` (or `No`) entries.

---

## 6. Staged M2 Implementation Breakdown (Stages 1–8)

| Stage | Focus | Depends On | Deliverables | Acceptance Criteria | Verification Gate |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **Stage 1** | **Database Schema & Migrations `0002a` / `0002b`** | `ARD-08` M1 gate + explicit user start approval | `0002a_password_reset_tokens.py` (`1` table), `0002b_configurable_platform_core.py` (`10` tables = `8` base + `2` `ARD-10`; incl. `tracking_mode`, `target_config_json`, `target_snapshot_json`, `status_source`, `field_aggregates_json` & refined `tracker_entries` index per *Approved `ARD-15`*), `starter_seeds.py` (incl. enriched manual `starter.nutrition`), ORM models, `core/logging.py` & `errors.py` redaction | `0001` untouched; linear chain `0001 → 0002a → 0002b`; clean `upgrade`/`downgrade`/`upgrade` on temp SQLite with `FK=1`; exact table count `25` canonical (`11` M2) | `pytest test_migration_0002.py` + M1 suite + `ruff` + `mypy --strict` |
| **Stage 2** | **Optional Email Password Recovery API (`ARD-13`)** | Stage 1 | `core/email.py` (`ResendEmailProvider` + `httpx`), `core/config.py`, `.env.example`, `pyproject.toml`, `modules/auth/*` reset endpoints + rate limits + `no-referrer` | `503` pre-DB when disabled; uniform `202` when enabled (even on outage); SHA-256 hash-only; atomic single-use; revokes all `auth_sessions`; zero secrets/tokens in logs | `pytest test_password_reset.py` + `ruff` + `mypy --strict` |
| **Stage 3** | **Workspaces & Categories API (`ARD-03`, `ARD-14`)** | Stage 1 | `modules/workspaces/` (reserved slugs incl. reset routes, depth `<=1`, cycles, archive/restore, `DELETE /categories/{id}`, `DELETE /workspaces/{id}` `409`) | Cross-FK `user_id` isolation (`404`); empty workspace deletes & cleans widgets; non-empty returns `409` | `pytest test_workspaces_and_categories.py` + `ruff` + `mypy --strict` |
| **Stage 4** | **Trackers, Validator, Target Evaluator, Aggregation, Rating, Private & Delete API (`ARD-02`, `09`, `11`, `14`, `15`)** | Stage 3 | `modules/trackers/` (`validator.py`, `target_evaluator.py`, `aggregation_engine.py` [*Approved `ARD-15`*], `rating_engine.py`, `status_resolver.py`, nullable `workspace_id`, `visibility='private'`, `DELETE /trackers/{id}`, `rating-preview`, `GET /trackers/{id}/aggregations`) | All 10 field types + caps enforced; `manual_input` & `yes_no` (`simple_binary` nullable + `threshold_condition` 6 operators, XOR rule `422 AMBIGUOUS_TARGET_INPUT`/`OBSERVED_VALUE_UNSUPPORTED`, `422 RESERVED_FIELD_KEY`, `observed_value` in `values_json`, frozen config only in `target_snapshot_json`, `409 TRACKING_MODE_LOCKED`); `range_tiers` overlap/gap `422` & `yes_no` `422 INCOMPATIBLE_RATING_RULE`; `NULL` missing; private excluded & `condition_label` scrubbed; permanent delete cascades children & keeps score snapshots; multi-entry aggregations exact (`Decimal`, zero float), unit/mode-validated, tz-safe, deterministic, & scoring-independent | `pytest test_tracker_field_validator.py test_rating_engine.py test_trackers_and_entries.py test_multi_entry_and_aggregation.py test_tracker_deletion_and_lifecycle.py test_private_trackers_isolation.py` + `ruff` + `mypy --strict` |
| **Stage 5** | **Calendar Presets, Manual Marks, Rebuild, Templates & Widgets API (`ARD-04`, `06`, `10`, `14`, `15`)** | Stage 4 | `modules/calendar/` (`presets_service`, `marks_service`, `summary_service` w/ `status_label_snapshot`, `field_aggregates_json` [*Approved `ARD-15`*], dual-date PATCH & final-delete reset + `rebuild`), `modules/templates/`, `modules/dashboard/` | Zero-tracker overall marks work; snapshots survive preset edit; `rebuild` parity exact (incl. `field_aggregates_json` & `unit_snapshot`); private tracker rejected by widgets (`422`); templates copy zero entries | `pytest test_calendar_marks_and_presets.py test_daily_summaries_rebuild.py test_templates.py test_dashboard_widgets.py` + `ruff` + `mypy --strict` |
| **Stage 6** | **Frontend Auth Recovery, Navigation, Onboarding & Settings (`ARD-12`, `13`)** | Stage 2, Stage 5 | `LoginPage` link, `ForgotPasswordPage`, `ResetPasswordPage`, nav cleanup + legacy redirects, `DashboardPage` onboarding, `SettingsPage` sticky Save/Discard + collapsible legacy targets | `?token=` stripped on mount; disabled CLI fallback shown; dirty bar sticky & discards cleanly; inline validation + `409` recovery | `Vitest` (`ForgotPasswordFlow`, `WorkspacesAndNav`, updated `SettingsPage`) + `eslint` + `prettier` + `tsc --noEmit` |
| **Stage 7** | **Frontend Workspaces, Trackers Studio, Aggregation UI, Delete Modals & Templates (`ARD-09`, `11`, `14`, `15`)** | Stage 6 | `AddTrackerModal` (optional/inline workspace), `RatingRuleEditor`, `DeleteTrackerConfirmModal`, `WorkspacePage`, `CategoryManagerModal`, `TrackersStudioPage`, `PrivateTrackerCalendarView`, `TemplateGallery`, `TrackerEntryForm`, `TrackerEntriesList` & `TrackerAggregationSummary` [*Approved `ARD-15`*] | Standalone tracker creation works without predefined workspace; live `range_tiers` preview; Archive default vs Delete warning; Private tab hidden when `hide_private_mode=true`; multi-entry CRUD & period/group summaries (incl. overlap notice & explicit `0` vs empty) work across custom trackers | `Vitest` (`AddTrackerModal`, `TrackersStudio`, `TemplateGallery`, `TrackerEntryForm`, `TrackerAggregation`) + `eslint` + `prettier` + `tsc --noEmit` |
| **Stage 8** | **Frontend Calendar-First UI & Full M2 Readiness Review (`ARD-10`, `14`)** | Stage 7 | `CalendarPage` (Monthly + Overall vs standard tracker), `ManualMarkPopover`, `StatusPresetManagerModal`, `DailyInspectorPage`, live smoke test, RSS check (`<= 500 MiB`), docs sync | Manual marks work with zero trackers; custom status labels preserved; full smoke flow passes; zero unresolved high-severity findings before merge/tag | All `pytest`, `Vitest`, `ruff`, `mypy --strict`, `eslint`, `prettier`, `tsc --noEmit`, `vite build` green |

---

## 7. Verification Matrix, Risks & Resolved Decisions

### 7.1 Mandatory Test Scenarios
- **Migration safety:** `0001` untouched; `0002a` (`1` table) + `0002b` (`10` tables) round-trip cleanly (`0001 -> 0002a -> 0002b -> 0001 -> head`) with `PRAGMA foreign_keys = ON` and match `25` canonical schema tables (`11` M2).
- **Email password recovery (`test_password_reset.py`, `ForgotPasswordFlow.test.tsx` — *Approved `ARD-13`*):** Only SHA-256 hash stored; `30`-min TTL default; `EMAIL_RECOVERY_ENABLED=false` returns `503` pre-DB and shows CLI fallback; enabled mode returns uniform `202` for unknown, inactive, existing, and Resend-failure cases; delivery failure revokes token (`delivery_failed`); concurrent replay allows only one reset; expired/used/revoked tokens return uniform `400`; successful reset revokes all active `auth_sessions` (refresh cookie + access JWT fail with `401`); reset URL ignores request `Host`/`Origin`; `RESEND_API_KEY` & raw tokens absent from logs/errors; `?token=` stripped on mount.
- **Tenant & IDOR isolation:** User B gets `404` when linking User A's `workspace_id`, `category_id`, `parent_category_id`, `tracker_id`, `preset_id`, or `dashboard_widgets.config_json` target.
- **All 10 field types & payload hardening:** Valid + invalid boundaries (exact `Decimal`), rejects 21st active field, 51st checklist item, 31st option, `>4,000` chars text, `>32 KiB` `values_json`, unknown keys, invalid hex colors, non-whitelisted icons, reserved workspace slugs (incl. `forgot-password`, `reset-password`).
- **Tracker deletion & unrestricted creation (`test_tracker_deletion_and_lifecycle.py` — *Approved `ARD-14`, `Q4`, `Q5`, `Q8`*):** Standalone tracker creates cleanly with `workspace_id=NULL`; inline workspace/category creation works; duplicate `single_daily` `POST` upserts and returns `200 OK`; `DELETE /trackers/{id}` cascades fields/entries/summaries/per-tracker marks, removes targeting widgets, and preserves immutable `tracker_score_snapshots` (`SET NULL` + `tracker_name_snapshot`); `DELETE /categories/{id}` nulls child references safely; `DELETE /workspaces/{id}` rejects non-empty (`409 WORKSPACE_NOT_EMPTY`, no force delete) and deletes cleanly when empty; `status_label_snapshot` preserves custom calendar labels after `status_config_json` edits.
- **Rating Engine (`test_rating_engine.py`):** Worked Screen Time example (`0–60=10`, `61–120=8`, `121–180=6`, `181–240=3`, `>240=0`), custom rating scales (`0–5`, `0–100`) normalized cleanly to `0–10`, rejects overlapping/inverted/contradictory/gapped brackets (`422`), missing/unlogged/exempt yields `NULL` (never `0`), explanation trace verified, works with `scoring_enabled=false`.
- **Manual Calendar Marks & Presets (`test_calendar_marks_and_presets.py`):** Overall mark works with zero trackers, custom labels/colors/notes persist, historical label/color snapshots survive preset edit/archive, clearing a mark returns date to `unlogged`, `unlogged` never treated as `missed`, deterministic custom-status precedence & rebuild parity across entries + marks + ratings.
- **Private Trackers Isolation (`test_private_trackers_isolation.py`):** Excluded from default `GET /trackers`, excluded from Overall Calendar, rejected by Dashboard widgets (`422`), accessible on separate per-tracker calendar by owner only, `scoring_enabled=false` on creation, `notes`/`values_json`/`target_config_json`/`target_snapshot_json`/`condition_label`/names absent from logs & `422`/`500` error envelopes, `hide_private_mode=true` hides UI entrypoints.
- **Settings UX (`SettingsPage.test.tsx`):** Sticky bottom Save/Discard bar visible on edit, `Unsaved changes` indicator, `Discard Changes` resets draft, inline validation catches invalid `hard_cap`/`HH:MM`/`Decimal`, `PATCH /api/v1/settings` persists across reload (incl. legacy `targets_json`), `409 VERSION_CONFLICT` recovery works.
- **Navigation & Onboarding (`WorkspacesAndNav.test.tsx`, `AddTrackerModal.test.tsx`, `CalendarPage.test.tsx`):** Legacy M1 routes redirect cleanly, Add Tracker vs Create Workspace are distinct flows, remaining placeholder pages (`Analytics`, `Telemetry`) remain explicitly labelled upcoming.
- **Offline/Android readiness:** Submitting the same `client_entry_id` twice returns the existing entry without creating duplicates.
- **Multi-entry tracking, universal modes & reusable aggregation (`test_multi_entry_and_aggregation.py`, `TrackerAggregation.test.tsx` — *Approved `ARD-15`, `Q10`–`Q12`*):** Both universal tracking modes (`manual_input` & `yes_no`) work identically across custom & starter trackers with zero hardcoded domain thresholds; `yes_no` covers both **`simple_binary`** (`target_config_json=NULL` or `{"kind":"simple_binary"}`, forbids `operator`/`target_value`/`unit` w/ `422 INVALID_TARGET_CONFIG`, rejects `observed_value` w/ `422 OBSERVED_VALUE_UNSUPPORTED`) and **`threshold_condition`** (6 operators `lt`/`lte`/`gt`/`gte`/`eq`/`neq`, exact `Decimal`, unit; zero `eval()`; strict XOR rule rejects both `achieved` & `observed_value` w/ `422 AMBIGUOUS_TARGET_INPUT`; reserved keys rejected w/ `422 RESERVED_FIELD_KEY`); storage split verified (`observed_value` & `evaluation_source` in `values_json`; frozen target config/metadata ONLY in `target_snapshot_json`; `primary_boolean_value` canonical; editing `observed_value` re-evaluates strictly against frozen `target_snapshot_json`, not newer edited `target_config_json`); locks `tracking_mode` once entries exist (`409 TRACKING_MODE_LOCKED`); `multi_entry` `yes_no` preserves every row and resolves conflicting answers (`A>0 & F>0`) deterministically to default `partial` (`mixed_achieved`, `completion_ratio = A/N`, plus optional `all_achieved`/`any_achieved`/`latest`); `ARD-09` rejects numeric-only rating rules on `yes_no` (`422 INCOMPATIBLE_RATING_RULE`) and computes proportional exact `Decimal` rating on mixed days; `ARD-10` manual marks set `status_source='manual_mark'` without mutating entries; `yes_no` supports `count`/`latest`/`achieved_count`/`not_achieved_count`/`achievement_rate` (rejecting `sum`/`avg`/`min`/`max` w/ `422` and NOT silently aggregating `values_json.observed_value`); `manual_input` optional `reference_target` keeps `auto_evaluate_status: false`; Expense, Nutrition, Study, and Water run strictly as configurable templates with zero hardcoded domain tables/modules; `SUM`/`AVG`/`MIN`/`MAX`/`COUNT`/`latest` use **exact `Decimal` arithmetic (`ROUND_HALF_UP`, zero `float` drift e.g. `0.10 + 0.20 == "0.30"`)**; unit validation rejects mismatched units/currencies and `422 INCOMPATIBLE_AGGREGATION_MODE` rejects `sum`/`avg`/`min`/`max` on non-numeric field types; `group_by_field_key` handles `select`/`boolean`/`rating`/`text` (`is_disjoint_partition: true`, `share_pct` = `100%`), `multi_select` (`is_disjoint_partition: false`, `share_pct: null`, explicit `overlap_notice`), and `uncategorized` (`null`); `daily`/`weekly` (`week_start_day`)/`monthly`/`custom` (`<= 400d`) return deterministic ascending periods/groups strictly by persisted `record_date` (no travel drift); omitted `record_date` derives via `ZoneInfo(user_settings.timezone)` and naive datetimes return `422`; `PATCH` preserves timestamps and dual-recomputes old + new dates when `record_date` changes; deleting final entry resets `entry_count`/`aggregated_value`/`field_aggregates_json`/`computed_rating` while preserving marks/exemptions; empty buckets return `has_entries: false`, `entry_count: 0`, `count: 0`, `sum/avg/min/max: null`, while explicit `0.00` (or `achieved: false`) stays a valid logged entry (`Q12`); forward-only config changes (`unit`, `currency_code`, `aggregation_mode`, `target_config_json`, etc.) preserve `unit_snapshot` and never silently reinterpret historical entries; `multi_entry → single_daily` returns `409 ENTRY_MODE_CONFLICT` whenever any date has `> 1` entry without deleting/merging history (`Q10`); cross-user `404` & `ARD-11` private tracker authorization enforced; works identically with `scoring_enabled=false` and `rating_enabled=false`.

### 7.2 M2 Risks & Mitigations
| Risk | Mitigation |
| :--- | :--- |
| SQLite partial unique index reflection quirks in `render_as_batch=True` | Verify `0002a` + `0002b` explicitly via `upgrade -> downgrade -> upgrade` on temp SQLite DB with `PRAGMA foreign_keys = ON` |
| `values_json` / rating precision loss via JS `Number` | Backend stores & returns `Decimal` strings; frontend submits exact decimal strings |
| Ambiguous `range_tiers` boundaries or silent `0` ratings | Strict validator (`RATING_RULE_OVERLAP` / `RATING_RULE_GAP`), live preview, `NULL` for unlogged/missing |
| Private tracker metadata/notes or reset tokens leaking via logs/errors | Scrub `notes`/`values_json`/private tracker titles/`RESEND_API_KEY`/reset tokens in `core/logging.py` & `core/errors.py` + automated tests |
| Resend outage or unconfigured host breaking login/recovery or leaking emails (`R-17`) | Default `EMAIL_RECOVERY_ENABLED=false`, `503` pre-DB when disabled, uniform `202` on outage when enabled, `delivery_failed` token revocation, offline CLI fallback documented |
| Accidental permanent deletion of custom trackers/workspaces (`R-18`) | Default UI to reversible **Archive**, explicit confirmation modal w/ entry count on `DELETE /trackers/{id}`, `409 WORKSPACE_NOT_EMPTY` on non-empty workspace delete, preserve `tracker_score_snapshots` |
| Rebuild latency on large multi-year histories | Cap single-request rebuild window to `400` days; batch-load entries/marks/flags (zero N+1) |

### 7.3 Resolved Decisions (`Q1`–`Q12`, Approved 2026-12-21)

| ID | Topic | Approved Decision |
| :---: | :--- | :--- |
| **Q1** | `ARD-09`–`ARD-14` approvals | Recorded individually as **Approved (2026-12-21)** with rationale & consequences in [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) and [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md). |
| **Q2** | Resend REST transport | Promote **`httpx`** from dev-only to runtime dependency (`backend/pyproject.toml`). Zero new third-party SDK. |
| **Q3** | Password-reset token TTL | **`30` minutes** default (configurable `10..60` via `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`). |
| **Q4** | Standalone trackers | Allow **`trackers.workspace_id = NULL`** (`ON DELETE SET NULL`). `tracker_categories.workspace_id` stays `NOT NULL CASCADE`. |
| **Q5** | Non-empty workspace deletion | Keep **`409 WORKSPACE_NOT_EMPTY`**. **No force deletion.** |
| **Q6** | Yearly Heatmap & Weekly Matrix | Keep 52–53w **Yearly GitHub Heatmap** and **Weekly 7-Day Matrix** in **M3**. |
| **Q7** | Ordinary private trackers (`ARD-11`) | Use **session authentication, `hide_private_mode`, and strict backend authorization**. Do **not** describe as encryption or a separate security boundary. |
| **Q8** | `single_daily` duplicate `POST` | Perform **upsert** returning **`200 OK`**. |
| **Q9** | `gocryptfs` evaluation timing (`ARD-07`) | Evaluate **independently** without blocking M1 sign-off or M2 planning (Private Vault remains gated until approved). |
| **Q10** | `entry_mode` transitions (`ARD-15`) | Approve `single_daily → multi_entry` forward-only. Reject **`multi_entry → single_daily`** with **`409 ENTRY_MODE_CONFLICT`** whenever any date contains `> 1` entry. Never auto-delete, merge, or overwrite historical entries. |
| **Q11** | `group_by_field_key` behavior (`ARD-15`) | Allow single-valued fields as disjoint partitions (`is_disjoint_partition: true`, `share_pct` sums to `100.00%`) **and** `multi_select` tag attribution as non-disjoint partitions (**`is_disjoint_partition: false`, `share_pct: null`**) with explicit API `overlap_notice` & UI warning that overlapping group totals must not be added together. |
| **Q12** | Empty periods vs explicit zero (`ARD-15`) | Empty/unlogged periods return **`has_entries: false`, `entry_count: 0`, `count: 0`, `sum/avg/min/max: null`**. An explicitly entered numerical zero remains a valid logged entry (`has_entries: true`, `entry_count: 1`, `count: 1`, `sum: "0.00"`) and is never confused with missing data. |

### 7.4 M2 Implementation-Readiness Checklist

- [x] `ARD-01`–`ARD-15` individually approved and recorded across all 10 root docs.
- [x] `Q1`–`Q12` resolved and propagated with zero contradictory wording.
- [x] 22/23/24/25 table-count matrix reconciled (`25` active approved canonical tables; `11` M2 tables across `0002a` + `0002b`; `ARD-15` adds `0` new tables).
- [x] Migration ordering unambiguous (`0001` → `0002a` → `0002b` → `0003` → `0004` → `0005` + independent gated `000x_private_vault`).
- [x] `DATABASE.md` FK integrity verified (`tracker_categories.workspace_id` is `NOT NULL CASCADE`; `trackers.workspace_id` is nullable `SET NULL`).
- [x] Password recovery optional & disabled by default (`EMAIL_RECOVERY_ENABLED=false`), preserving offline M1 CLI (`recover_account.py`).
- [x] Archive is default lifecycle operation; permanent deletion requires explicit confirmation; no workspace force deletion.
- [x] Historical score snapshots remain immutable (`ON DELETE SET NULL` + `tracker_name_snapshot`).
- [x] `ARD-11` ordinary private trackers accurately documented (session auth + `hide_private_mode` + backend authz — not encryption or separate security boundary).
- [x] `ARD-15` implementation requirements, Universal Tracking Modes (`simple_binary` vs `threshold_condition` under `yes_no`, nullable `target_config_json`, XOR rule, storage split w/ `observed_value` & `evaluation_source` in `values_json` and frozen target metadata only in `target_snapshot_json`, `multi_entry` `yes_no` `partial` conflict rollup, `ARD-09` `422 INCOMPATIBLE_RATING_RULE`, `ARD-11` `condition_label` redaction) recorded (`0` new tables / `0` additional columns beyond 4 justified in `0002b`).
- [ ] **Pending User Action:** Review exact documentation diff & give separate approval before committing on `docs/m2-architecture-planning`.
- [ ] **Pending `ARD-08` Gate:** Complete M1 manual browser verification, resolve any issues, verify working tree/branch history, and sign off M1 readiness report before merging M1 or starting M2 code.
- [ ] **Decoupled Gate (`ARD-07` / `Q9`):** Conduct independent `gocryptfs` evaluation before starting Private Vault (`000x_private_vault`).
