# PRODUCT_ARCHITECTURE_REVISION.md — SANKALPA Platform Architecture Revision (Approved)

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Status:** **Approved (`ARD-01`–`ARD-15`, 2026-12-21) · Pre-Implementation Only (Awaiting `ARD-08` M1 Gate & Explicit Start Approval)**  
> **Scope:** Design & Documentation Only (Pre-M2 Architecture Revision + M1 Product UX Gap Audit + M2 New Requirements Planning; zero application code, model, migration, or dependency changes made)  
> **Preserved Checkpoints:** `M0` at `af0b0e8` (tag `m0-complete` on `master`); `M1` on `milestone/m1-foundation` (branch ancestor `3f9f262` adds local-only emergency account recovery CLI; branch head includes post-planning M1 docs/favicon commits — *NOT yet merged or tagged `m1-complete` per modified `ARD-08`*)  
> **Target Hardware:** Ubuntu Linux laptop (`Intel i5-1334U`, ~14 GiB usable RAM), SQLite 3 (WAL) → PostgreSQL 16+  
> **Date:** 2026-12-21  
> **Related Canonical Docs:** [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) · [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) · [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md) · [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md)

---

## 1. Executive Summary & Revised Product Direction

### 1.1 The Pivot
In the M0/M1 baseline, SANKALPA was designed around **ten fixed domain modules** (`M01`–`M10`) with bespoke relational tables (`study_sessions`, `meals`, `workouts`, `expenses`, `habits`, `goals`, etc.) and a single fixed `10 × 10 = 100` scoring formula (`v1.0.0`). While disciplined and clean, that model forces every user into the same predefined categories and makes adding, removing, or reshaping personal tracking workflows require backend migrations and UI releases.

This revision transforms SANKALPA into a **user-configurable Personal Discipline & Performance Intelligence Platform**:

- Users decide **what** they track (Custom Tracker Builder + optional Starter Templates).
- Users decide **how** they organize it (User-Created Workspaces, Categories, optional 1-level Subcategories, Dashboard Widgets).
- Users decide **how** it looks and summarizes over time (First-Class Calendar & GitHub-style Activity Heatmaps with customizable statuses and colors).
- Users decide **whether and how** it contributes to scoring (Opt-in Configurable Scoring `v2.0.0`, completely decoupled from activity tracking).
- The original ten SANKALPA categories become **optional 1-click Starter Templates**, never mandatory features or hardcoded tables.

### 1.2 Preserved Non-Negotiable Principles
1. **Local-First & Offline-Capable:** SQLite WAL on the user's laptop by default, with full PWA offline support planned in M7.
2. **Privacy-First Vault Isolation:** Encrypted `private_vault_entries` remains structurally isolated with **zero** foreign keys to trackers, workspaces, calendar summaries, dashboard widgets, search, or exports.
3. **Honest Data (`Missing ≠ Failure`):** Unlogged, unscheduled, and exempt days render as calm neutral states and are never silently penalized as `0` or red failures.
4. **Ultra-Fast Entry (`< 10s`):** Keyboard-first `Cmd/Ctrl + K` quick-log palette and compact one-tap controls remain central.
5. **Versioned, Immutable Scoring:** Exact `Decimal` math, preserved formula history (`v1.0.0` untouched alongside `v2.0.0`), and frozen daily input snapshots.
6. **Lightweight Modular Monolith:** Single FastAPI + SQLite + React/Vite/Tailwind v4 stack fitting within `~250–500 MiB` RAM on `Intel i5-1334U` — no microservices, Redis, Celery, or LLM frameworks.

### 1.3 Disciplined Scope Boundary: v1.0 vs. Deferred (v1.1+)

| Capability Area | Included in Revised **v1.0** | Explicitly Deferred to **v1.1+** |
| :--- | :--- | :--- |
| **Tracker Builder** | Custom name, description, icon, color, schedule, entry mode (`single_daily` / `multi_entry`), edit/archive/restore, notes, history | Tracker branching/versioned schema migrations UI, collaborative shared trackers |
| **Field Types** | 10 core typed fields: `boolean`, `number`, `duration`, `rating`, `checklist`, `text`, `select`, `multi_select`, `currency`, `time_of_day` | File/image attachments, rich-text/Markdown block editor per field, GPS/location fields, barcode lookups |
| **Workspaces & Hierarchy** | User-created Workspaces, Categories, optional **1-level** Subcategories | Arbitrary-depth nested folder trees, cross-workspace relational joins/rollups |
| **Dashboard Customization** | Add, remove, pin, reorder (`sort_order`), and size presets (`sm` / `md` / `lg`) on responsive bento grid | Freeform pixel-exact drag-and-drop canvas, multi-page custom dashboard tabs |
| **Templates** | 10 optional SANKALPA Starter Templates + user-saved reusable templates ("Save as Template") | Public/community template marketplace, template URL imports |
| **Calendar & Heatmaps** | 52–53 week GitHub-style yearly heatmap, Monthly, Weekly matrix, Daily inspector; per-tracker & overall calendars; custom statuses & colors | Recurring calendar time-blocking / ICS two-way Google Calendar sync |
| **Scoring Engine** | Declarative per-field-type scoring rules (`v2.0.0`), opt-in per tracker, editable weights & targets, immutable snapshots, anti-double-counting guardrails | User-written custom formula scripting / expression DSL, ML anomaly detection |
| **Android & Sync** | `UsageStatsManager` telemetry connector (M6) feeding Digital Discipline starter template via Tailscale HTTPS (`OD-03`) | Health Connect wearables, Linux desktop window-title collector, Play Store release |
| **UI Theme** | Dark-only Obsidian Minimal (`OD-09`), tokenized CSS custom properties | Light theme toggle (tokens already prepared) |

---

## 2. Revised Product Requirements & User Stories

### 2.1 Capability Pillars

1. **Custom Tracker Builder (`/trackers`):** Create, edit, archive, and restore trackers with custom name, description, whitelisted icon/color token, workspace & category placement, 1–20 typed fields, entry mode (`single_daily` or `multi_entry`), target/schedule rules, customizable completion statuses & colors, optional notes, full record history, and an explicit `scoring_enabled` toggle.
2. **Custom Modules & Workspaces (`/w/:slug`):** Create distinct user-owned modules/workspaces (e.g., *Exam Prep*, *Health*, *Personal Finance*, *Creative Writing*), organize trackers inside categories and optional 1-level subcategories, create reusable custom templates, and curate the Home Dashboard (`/`) with add/remove/pin/reorder/size-preset widgets. Core System Modules remain clearly separated from User-Created Workspaces.
3. **Calendar & Activity Intelligence (`/calendar`, `/daily/:date`):** GitHub-style yearly heatmap (52–53 weeks), Monthly calendar grid, Weekly tracker × 7-day matrix, and clickable Daily Inspector showing all records logged on any date. Supports both individual per-tracker calendars and an Overall Activity Calendar with user-configurable statuses/colors (`complete` / green, `partial` / amber, `missed` / red, `neutral` / slate, `unlogged` / subtle empty slate) and historical summaries. Missing data is never treated as failure.
4. **Configurable Scoring (`v2.0.0`):** Opt-in per tracker with configurable weight, target, and declarative rule matched to the tracker's field type. Activity tracking (`show_in_calendar`) works independently of scoring (`scoring_enabled`). Formula versions and historical score snapshots remain immutable. Built-in guardrails prevent double-counting.
5. **Optional Starter Templates:** All 10 original SANKALPA domains ship as pre-built, one-click optional templates users can enable, customize, rename, or ignore entirely.
6. **Preserved Core Platform Pillars:** Existing M1 auth/session security (`Argon2id`, `auth_sessions`, `SEC-M1`/`SEC-L1`–`SEC-L4`, Web Locks cross-tab refresh), strictly isolated AES-256-GCM Private Vault (gated on `gocryptfs`/storage evaluation per `R-06`), M6 Android `UsageStatsManager` telemetry connector, M7 PWA offline outbox, and verified `sqlite3.Connection.backup()` exports.

### 2.2 User Stories (`US-P1`–`US-P12`)

| ID | User Story | Acceptance Criteria |
| :--- | :--- | :--- |
| **US-P1** | As a user, I can start with a blank workspace **or** pick only the starter templates I care about (e.g., Study, Sleep, Finance). | Fresh install creates zero mandatory domain trackers; instantiating a starter template creates an editable user tracker and category/workspace. |
| **US-P2** | As a user, I can build a custom tracker (e.g., *Guitar Practice* with `duration` + `checklist` + `notes`) without touching code. | Tracker saves with typed field validation, appears in its workspace, logs entries immediately, and survives reloads. |
| **US-P3** | As a user, I can archive a tracker or remove a field without losing historical data. | Archiving hides the tracker from active lists while retaining all entries, calendar history, and past score snapshots; restoring brings it back intact. |
| **US-P4** | As a user, I can organize trackers into my own Workspaces, Categories, and optional Subcategories. | Workspaces appear dynamically under *My Workspaces* (`/w/:slug`), visually distinct from Core System routes. |
| **US-P5** | As a user, I can customize my Home Dashboard by adding, removing, pinning, reordering, and resizing widgets. | Widget configuration persists in SQLite (`dashboard_widgets`) and restores cleanly across reloads and devices. |
| **US-P6** | As a user, I can turn any custom tracker into a reusable template and instantiate copies later. | "Save as Template" creates a `user_custom` template with all fields, schedule, status colors, and scoring defaults (excluding personal entries). |
| **US-P7** | As a user, I can inspect a GitHub-style yearly heatmap for an individual tracker or my overall activity. | Yearly view renders 52–53 weeks in `< 150ms` locally from `tracker_daily_summaries` with accessible text labels and tooltips. |
| **US-P8** | As a user, I can switch seamlessly between Yearly, Monthly, Weekly, and Daily views and click any date to inspect/edit records. | Clicking any date opens `/daily/:date` (or drawer) displaying logged entries, notes, day flags (rest/sick/travel), and quick-add controls. |
| **US-P9** | As a user, I can define custom status labels and colors (e.g., Green = *Hit Target*, Amber = *Light Session*, Slate = *Rest*, Red = *Explicit Miss*). | Unlogged days default to neutral `unlogged` slate and are never counted as `missed`/red failures unless explicitly marked. |
| **US-P10** | As a user, I can track a hobby or journal purely for activity history **without** affecting my Daily Performance Score. | Trackers with `scoring_enabled = false` appear in calendars/trends/streaks and contribute `0` weight to `daily_scores`. |
| **US-P11** | As a user, I can opt specific trackers into scoring, set weights and targets, and know changing them won't rewrite my past. | Updating targets/weights changes forward calculations only; past `daily_scores` and `tracker_score_snapshots` retain frozen config/inputs. |
| **US-P12** | As a user, I can log any active tracker in under 10 seconds via `Cmd/Ctrl + K` without ever exposing Private Vault entries. | Dynamic Command Palette indexes active non-vault trackers only and submits typed entries in `<= 3` interactions. |

---

## 3. Revised Module Architecture (Core System vs. User-Created Workspaces)

### 3.1 Boundary Separation

| Layer | Module | Route(s) | Ownership & Responsibility |
| :--- | :--- | :--- | :--- |
| **Core System** | `auth` | `/login`, `/setup` | Preserved M1 identity, Argon2id, HS256 JWT + persistent `auth_sessions` |
| **Core System** | `dashboard` | `/` | Customizable widget layout engine and read-only daily overview aggregator |
| **Core System** | `trackers` | `/trackers`, `/trackers/:id` | Tracker Studio (builder), dynamic field validation, entries CRUD, archive/restore |
| **Core System** | `workspaces` | `/w/:slug` | User-created module container, categories, and 1-level subcategories |
| **Core System** | `templates` | `/trackers?tab=templates` | 10 system starter templates + user-created reusable templates & instantiation |
| **Core System** | `calendar` | `/calendar`, `/daily/:date` | Materialized `tracker_daily_summaries`, yearly/month/week/day views, day flags |
| **Core System** | `scoring` | `/daily/:date` | Versioned scoring engine (`v1.0.0` archived + `v2.0.0` configurable), snapshots |
| **Core System** | `reflections` | `/daily/:date` | Lightweight daily/weekly/monthly reflections & honesty check (optional) |
| **Core System** | `analytics` | `/analytics` | Cross-tracker trends, period comparisons, Pearson `r` (`n >= 14`), XP/streaks |
| **Core System** | `vault` *(isolated)* | `/vault` *(hidden if private mode)* | AES-256-GCM Private Vault (deferred pending `gocryptfs` check per `R-06`); zero links to trackers/calendar |
| **Core System** | `telemetry` *(M6+)* | `/telemetry` | Android `UsageStatsManager` sync (`tracked_apps`, `app_usage`, `sync_devices`, `sync_batches`) feeding opt-in tracker |
| **Core System** | `settings` | `/settings` | Profile, timezone, scoring policy, privacy/vault controls, backups, full export |
| **User-Created** | *Workspaces* | `/w/:slug` | Arbitrary user-defined collections (e.g., *Academics*, *Fitness*, *Side Projects*, *Finance*) containing user categories and trackers |

### 3.2 Revised Backend Modular Monolith Diagram

```mermaid
flowchart TD
    API["FastAPI REST Layer (/api/v1/*)"]

    subgraph CoreInfra["Core Infrastructure (Preserved from M1)"]
        Auth["auth\n(Argon2id, JWT, auth_sessions)"]
        Settings["settings\n(user_settings, policy, tz)"]
        Crypto["crypto (M2+)\n(AES-256-GCM for Vault)"]
        DBLayer["SQLAlchemy 2.0\n(SQLite WAL / PostgreSQL 16+)"]
    end

    subgraph PlatformModules["Core Platform Modules"]
        WS["workspaces\n(Workspaces & Categories)"]
        Trk["trackers\n(Builder, Field Validator, Entries)"]
        Tpl["templates\n(10 Starters + User Templates)"]
        Cal["calendar\n(Daily Rollups, Heatmaps, Day Flags)"]
        Scr["scoring\n(Formula v1.0.0 + v2.0.0)"]
        Ref["reflections\n(Daily/Period Notes)"]
        Ana["analytics\n(Trends, Pearson r, XP/Streaks)"]
        Dash["dashboard\n(Widget Grid & Today Summary)"]
        Vault["vault (STRICTLY ISOLATED)"]
        Sync["telemetry / sync (M6+)\n(Android UsageStats Connector)"]
    end

    DB[("SQLite WAL (MVP)\nPostgreSQL 16+ (Future)")]

    API --> Auth
    API --> PlatformModules
    Tpl --> WS
    Tpl --> Trk
    Trk --> WS
    Trk --> Cal
    Sync --> Trk
    Dash --> Cal
    Dash --> Scr
    Dash --> Trk
    Scr --> Cal
    Scr --> Trk
    Scr --> Ref
    Ana --> Cal
    Ana --> Scr
    Vault --> Crypto
    PlatformModules --> DBLayer
    CoreInfra --> DBLayer
    DBLayer --> DB
```

> **Boundary Rule:** Cross-module reads go through each module's public `service.py` interface only. `vault` has zero imports from or into `trackers`, `workspaces`, `calendar`, `dashboard`, `templates`, or `analytics`. The only permitted bridge to `scoring` remains the existing explicit opt-in (`OFF` by default, `OD-07`) anonymized boolean signal.

### 3.3 Hardware Resource Budget (`Intel i5-1334U`, ~14 GiB RAM)
- Adding materialized `tracker_daily_summaries` keeps yearly heatmap reads (365 rows × active trackers) under **5 ms** in SQLite WAL with zero runtime JSON parsing.
- Expected steady-state RAM stays **`~130–250 MiB` backend + static PWA** (well under the `<= 500 MiB` budget; M1 measured `125.9 MiB` RSS).

---

## 4. Storage Strategy Evaluation & Custom Tracker Data Model

### 4.1 Trade-off Evaluation: Pure JSON vs. Pure Relational EAV vs. Hybrid

| Evaluation Criterion | Option A: Pure JSON (`schema_json` + `values_json`) | Option B: Pure Relational EAV (`fields` + `field_values` rows) | Option C: **Hybrid Relational Core + Typed JSON Payload + Daily Rollup (Recommended)** |
| :--- | :--- | :--- | :--- |
| **Schema Flexibility** | Very high — single table, zero field joins | High — each field is a row, supports field-level FK constraints | **High** — `tracker_fields` rows govern validation, lifecycle, and immutable `field_key`s |
| **365-Day Heatmap & Calendar Query Speed** | Slow — requires scanning & parsing `values_json` across thousands of entries | Medium/Slow — heavy multi-join pivots across `field_values` | **Very Fast** — O(1) indexed range scan on `tracker_daily_summaries` (no JSON parsing) |
| **Pearson `r` & Numeric Trend Analytics** | Fragile — dialect-specific SQL JSON extraction differs between SQLite & PostgreSQL | Verbose — self-joins per metric, painful NULL/type handling | **Clean & Portable** — `primary_numeric_value` (`Numeric(14,4)`) + `tracker_daily_summaries.aggregated_value` index directly in SQLite & PG |
| **Non-Destructive Field Evolution** | Easy to drift — renaming/deleting keys orphans old JSON unless manually tracked | Clean FK lineage, hard to reconstruct atomic multi-field entries | **Clean** — soft-archiving `tracker_fields.is_archived` hides field in UI while keeping historical `values_json` intact & readable |
| **Write Atomicity & Offline Sync** | Simple — 1 row per entry | Complex — 1 entry requires N row inserts/updates and partial-write conflict risks | **Simple & Atomic** — 1 `tracker_entries` row per log + transactional upsert of 1 `tracker_daily_summaries` row |
| **Exact `Decimal` Fidelity** | Requires JSON string encoding convention | Multiple nullable typed columns (`val_num`, `val_bool`, `val_text`, `val_date`) | **Preserved** — `primary_numeric_value`/`aggregated_value` use `Numeric(14,4)`; `number`/`currency` inside `values_json` serialize as exact decimal strings |
| **SQLite WAL & PG 16+ Portability** | Good, except SQL JSON path operators diverge | Good, verbose queries | **Excellent** — standard SQLAlchemy 2.0 `Uuid`, `Numeric`, `Date`, `UTCDateTime`, `JSON` with zero dialect-specific SQL |
| **Implementation Complexity** | Lowest upfront, highest maintenance debt later | High query/ORM complexity for solo developer | **Low–Moderate** — small cohesive table set, trivial to test and maintain |

**Architectural Decision (Approved — `ARD-01`):** Adopt **Option C — Hybrid Relational Core + Typed JSON Entry Payload + Materialized Daily Rollup**. It eliminates the heatmap/analytics weaknesses of pure JSON, avoids the join/sync pain of pure EAV, guarantees atomic entry writes, and stays 100% portable between SQLite 3 WAL and PostgreSQL 16+.

---

### 4.2 Entity-Relationship Diagram (Revised Core + Platform Tables)

```mermaid
erDiagram
    users ||--|| user_settings : configures
    users ||--o{ auth_sessions : authenticates
    auth_sessions ||--o| auth_sessions : rotates_to
    users ||--o{ daily_records : anchors_day
    users ||--o{ workspaces : owns
    workspaces ||--o{ tracker_categories : organizes
    tracker_categories ||--o{ tracker_categories : subcategories
    workspaces ||--o{ trackers : groups
    tracker_categories ||--o{ trackers : classifies
    users ||--o{ trackers : defines
    trackers ||--o{ tracker_fields : defines_schema
    trackers ||--o{ tracker_entries : records
    trackers ||--o{ tracker_daily_summaries : summarizes
    users ||--o{ tracker_templates : saves
    users ||--o{ dashboard_widgets : arranges
    users ||--o{ daily_scores : earns
    scoring_formula_versions ||--o{ daily_scores : calculates
    daily_scores ||--|{ tracker_score_snapshots : breaks_down
    trackers ||--o{ tracker_score_snapshots : scored_in
    users ||--o{ reflections : writes
    users ||--o{ private_vault_entries : isolates
    users ||--o{ sync_devices : pairs
    users ||--o{ sync_batches : uploads
    users ||--o{ tracked_apps : classifies
    tracked_apps ||--o{ app_usage : logs_usage
    sync_devices ||--o{ app_usage : reports
    sync_devices ||--o{ sync_batches : submits
    users ||--o{ gamification_events : unlocks
```

> **Structural Isolation Guarantee:** `private_vault_entries` connects **only** to `users.id` — zero foreign keys to `workspaces`, `trackers`, `tracker_entries`, `tracker_daily_summaries`, `dashboard_widgets`, `daily_scores`, or `reflections`.

---

### 4.3 Platform Table Specifications

All tables use SQLAlchemy 2.0 portable types (`Uuid`, `UTCDateTime`, `Date`, `Numeric(p, s)`, `JSON`, `Boolean`, `Integer`, `String`), enforce `user_id NOT NULL FK -> users.id ON DELETE CASCADE` (except global `system_starter` rows in `tracker_templates` and `scoring_formula_versions`), and include `version` (`Integer DEFAULT 1`) for optimistic concurrency.

#### 1. `workspaces` *(User-Created Modules)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `slug` | `String(80)` | `NN` | URL-safe slug for `/w/:slug` |
| `name` | `String(80)` | `NN` | e.g., `Academics`, `Health`, `Finance` |
| `description` | `String(280)` | nullable | Optional short summary |
| `icon` | `String(40)` | `NN DEFAULT 'folder'` | Whitelisted Lucide icon key |
| `color_token` | `String(24)` | `NN DEFAULT 'indigo'` | Whitelisted semantic token or validated hex |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Sidebar display ordering |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive preserves child history |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `UQ (user_id, slug)` · **Index:** `idx_workspaces_user_order (user_id, is_archived, sort_order)`

#### 2. `tracker_categories` *(Categories + Max 1-Level Subcategories)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `workspace_id` | `Uuid` | `FK → workspaces.id CASCADE`, `NN` | Owning workspace (verified same `user_id`) |
| `parent_category_id` | `Uuid` | `FK → tracker_categories.id SET NULL`, nullable | Optional 1-level parent (service rejects depth > 1 and cycles) |
| `name` | `String(80)` | `NN` | Category or subcategory label |
| `icon` | `String(40)` | `NN DEFAULT 'tag'` | Whitelisted Lucide icon key |
| `color_token` | `String(24)` | `NN DEFAULT 'slate'` | Whitelisted token or hex |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Display order |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Index:** `idx_tracker_categories_ws (user_id, workspace_id, parent_category_id, sort_order)`

#### 3. `trackers` *(Custom Tracker Definitions)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `workspace_id` | `Uuid` | `FK → workspaces.id CASCADE`, `NN` | Owning workspace |
| `category_id` | `Uuid` | `FK → tracker_categories.id SET NULL`, nullable | Optional category/subcategory |
| `template_key` | `String(64)` | nullable | Provenance if instantiated from a template (e.g., `starter.study_productivity`) |
| `name` | `String(100)` | `NN` | Display name |
| `description` | `String(400)` | nullable | Optional purpose/instructions |
| `icon` | `String(40)` | `NN DEFAULT 'activity'` | Whitelisted Lucide icon key |
| `color_token` | `String(24)` | `NN DEFAULT 'indigo'` | Tracker accent token/hex |
| `entry_mode` | `String(20)` | `NN`, `CK IN ('single_daily','multi_entry')` | 1 record/day vs. multiple timestamped entries/day (e.g., meals, expenses, study sessions) |
| `schedule_json` | `JSON` | `NN` | e.g., `{"type": "daily"}`, `{"type": "weekdays", "days": [1,3,5]}`, `{"type": "weekly_target", "times": 4}`, `{"type": "flexible"}` |
| `status_config_json` | `JSON` | `NN` | Custom labels, colors, semantic kinds (`complete`/`partial`/`missed`/`neutral`/`unlogged`), and threshold mapping |
| `show_in_calendar` | `Boolean` | `NN DEFAULT true` | Independent of scoring |
| `scoring_enabled` | `Boolean` | `NN DEFAULT false` | Opt-in contribution to Daily Performance Score |
| `scoring_weight` | `Numeric(6, 2)` | `NN DEFAULT 10.00`, `CK >= 0` | Relative weight among active scored trackers |
| `scoring_rule_type` | `String(30)` | nullable, `CK IN ('binary','threshold_linear','cap_decay','target_band','scale_linear','checklist_ratio','composite_weighted')` | Declarative scoring rule (null when `scoring_enabled = false`) |
| `scoring_config_json` | `JSON` | nullable | Rule parameters (target, tolerance, cap, field weights) — zero hardcoded personal targets |
| `connector_key` | `String(40)` | nullable | Optional system telemetry binding (e.g., `android_app_usage` in M6+) |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Order inside workspace |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive retains history |
| `archived_at_utc` | `UTCDateTime` | nullable | Archive audit timestamp |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Indexes:** `idx_trackers_user_ws (user_id, workspace_id, is_archived, sort_order)`, `idx_trackers_user_scoring (user_id, scoring_enabled, is_archived)`

#### 4. `tracker_fields` *(Relational Field Definitions)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `tracker_id` | `Uuid` | `FK → trackers.id CASCADE`, `NN` | Owning tracker |
| `field_key` | `String(64)` | `NN` | Immutable snake_case key referenced by `values_json` |
| `label` | `String(80)` | `NN` | User-editable display label |
| `field_type` | `String(20)` | `NN`, `CK IN ('boolean','number','duration','rating','checklist','text','select','multi_select','currency','time_of_day')` | Core v1.0 field types |
| `unit` | `String(20)` | nullable | e.g., `min`, `kcal`, `g`, `ml`, `steps`, `INR` |
| `is_required` | `Boolean` | `NN DEFAULT false` | Enforced on entry validation |
| `is_primary_metric` | `Boolean` | `NN DEFAULT false` | Marks the primary field extracted into `primary_numeric_value` / rollup (max 1 active per tracker) |
| `aggregation_mode` | `String(15)` | `NN DEFAULT 'sum'`, `CK IN ('sum','avg','latest','max','min','count')` | How `multi_entry` rows roll up to daily summary |
| `default_value_json` | `JSON` | nullable | Optional prefill for <10s entry |
| `validation_json` | `JSON` | `NN` | Bounds, options, checklist items, regex-free length rules |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Form display order |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Hides field forward-only; old values stay readable |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `UQ (tracker_id, field_key)` · **Index:** `idx_tracker_fields_tracker (user_id, tracker_id, is_archived, sort_order)`

#### 5. `tracker_entries` *(Atomic Entry Records + Typed JSON Payload)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `tracker_id` | `Uuid` | `FK → trackers.id CASCADE`, `NN` | Owning tracker |
| `record_date` | `Date` | `NN` | Logical local date (`YYYY-MM-DD`) |
| `occurred_at_utc` | `UTCDateTime` | `NN` | Exact UTC event instant |
| `values_json` | `JSON` | `NN` | Validated map `{field_key: typed_value}` |
| `primary_numeric_value` | `Numeric(14, 4)` | nullable | Denormalized from `is_primary_metric` for fast SQL trends/correlations |
| `primary_boolean_value` | `Boolean` | nullable | Denormalized boolean/completion metric |
| `completion_ratio` | `Numeric(5, 4)` | nullable, `CK (0..1)` | Per-entry progress vs target (`0.0000`–`1.0000`) |
| `computed_status_key` | `String(40)` | `NN DEFAULT 'unlogged'` | Status derived from `status_config_json` |
| `status_override_key` | `String(40)` | nullable | Optional explicit user override for that entry/day |
| `notes` | `Text` | nullable | Optional note (`<= 4,000` chars) |
| `source` | `String(20)` | `NN DEFAULT 'manual'`, `CK IN ('manual','timer','telemetry','import')` | Data provenance |
| `client_entry_id` | `String(64)` | nullable | Idempotency key for PWA outbox / Android sync |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `UQ (user_id, client_entry_id)` *(SQLite/PG partial unique index `WHERE client_entry_id IS NOT NULL` so multiple manual entries without a client ID are allowed while offline/Android retries remain strictly idempotent)* · **Indexes:** `idx_tracker_entries_tracker_date (user_id, tracker_id, record_date DESC)`, `idx_tracker_entries_user_date (user_id, record_date DESC)`
- **Service Rule:** For `entry_mode == 'single_daily'`, upsert atomically per `(user_id, tracker_id, record_date)`.

#### 6. `tracker_daily_summaries` *(Materialized Calendar & Heatmap Index — Deterministically Rebuildable)*
Updated transactionally inside the same DB transaction whenever an entry is created/edited/deleted or a day exemption changes. **Rebuild Guarantee:** Every row is strictly derived from canonical records (`tracker_entries`, `trackers`, `tracker_fields`, `daily_records`) and can be dropped and deterministically rebuilt via `rebuild_daily_summary` / `rebuild_tracker_summaries` (`POST /api/v1/calendar/rebuild`).

| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `tracker_id` | `Uuid` | `FK → trackers.id CASCADE`, `NN` | Owning tracker |
| `record_date` | `Date` | `NN` | Local logical date |
| `is_scheduled` | `Boolean` | `NN` | Evaluated against tracker's `schedule_json` |
| `is_exempt` | `Boolean` | `NN DEFAULT false` | True for explicit rest/sick/travel exemption |
| `entry_count` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Number of entries that day |
| `aggregated_value` | `Numeric(14, 4)` | nullable | Rolled-up primary numeric metric |
| `target_value` | `Numeric(14, 4)` | nullable | Frozen target active at computation time |
| `completion_ratio` | `Numeric(5, 4)` | nullable, `CK (0..1)` | Normalized completion ratio |
| `status_key` | `String(40)` | `NN` | Active status key (user-customizable label) |
| `status_kind` | `String(20)` | `NN`, `CK IN ('complete','partial','missed','neutral','unlogged')` | Canonical semantic category for heatmaps/accessibility |
| `status_color_token` | `String(24)` | `NN` | Resolved color token/hex snapshot |
| `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Unique:** `UQ (user_id, tracker_id, record_date)` · **Indexes:** `idx_tds_user_date (user_id, record_date)`, `idx_tds_tracker_date (user_id, tracker_id, record_date DESC)`

#### 7. `tracker_templates` *(System Starter & User-Reusable Templates)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, nullable | `NULL` for `system_starter` global templates; non-null for `user_custom` |
| `template_key` | `String(64)` | `NN` | e.g., `starter.nutrition` or `user.guitar_practice` |
| `scope` | `String(20)` | `NN`, `CK IN ('system_starter','user_custom')` | Read-only system starters vs editable user templates |
| `name` | `String(100)` | `NN` | Template title |
| `description` | `String(400)` | nullable | What it tracks |
| `icon` | `String(40)` | `NN` | Whitelisted Lucide icon key |
| `suggested_workspace_name` | `String(80)` | nullable | Default workspace name suggested on 1-click install |
| `definition_json` | `JSON` | `NN` | Declarative tracker + fields + default status/scoring config |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** Partial unique indexes for SQLite/PG NULL safety: `uq_tracker_templates_system_key (template_key) WHERE scope = 'system_starter'` and `uq_tracker_templates_user_key (user_id, template_key) WHERE scope = 'user_custom'`.

#### 8. `dashboard_widgets` *(Customizable Home Layout)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `widget_type` | `String(30)` | `NN`, `CK IN ('score_ring','calendar_heatmap','tracker_kpi','tracker_quick_log','workspace_summary','streak_xp','daily_notes')` | Approved widget registry |
| `title_override` | `String(80)` | nullable | Optional custom card heading |
| `config_json` | `JSON` | `NN` | Referenced `tracker_id` / `workspace_id` / window (`7d`/`30d`/`year`), verified same `user_id` |
| `is_pinned` | `Boolean` | `NN DEFAULT false` | Pinned widgets render above unpinned |
| `size` | `String(10)` | `NN DEFAULT 'md'`, `CK IN ('sm','md','lg')` | Clean bento grid column span |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Display order |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Index:** `idx_dashboard_widgets_user (user_id, is_pinned DESC, sort_order)`

#### 9. `daily_scores` & `tracker_score_snapshots` *(Immutable Scoring History)*
- **`daily_scores`**: `id`, `user_id`, `record_date` (`UQ (user_id, record_date)`), `formula_version` (`FK → scoring_formula_versions.version`), `total_score` (`Numeric(5,2)`, nullable if `< min_coverage_pct`), `coverage_pct` (`Numeric(5,2)`), `active_trackers_count`, `scheduled_scored_count`, `is_valid_day`, `work_accuracy_index` (optional nullable), `consistency_index_14d` (nullable), `config_snapshot_json` (frozen missing policy, weights, targets), `computed_at_utc`.
- **`tracker_score_snapshots`** *(replaces fixed `category_scores` for `v2.0.0`)*: `id`, `daily_score_id` (`FK → daily_scores.id CASCADE`), `user_id`, `tracker_id` (`FK → trackers.id SET NULL`, nullable so deleting a tracker never breaks historical scores), `tracker_name_snapshot` (`String(100)`), `weight_snapshot` (`Numeric(6,2)`), `rule_type_snapshot` (`String(30)`), `score` (`Numeric(5,2)`, nullable when `missing`/`rest_exempt`/`not_scheduled`), `data_status` (`CK IN ('logged','partial','rest_exempt','missing','not_scheduled')`), `inputs_snapshot_json` (exact frozen inputs used to produce `score`).

#### 10. Supporting Tables Retained from M0/M1 Baseline
- Preserved unchanged from M1: `users`, `auth_sessions`, `user_settings`, `daily_records`, `scoring_formula_versions`.
- Retained for future milestones: `reflections` (M4), `gamification_events` (M5), `private_vault_entries` (gated on `R-06` `gocryptfs` evaluation), `tracked_apps`, `app_usage`, `sync_devices`, `sync_batches` (M6–M7).

---

## 5. Custom Field & Validation Model

### 5.1 Supported v1.0 Field Types (10 Types)

| `field_type` | `values_json` Storage | Primary Metric Extraction | Validation (`validation_json`) | UI Control |
| :--- | :--- | :--- | :--- | :--- |
| `boolean` | `true` / `false` | `primary_boolean_value` (`1`/`0` for ratio) | none | One-tap toggle / checkbox |
| `number` | Exact decimal string `"125.50"` | `Decimal` → `primary_numeric_value` | `min`, `max`, `step`, `decimals` (`0..4`) | Numeric input (`tabular-nums`) + quick steppers |
| `duration` | Integer minutes `45` (or seconds optional) | `Decimal(minutes)` → `primary_numeric_value` | `min_minutes` (`>= 0`), `max_minutes` (`<= 1440`) | Duration picker + optional reload-safe timer assist |
| `rating` | Integer `4` | `Decimal(rating)` → `primary_numeric_value` | `min` (default `1`), `max` (default `5` or `10`) | Star / segmented button strip |
| `checklist` | `[{"id": "c1", "done": true}, ...]` | `done_count / total_count` → `completion_ratio` | `items` (1–50 items: `{id, label, weight?}`) | Inline tappable checklist |
| `text` | String `"Notes..."` | None (not numeric) | `min_length`, `max_length` (`<= 4000`), `multiline` | Single-line input or textarea |
| `select` | Option key string `"clean"` | Optional numeric `score_map[option]` | `options` (1–30: `{key, label, color?, score?}`) | Dropdown / pill selector |
| `multi_select` | Array of keys `["cardio", "core"]` | Count or optional weighted sum | `options` (1–30), `min_items`, `max_items` | Multi-pill toggle selector |
| `currency` | Exact decimal string `"340.00"` | `Decimal` → `primary_numeric_value` | `currency_code` (ISO 4217), `min` (`>= 0`), `max` | Currency input (`Decimal`, `tabular-nums`, never float) |
| `time_of_day` | 24h local `"23:30"` | Minutes from midnight (optional bedtime diff) | Strict `HH:MM` 24-hour pattern | Compact time picker |

### 5.2 Dynamic Runtime Validation & Guardrails
- On every `POST`/`PATCH` entry write, `trackers/validator.py` dynamically constructs a strict **Pydantic v2 validation pass** from the tracker's active `tracker_fields` definitions:
  - Rejects unknown field keys unless preserving already-archived keys on historical edits.
  - Enforces `is_required`, numeric bounds, decimal precision, valid option keys, and `max_length`.
  - Uses Python `Decimal` exclusively for `number` and `currency` (never `float`).
  - Hard platform caps prevent JSON bombs / DoS: max **20** active fields/tracker, max **50** checklist items/field, max **30** select options/field, max **4,000** chars/text field, max **32 KiB** total `values_json` per entry.
  - Zero dynamic `eval()`, `exec()`, or user-supplied regex compilation.

### 5.3 Non-Destructive Schema Evolution Policy
- `field_key` is **immutable** once at least one entry exists for that tracker.
- Editing a field's `label`, `unit`, `default_value_json`, or `validation_json` applies **forward-only** (historical entries remain readable and valid).
- Removing a field sets `is_archived = true` on `tracker_fields` — old `values_json[field_key]` data is never deleted and still displays read-only in historical day views.
- Incompatible `field_type` changes (e.g., `text` → `number`) are disallowed in place; the UI guides the user to archive the old field and create a new typed field.

---

## 6. Calendar & Activity Intelligence Model

### 6.1 Four First-Class Views
1. **Yearly GitHub-Style Heatmap (`/calendar?view=year` and `/trackers/:id?tab=calendar`):**
   - 52–53 week grid (7 rows × columns aligned to `user_settings.week_start_day`).
   - Color intensity maps to `status_kind` / `completion_ratio` (or discrete status color on per-tracker calendars).
   - Hover/focus tooltip shows date, status label, logged count/value, and score (if applicable). Keyboard-navigable and screen-reader labelled (color is never the sole indicator).
2. **Monthly Calendar (`/calendar?view=month`):**
   - Classic calendar cells showing compact status dot strip, daily completion count (e.g., `4/5`), optional score pill, and day flags (`Rest`, `Travel`).
3. **Weekly Matrix (`/calendar?view=week`):**
   - Scheduled trackers as rows × 7 days as columns — fast inline one-tap status/entry toggling inspired by Loop Habit Tracker.
4. **Daily Inspector (`/daily/:date` or slide-over drawer from any clickable date):**
   - Lists every scheduled tracker (logged + unlogged cleanly separated), unscheduled logged entries, day context toggles (`is_rest_day`, `is_sick_or_travel_day`, `zero_spend_confirmed`), optional Daily Reflection, and score breakdown if scoring is enabled.

### 6.2 Overall Activity Calendar vs. Per-Tracker Calendar
- **Per-Tracker Calendar:** Reads `tracker_daily_summaries` filtered to `tracker_id`. Renders the tracker's **own** custom status colors/labels (e.g., green `>= 100%`, amber `40–99%`, red explicit miss, slate unlogged/unscheduled/exempt).
- **Overall Activity Calendar:** Aggregates across all trackers with `show_in_calendar = true`:
  - Computes `logged_count`, `complete_count`, `partial_count`, `missed_count`, and `scheduled_count` per date.
  - Default overall intensity uses **completion coverage across scheduled active trackers** when logged, overlaid subtly with `Daily Performance Score` if scoring is enabled.
  - **Missing ≠ Failure Guarantee:** Days with `entry_count == 0` and zero explicit `missed` records render as neutral **`unlogged`** (`#1F2631` / Obsidian empty cell) — **never red**. Only an explicit `missed` status (e.g., user marked *Missed* or logged a threshold-failing entry like *180m distracting screen time*) paints a red/drift signal.

### 6.3 Customizable Status Model (`status_config_json`)
Every tracker maps outcomes onto 5 canonical `status_kind` buckets while letting users customize labels, colors, and thresholds:

| Canonical `status_kind` | Default Label | Default Color Token | Trigger Example | Treated as Failure? |
| :--- | :--- | :--- | :--- | :---: |
| `complete` | Done / Hit Target | `emerald` (`#10b981`) | `ratio >= 1.0`, `boolean == true`, or user override | No |
| `partial` | Partial / In Progress | `amber` (`#f59e0b`) | `0 < ratio < 1.0` | No (renders `partial` badge) |
| `missed` | Missed / Over Limit | `rose` (`#f43f5e`) | Explicit user "Missed" mark, `boolean == false` logged, or cap exceeded | Yes (explicitly logged only) |
| `neutral` | Rest / Exempt / Off-Schedule | `slate` (`#475569`) | `is_exempt == true`, `is_scheduled == false`, or note-only tracker | No |
| `unlogged` | Not Logged | `subtle` (`#1f2631`) | No entry recorded yet | **Never** |

Users may also define extra custom status entries inside `status_config_json` (e.g., `"light_session"` mapped to `status_kind: "partial"`, custom color `"#38bdf8"`, label `"Light Session"`) and override any single day's status via `status_override_key`.

### 6.4 Historical Trends & Summaries
Computed strictly from `tracker_daily_summaries`:
- **Completion Rate:** `complete_days / (complete_days + partial_days + missed_days)` — excludes `unlogged` / `neutral` by default (with an optional strict toggle *"Include unlogged scheduled days in denominator"* inside the tracker view).
- **Current / Best Streak:** Counts consecutive `complete` (or optionally `complete`/`partial`) scheduled days, optionally respecting 1 non-punishing rest/grace day per 7 days.
- **Rolling Numeric Aggregates:** 7d / 30d / 90d sum, mean, median, min, max over logged days only.

---

## 7. User-Created Modules, Workspaces & Starter Templates

### 7.1 Workspace Lifecycle
- Users can create, rename, re-icon, re-color, reorder, archive, and restore Workspaces (`/w/:slug`).
- Core System routes (`/`, `/calendar`, `/daily/:date`, `/analytics`, `/trackers`, `/settings`, `/vault`, `/telemetry`) cannot be deleted or overwritten by user workspace slugs (reserved-slug check).
- Inside a Workspace view (`/w/:slug`), trackers group neatly by Category and optional 1-level Subcategory, with inline Quick-Log actions, mini 30-day spark heatmaps, and `+ Add Tracker` / `+ From Template` CTAs.

### 7.2 Dashboard Widget Customization (`/`)
Users assemble their Home Dashboard using `dashboard_widgets`:
- **Available Widget Types:** `score_ring`, `calendar_heatmap` (overall or single tracker), `tracker_kpi`, `tracker_quick_log`, `workspace_summary`, `streak_xp`, `daily_notes`.
- **Controls:** Add, remove, pin to top, reorder (`sort_order` with up/down keyboard-accessible controls + optional drag handle), and choose grid size (`sm` = 1 col, `md` = 2 cols, `lg` = full row) inside a clean `1280px` Obsidian bento grid.
- **Safe Default:** On fresh setup, seeds 3 calm starter widgets (`score_ring`, `calendar_heatmap` [90-day], `streak_xp`) with an unobtrusive *Customize Dashboard* button.

### 7.3 The 10 Classic SANKALPA Categories as Optional Starter Templates

| # | `template_key` | Suggested Workspace | Entry Mode | Core Fields | Default Scoring Rule (if opted in) |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | `starter.study_productivity` | Learning & Work | `multi_entry` | `duration` (focused min, primary), `select` (session type), `rating` (focus quality 1–5), `select` (DSA outcome), `text` (subject) | `composite_weighted` (target 240 min/day) |
| 2 | `starter.digital_discipline` | Digital Wellbeing | `single_daily` | `duration` (distracting min, primary), `duration` (late-night min), `number` (app limits hit) — *optional M6 `android_app_usage` connector* | `cap_decay` (limit 60m, hard cap 180m) |
| 3 | `starter.nutrition` | Health | `multi_entry` | `number` (calories kcal), `number` (protein g, primary), `number` (water ml), `select` (meal quality) | `composite_weighted` (kcal band + protein + water) |
| 4 | `starter.fitness_activity` | Health | `multi_entry` | `duration` (workout min, primary), `number` (steps), `rating` (RPE), `number` (bodyweight) | `threshold_linear` (rest-day exemptible) |
| 5 | `starter.sleep_recovery` | Health | `single_daily` | `duration` (sleep min, primary), `time_of_day` (bedtime), `rating` (quality), `rating` (recovery) | `target_band` (`420–540` min) + regularity |
| 6 | `starter.personal_habits` | Daily Habits | `single_daily` | `checklist` (daily build/avoid items, primary) | `checklist_ratio` (core `1.5×`, standard `1.0×`) |
| 7 | `starter.financial_discipline` | Finance | `multi_entry` | `currency` (amount, primary), `select` (category), `select` (`need`/`want`/`impulse`), `select` (method) | `cap_decay` (daily allowance + zero-spend flag) |
| 8 | `starter.goal_completion` | Planning | `multi_entry` | `text` (goal title), `select` (horizon/priority), `number` (progress %), `boolean` (done) | `checklist_ratio` (priority-weighted) |
| 9 | `starter.time_management` | Learning & Work | `single_daily` | `time_of_day` (morning plan time), `number` (planned vs actual %), `number` (distractions/hr) | `composite_weighted` |
| 10 | `starter.self_discipline_reflection` | Reflections | `single_daily` | `boolean` (honesty check done), `rating` (mood/energy), `text` (wins/friction) | `binary` / meta-discipline (never averages others) |

**User-Created Templates:** From any tracker's menu, *"Save as Template"* copies its fields, schedule, status config, and scoring rule into `tracker_templates` (`scope = 'user_custom'`) with **zero** personal entry history.

---

## 8. Configurable Scoring Engine (`Formula v2.0.0` — Approved `ARD-05` Conditions)

### 8.1 Mandatory `ARD-05` Approval Conditions (All 8 Enforced)
1. **Independent Concepts:** Activity tracking (`show_in_calendar`), calendar status (`status_key`/`status_kind`), and performance scoring (`scoring_enabled`) remain strictly independent concepts.
2. **Missing ≠ Failure:** Unlogged, `missing`, `rest_exempt`, and `not_scheduled` states never automatically mean failure (`0` or red indicators).
3. **Configurable Coverage Thresholds:** `user_settings.scoring_min_coverage_pct` (`Numeric(5, 2) NOT NULL DEFAULT 50.00`, `CHECK BETWEEN 0 AND 100`) is user-editable in `/settings` and frozen into every score snapshot.
4. **Immutable Snapshots & Versions:** Historical `daily_scores`, `tracker_score_snapshots`, and `scoring_formula_versions` remain immutable; target/weight/rule changes apply forward-only unless the user explicitly runs a scoped recalculation (which flips the prior row `is_current = false` and appends a new row).
5. **Optional Participation:** Trackers default to `scoring_enabled = false` and participate in scoring strictly by explicit opt-in.
6. **Double-Counting Prevention:** Max 1 contribution per tracker, unique `field_key` per `composite_weighted` sub-rule summing to `100%`, overlap warning on duplicate `template_key` or `connector_key`, and zero cross-tracker score references.
7. **Declarative Rules Only:** Only the 7 whitelisted declarative rules below are executed over exact `Decimal` math — **never** execute user-provided code, scripts, or `eval()`/`exec()`.
8. **Historical `v1.0.0` Preservation:** `scoring_formula_versions` row **`v1.0.0`** (seeded in M1 `0001_initial_core_tables`) remains untouched and historically preserved alongside `v2.0.0`.

### 8.2 Preserving Formula History
- `scoring_formula_versions` retains **`v1.0.0`** untouched (immutable baseline record already seeded in M1 migration `0001`).
- Migration `0003_scoring_v2_and_reflections` seeds **`v2.0.0`** (`"Configurable Tracker-Driven Scoring"`) and adds `user_settings.scoring_min_coverage_pct` (`DEFAULT 50.00`).
- Changing a tracker's target, weight, or scoring rule creates forward-only calculations; existing `daily_scores` and `tracker_score_snapshots` remain frozen unless the user explicitly runs a scoped recalculation preview/apply.

### 8.3 Independence of Activity Tracking vs. Scoring
- `show_in_calendar = true, scoring_enabled = false` → Tracker appears in heatmaps, calendars, streaks, and trend charts, with zero impact on the Daily Performance Score.
- `show_in_calendar = true, scoring_enabled = true` → Tracker contributes according to its configured `scoring_weight` and `scoring_rule_type`.
- `scoring_enabled = true, show_in_calendar = false` → Allowed (contributes to score without cluttering overall calendar grids).

### 8.4 Declarative Per-Field-Type Scoring Rules (Exact `Decimal`, `0.00–10.00`)
All rules clamp output strictly to `[0.00, 10.00]` (`ROUND_HALF_UP`). Zero arbitrary user scripts or `eval()`.

| `scoring_rule_type` | Typical Field Types | Formula Summary |
| :--- | :--- | :--- |
| `binary` | `boolean` | `10.00` when target state met (e.g., `true` for build, `false` for avoid); `0.00` when logged opposite |
| `threshold_linear` | `number`, `duration`, `currency` | `min(10.00, (value / target) * 10.00)` (e.g., study minutes, steps, protein) |
| `cap_decay` | `number`, `duration`, `currency` | `10.00` if `value <= limit`; linear decay to `0.00` at `hard_cap` (e.g., screen time, daily spend) |
| `target_band` | `number`, `duration`, `time_of_day` | `10.00` inside `[target - tol, target + tol]`; linear decay outside to `0.00` at `max_deviation` (e.g., calories, sleep duration, bedtime) |
| `scale_linear` | `rating` | `((value - min) / (max - min)) * 10.00` |
| `checklist_ratio` | `checklist` | `(sum(weight_i * done_i) / sum(weight_i)) * 10.00` |
| `composite_weighted` | Multi-field trackers | Weighted sum of 2–6 declarative sub-rules above (weights validated to sum to `100%`) |

### 8.5 Daily Score Normalization Formula (`normalize_active` Default)
For a given `record_date`, let $S$ be the set of active scored trackers that are scheduled (or logged), excluding `missing`, `rest_exempt`, and `not_scheduled`:

$$\text{TotalScore} = \frac{\sum_{t \in S} \left(\text{score}_t \times \text{weight}_t\right)}{\sum_{t \in S} \left(10.00 \times \text{weight}_t\right)} \times 100.00$$

$$\text{CoveragePct} = \frac{\sum_{t \in S} \text{weight}_t}{\sum_{t \in \text{ScheduledScored}} \text{weight}_t} \times 100.00$$

- **Valid Day Threshold:** `is_valid_day = (CoveragePct >= scoring_min_coverage_pct)` (default `50.00%`, configurable in `/settings`, frozen in `config_snapshot_json`). Below threshold, UI displays `In Progress / Insufficient Data` rather than a skewed `100/100`.
- **Partial Transparency (`OD-06`):** `partial` trackers are included immediately with a visible **`partial` badge**.
- **Secondary Indices:** Keep `Consistency Index (14d)` (valid-day ratio + low score variance) and optional `Output Quality Index` (derived only from trackers tagged as quality metrics) separate from `TotalScore`.

### 8.6 Anti-Double-Counting Guardrails
1. Each tracker may contribute at most **once** to `daily_scores`.
2. Within `composite_weighted`, each `field_key` may appear in at most **one** sub-rule, and sub-rule weights must sum to `100%`.
3. Activating two trackers from the same `template_key` (or overlapping connectors like `android_app_usage`) displays an explicit overlap warning before enabling `scoring_enabled = true` on the second tracker.
4. No tracker can reference another tracker's score (preventing circular inflation).

---

## 9. API Design (`/api/v1/*`)

All endpoints return the standard M1 JSON error envelope, require Bearer JWT (backed by SEC-M1 `auth_sessions` check), enforce strict `user_id` scoping, and return `409 VERSION_CONFLICT` on stale `version` updates.

| Group | Method & Path | Purpose |
| :--- | :--- | :--- |
| **Workspaces** | `GET /workspaces` · `POST /workspaces` · `PATCH /workspaces/{id}` · `POST /workspaces/{id}/archive` · `POST /workspaces/{id}/restore` · `PUT /workspaces/reorder` | Manage user-created modules |
| **Categories** | `GET /workspaces/{id}/categories` · `POST /workspaces/{id}/categories` · `PATCH /categories/{id}` · `POST /categories/{id}/archive` | Manage categories & 1-level subcategories |
| **Trackers** | `GET /trackers` · `POST /trackers` · `GET /trackers/{id}` · `PATCH /trackers/{id}` · `POST /trackers/{id}/archive` · `POST /trackers/{id}/restore` | Custom Tracker Builder CRUD & lifecycle |
| **Fields** | `POST /trackers/{id}/fields` · `PATCH /trackers/{id}/fields/{field_id}` · `POST /trackers/{id}/fields/{field_id}/archive` · `PUT /trackers/{id}/fields/reorder` | Schema management (immutable `field_key`, soft-archive) |
| **Entries** | `GET /trackers/{id}/entries?from=&to=&limit=&cursor=` · `POST /trackers/{id}/entries` · `PATCH /entries/{id}` · `DELETE /entries/{id}` | Atomic validated entry logging + summary rollup update |
| **Templates** | `GET /templates?scope=` · `POST /templates` (save from tracker) · `POST /templates/{id}/instantiate` · `POST /templates/{id}/archive` | 10 starters + user templates |
| **Calendar** | `GET /calendar/heatmap?from=&to=` · `GET /calendar/month?year=&month=` · `GET /calendar/week?start=` · `GET /calendar/day/{date}` · `PUT /calendar/day/{date}/flags` · `POST /calendar/rebuild` · `GET /trackers/{id}/calendar/heatmap?from=&to=` · `GET /trackers/{id}/calendar/summary?from=&to=` | Yearly/month/week/day intelligence, day exemptions & deterministic rollup rebuild |
| **Dashboard** | `GET /dashboard/today` · `GET /dashboard/widgets` · `POST /dashboard/widgets` · `PATCH /dashboard/widgets/{id}` · `DELETE /dashboard/widgets/{id}` · `PUT /dashboard/widgets/reorder` | Customizable bento widgets & today overview |
| **Scoring** | `GET /scoring/daily/{date}` · `GET /scoring/formulas` · `POST /scoring/recalculate` *(explicit date/range)* | `v2.0.0` immutable snapshots & formula metadata |
| **Analytics** | `GET /analytics/trends?tracker_id=&from=&to=` · `GET /analytics/correlations?x=&y=&from=&to=` · `GET /analytics/gamification` | Trends, Pearson `r` (`n >= 14` guard), XP/streaks |
| **Preserved M1** | `/health`, `/setup/*`, `/auth/*`, `/settings` | Unchanged from M1 (`8f21e00`) |
| **Future Core** | `/vault/*` (gated on `R-06`), `/sync/*` (M6–M7) | Strictly isolated Vault & Android telemetry |

---

## 10. Frontend Navigation & UX Changes

### 10.1 Revised Navigation Hierarchy

```mermaid
flowchart TD
    Shell["SANKALPA App Shell\n(Obsidian Dark + Cmd/Ctrl+K)"]

    subgraph Core["Core System"]
        Dash["/  Dashboard\n(Customizable Widgets)"]
        Cal["/calendar  Calendar & Activity\n(Year Heatmap / Month / Week)"]
        Daily["/daily/:date  Daily Detail\n(Entries, Score & Reflection)"]
        Ana["/analytics  Intelligence\n(Trends, Correlations, XP)"]
        Studio["/trackers  Tracker Studio\n(Builder & Starter Templates)"]
    end

    subgraph Workspaces["My Workspaces (Dynamic User-Created)"]
        WS1["/w/:slug  User Workspace(s)\n(Categories + Trackers)"]
        WSNew["+ New Workspace"]
    end

    subgraph System["System"]
        Vault["/vault  Private Vault\n(Hidden if hide_private_mode)"]
        Tel["/telemetry  Screen Time & Sync (M6+)"]
        Set["/settings  Settings, Backups & Export"]
    end

    Shell --> Core
    Shell --> Workspaces
    Shell --> System
```

### 10.2 Key UX Improvements
- **Dynamic `Cmd/Ctrl + K` Palette:** Indexes all active non-vault trackers (`"Log Guitar Practice"`, `"Log Water"`), workspaces, calendar jumps (`"Go to 2026-12-01"`), and Tracker Studio actions. **Never** indexes Private Vault metadata.
- **Calm Onboarding (Empty-State Choice):** After setup, instead of forcing 10 trackers, offers two clean cards: *"Start with Recommended Templates"* (cherry-pick from the 10 starters) or *"Start Blank & Build Your First Tracker"*.
- **Mobile Bottom Nav (`< 768px`):** 4 core tabs (`Dashboard`, `Calendar`, `Workspaces`, `Analytics`) + centered **Quick-Log `+` FAB** (opens pinned/recent trackers sheet) + `More` drawer (`Tracker Studio`, `Telemetry`, `Vault` [if visible], `Settings`).
- **Design Tokens Preserved:** Keeps existing Obsidian Minimal Tailwind v4 `@theme` tokens (`#0B0D10` canvas, `#252D3A` hairlines, WCAG 2.1 AA contrast, `JetBrains Mono` `tabular-nums`, dark-only v1.0 per `OD-09`).

---

## 11. Migration Strategy from Existing M1 Schema

### 11.1 Impact on the 5 Existing M1 Tables

| Existing M1 Table | Required Change | Risk |
| :--- | :--- | :---: |
| `users` | **None** — preserved untouched | Zero |
| `auth_sessions` | **None** — preserved untouched (all SEC-M1/SEC-L3 guarantees intact) | Zero |
| `user_settings` | **Additive column in `0003` (M4)** — `scoring_min_coverage_pct Numeric(5,2) NOT NULL DEFAULT 50.00` (`CHECK BETWEEN 0 AND 100`); existing `targets_json` remains valid | Zero |
| `daily_records` | **None** — already anchors `(user_id, record_date)` with `is_rest_day`, `is_sick_or_travel_day`, `zero_spend_confirmed`, `day_plan_created_at_utc` | Zero |
| `scoring_formula_versions` | **Additive seed row in `0003` (M4)** — `v2.0.0` inserted alongside preserved `v1.0.0` row | Zero |

### 11.2 Safe Additive Migration Sequence (`25` Approved Canonical Tables — Unambiguous Linear Order)
1. **`0001_initial_core_tables`** (`down_revision = None`, M1 — Completed & Unchanged — **`5` tables**): `users`, `auth_sessions`, `user_settings`, `daily_records`, `scoring_formula_versions` (seeds `v1.0.0`). Never rewrite applied migrations.
2. **`0002a_password_reset_tokens`** (`down_revision = "0001_initial_core_tables"`, M2 — **`1` table**, *Approved `ARD-13`*): Creates `password_reset_tokens` for optional Resend email password recovery (SHA-256 token hash only, `30`-min TTL default, single-use, revocation reason).
3. **`0002b_configurable_platform_core`** (`down_revision = "0002a_password_reset_tokens"`, M2 — **`10` tables**, *Approved `ARD-01`–`ARD-15`* + `10` starter seeds): Creates `workspaces`, `tracker_categories`, `trackers` *(includes `tracking_mode` & `target_config_json`)*, `tracker_fields`, `tracker_entries` *(chronological index includes `occurred_at_utc`; includes `target_snapshot_json`)*, `tracker_daily_summaries` *(includes `field_aggregates_json` & `status_source`)*, `tracker_templates` (seeds 10 `system_starter` rows including `starter.goal_completion` and enriched manual `starter.nutrition`), `dashboard_widgets`, `calendar_status_presets`, and `calendar_day_marks`. Uses Alembic `render_as_batch=True` with SQLite-safe partial unique indexes.
4. **`0003_scoring_v2_and_reflections`** (`down_revision = "0002b_configurable_platform_core"`, M4 — **`3` tables** + 1 column + `v2.0.0` seed): Adds `user_settings.scoring_min_coverage_pct` via batch alter, seeds `scoring_formula_versions` row `v2.0.0` (`v1.0.0` preserved), and creates `daily_scores`, `tracker_score_snapshots`, `reflections`.
5. **`0004_gamification_events`** (`down_revision = "0003_scoring_v2_and_reflections"`, M5 — **`1` table**): Creates `gamification_events`.
6. **`0005_telemetry_and_sync`** (`down_revision = "0004_gamification_events"`, M6–M7 — **`4` tables**): Creates `sync_devices`, `sync_batches`, `tracked_apps`, `app_usage`.
7. **Gated Vault Migration (`000x_private_vault`** — **`1` table**, chained after active head only after independent `gocryptfs` evaluation [`ARD-07` / `R-06` / `Q9`] is approved): Creates strictly isolated `private_vault_entries` (FK only to `users.id`).
- **Coexistence Guarantee:** All existing M1 backend tests and frontend tests stay green throughout the transition. Full `upgrade()` and `downgrade()` round-trips must pass on a temp SQLite copy before each commit.

---

## 12. Security, Privacy & Data Ownership Considerations

1. **All M1 Security Controls Preserved:** Immediate access-token revocation (`SEC-M1`), placeholder JWT secret rejection (`SEC-L1`), dummy Argon2id timing protection (`SEC-L2`), atomic conditional refresh rotation (`SEC-L3`), cookie/token log redaction (`SEC-L4`), and frontend Web Locks cross-tab refresh coordination (`8f21e00`).
2. **Strict Tenant & Reference Isolation (IDOR Prevention):** When creating/updating a tracker, entry, category, or widget, repositories verify **every** referenced FK (`workspace_id`, `category_id`, `tracker_id`, `parent_category_id`) belongs to `current_user_id` — preventing cross-user linking even if a UUID is guessed.
3. **Hardening User-Defined Schemas & Formulas:**
   - Zero `eval()`, `exec()`, or dynamic code execution anywhere.
   - Scoring rules execute only whitelisted Python functions over `Decimal` inputs.
   - Icon keys validated against an explicit allowlist; custom colors validated against allowlisted token names or strict `^#[0-9a-fA-F]{6}$` hex pattern (no CSS/HTML/SVG injection).
   - Strict Pydantic v2 field/item/length/payload-size caps (`<= 32 KiB` `values_json`) prevent denial-of-service.
4. **Private Vault Isolation (`R-06` Gate):** `private_vault_entries` remains excluded from M1 and gated until `gocryptfs` or equivalent user-space encrypted storage is evaluated and approved. It can **never** be attached to a custom tracker, calendar heatmap, dashboard widget, template export, or `Cmd/Ctrl + K` index.
5. **Data Ownership & Portability:** Full JSON/CSV export covers workspaces, categories, tracker schemas, custom templates, raw entries, `tracker_daily_summaries`, and immutable score snapshots — enabling complete local inspection or future migration to PostgreSQL 16+. Safe online SQLite backups continue using `sqlite3.Connection.backup()` + `PRAGMA quick_check`.

### 12.1 Additional Architectural Requirements Compliance Matrix (All 10 Mandated)

| # | Approved Requirement | Enforced Mechanism |
| :-: | :--- | :--- |
| **1** | `tracker_fields` validate every entry payload | `trackers/validator.py` builds strict Pydantic v2 validation from active `tracker_fields` rows (`Decimal`, caps: `<=20` fields, `<=50` checklist items, `<=30` options, `<=4000` chars text, `<=32 KiB` JSON, zero regex/eval) |
| **2** | Archived trackers/fields never destroy history | Soft-archive `is_archived = true` on `workspaces`, `tracker_categories`, `trackers`, `tracker_fields`; immutable `field_key` after first entry; `tracker_score_snapshots.tracker_id` uses `ON DELETE SET NULL` with `tracker_name_snapshot` |
| **3** | User-customizable calendar status labels & colors | `trackers.status_config_json` maps custom labels, whitelisted color tokens / validated `#RRGGBB` hex, and thresholds onto 5 canonical `status_kind` buckets (`complete`, `partial`, `missed`, `neutral`, `unlogged`) |
| **4** | Individual tracker & overall calendar views | Per-tracker (`/trackers/:id?tab=calendar`, `/api/v1/trackers/{id}/calendar/heatmap`) + overall activity (`/calendar`, `/api/v1/calendar/*`) |
| **5** | Blank workspace or optional templates on start | Zero mandatory domain trackers seeded; onboarding offers *Start Blank* or cherry-picking from 10 optional Starter Templates |
| **6** | User-created modules separate from Core System | Reserved core-slug guard on `/w/:slug`, distinct *My Workspaces* nav group, separate backend module slices |
| **7** | Ownership & isolation at DB and API levels | `user_id NOT NULL FK -> users.id CASCADE` on all tenant tables + `.where(Model.user_id == current_user_id)` + cross-FK ownership verification (`workspace_id`, `category_id`, `parent_category_id`, `tracker_id`, widget target IDs) |
| **8** | Avoid unnecessary complexity; SQLite initial DB | Modular monolith on SQLite 3 (WAL, `foreign_keys = ON`, `busy_timeout = 5000`, `synchronous = NORMAL`); zero microservices, Redis, Celery, Kubernetes, GraphQL, or LLMs; portable SQLAlchemy 2.0 types |
| **9** | Rebuildable materialized daily summaries | `tracker_daily_summaries` transactionally updated and deterministically rebuildable from canonical `tracker_entries`, `trackers`, `tracker_fields`, `daily_records` via `POST /api/v1/calendar/rebuild` |
| **10** | Future Android tracking & sync without schema redesign | Retains `sync_devices`, `sync_batches` (`payload_type`: `'app_usage'` \| `'tracker_entries'`), `tracked_apps`, `app_usage`; links via `trackers.connector_key`, `tracker_entries.source`, partial-unique `client_entry_id`, `version`, UTC + `record_date` |

---

## 13. Approved Milestone Roadmap & ARD Decision Record

### 13.1 Revised Milestone Roadmap (`M0`–`M8`)

| Milestone | Title | Scope Summary | Status |
| :---: | :--- | :--- | :--- |
| **M0** | Research & Architecture | Initial docs & feasibility | **Completed (`m0-complete`, `af0b0e8`)** |
| **M1** | Foundation & Core App | FastAPI + SQLite WAL + Auth (`SEC-M1`/`L1`–`L4`, Web Locks) + Obsidian shell + Settings | **Implemented on `milestone/m1-foundation` (`8f21e00`) — Pending Manual Browser Verification & M1 Readiness Report (`ARD-08`); NOT merged or tagged** |
| **M2** | Core Platform Engine | `0002a` (`1` table) + `0002b` (`10` tables + `10` starter seeds) = `11` M2 tables (`25` canonical total). Includes `ARD-01`–`ARD-08` core + approved `ARD-09` (`range_tiers` rating engine), `ARD-10` (manual calendar marks/presets), `ARD-11` (private trackers via session auth, `hide_private_mode`, backend authz — not encryption), `ARD-12` (M2/M3 split, Settings sticky Save/Discard & nav cleanup), `ARD-13` (optional Resend email recovery via `httpx`, `30`-min TTL, disabled by default, offline CLI preserved), `ARD-14` (Archive default, permanent delete w/ confirmation, no workspace force delete, nullable `trackers.workspace_id`, `status_label_snapshot`, `single_daily` upsert `200 OK`), `ARD-15` (reusable multi-entry & exact `Decimal` aggregation engine, `field_aggregates_json`, `daily`/`weekly`/`monthly`/`custom` + `group_by`, `Q10`–`Q12`; `0` new tables) *(Vault gated independently on `ARD-07` / `R-06` / `Q9`)* | **Architecture Approved (`ARD-01`–`ARD-15`) — Awaiting `ARD-08` M1 Gate ([M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md))** |
| **M3** | Calendar & Dashboard Customization | Yearly GitHub Heatmap, Month/Week/Day Inspector views, per-tracker & overall calendar UI, custom status label/color manager UI, interactive `dashboard_widgets` bento grid (`sm`/`md`/`lg`), dynamic `Cmd/Ctrl + K` | Planned |
| **M4** | Configurable Scoring (`v2.0.0`) & Reflections | Migration `0003` (`scoring_min_coverage_pct`, `v2.0.0` seed, `daily_scores`, `tracker_score_snapshots`, `reflections`), declarative per-field rules, anti-double-counting, live Score Ring | Planned |
| **M5** | Analytics & Intelligence | Migration `0004` (`gamification_events`), cross-tracker trends, period comparisons, Pearson `r` explorer (`n >= 14`), non-punishing streaks, XP/achievements | Planned |
| **M6** | Android Companion & Telemetry Connector | Migration `0005` (`sync_devices`, `sync_batches`, `tracked_apps`, `app_usage`), native Kotlin `UsageStatsManager` APK (`minSdk 29`, Tailscale HTTPS) feeding trackers via `connector_key` | Planned |
| **M7** | Notifications, PWA Offline Outbox & Sync | WorkManager background sync + IndexedDB outbox for dynamic tracker entries + local quiet-hours reminders | Planned |
| **M8** | Security Audit, Backups, E2E & Release `v1.0.0` | `sqlite3.backup()`/`restore.py`, full portable export, Playwright E2E, PostgreSQL 16+ dry-run, RAM/p95 profiling | Planned |

### 13.2 Approved ARD Decisions Record (`ARD-01`–`ARD-08`, Approved 2026-12-21)

| ID | Decision Topic | Final Decision | Status |
| :--- | :--- | :--- | :---: |
| **ARD-01** | **Tracker Data Storage Model** | **Hybrid Relational Core + Typed JSON Entry Payload + Materialized `tracker_daily_summaries`** (deterministically rebuildable) | **Approved** |
| **ARD-02** | **v1.0 Field Types Scope** | All **10 core types** (`boolean`, `number`, `duration`, `rating`, `checklist`, `text`, `select`, `multi_select`, `currency`, `time_of_day`); attachments/relations/scripts deferred to v1.1+ | **Approved** |
| **ARD-03** | **Workspace Hierarchy Depth** | **Workspaces → Categories → optional 1-level Subcategories** (max depth 1, cycle-free) | **Approved** |
| **ARD-04** | **Goals & Reflections Placement** | **Daily Reflection** remains a Core capability (`/daily/:date`); **Goals** begins as an optional Starter Template (`starter.goal_completion`) | **Approved** |
| **ARD-05** | **Configurable Scoring `v2.0.0`** | Declarative rules + weighted `normalize_active` with **all 8 mandatory conditions** (§8.1): independent concepts, missing ≠ failure, configurable `scoring_min_coverage_pct`, immutable snapshots/versions, opt-in participation, anti-double-counting, declarative rules only (zero `eval()`), **`v1.0.0` historically preserved** | **Approved with Conditions** |
| **ARD-06** | **Dashboard Customization Depth** | **Add / remove / pin / reorder with responsive `sm` / `md` / `lg` presets** (`dashboard_widgets`) | **Approved** |
| **ARD-07** | **Private Vault Timing (`R-06`)** | Private Vault remains **gated on a separate encrypted-storage evaluation** (`gocryptfs` or equivalent) before implementation | **Approved** |
| **ARD-08** | **Git Sequence & M1 Release Gate** | **Do NOT merge M1 or create `m1-complete` tag yet.** First: (1) complete pending manual browser verification of M1, (2) resolve any issues discovered, (3) verify working tree & branch history, (4) present final M1 readiness report, and **(5) wait for explicit user approval** before merging M1 into `master` or tagging `m1-complete` | **Approved (Modified)** |

---

## 14. Post-M1 Product UX Gap Audit & Approved Amendments (`ARD-09`–`ARD-12`)

> **Status:** **Individually Approved (2026-12-21).**  
> **Preservation Notice:** Previously approved `ARD-01`–`ARD-08` and `OD-01`–`OD-09` above remain **completely untouched**. All items below are approved grounded in the M1 inspection, codebase audit, and resolved `Q1`–`Q9` decisions.

### 14.1 M1 Product UX Gap Audit Summary (Verified Against Codebase)

| Gap | Observed Problem | Verified M1 Codebase Status | Plan / Doc Gap Addressed |
| :---: | :--- | :--- | :--- |
| **A** | Fixed tracker experience & placeholder pages | `frontend/src/app/routes.ts` hardcodes `/goals`, `/study`, `/screen-time`, `/nutrition`, `/fitness`, `/finance`, `/habits`. `router.tsx` mounts `ModulePlaceholderPage` (`Scheduled: M2/M3/M4/M5/M6`) for 9 routes + `/daily/:date`. `Sidebar.tsx`, `MobileBottomNav.tsx`, `MoreDrawer.tsx`, `CommandPalette.tsx` hardcode fixed domain links (`Study`/`Habits` as primary mobile tabs; `Formula v1.0.0` / `M1` footer badge). `DashboardPage.tsx` renders synthetic `SAMPLE_DATA` with a hardcoded `10-Category Snapshot`. | Retire/redirect legacy M1 fixed routes in M2, update mobile nav/drawer/palette, and replace the hardcoded 10-category sample dashboard (`ARD-12`). |
| **B** | Incomplete Add Tracker creation experience | Zero tracker creation UI or backend endpoints in M1 (`0001_initial_core_tables` has 5 tables only). | Add guided multi-step `AddTrackerModal` / `/trackers/new` covering identity, workspace/category/subcategory, visibility (`standard`/`private`), 10-type fields/targets/limits, schedule, calendar participation, custom statuses, optional rating rules, and optional scoring opt-in. |
| **C** | Configurable rating engine missing `range_tiers`, custom scales & independence | Zero rating engine in M1. Previous `SCORING.md` `v2.0.0` had only 7 rules tightly coupled to overall Daily Performance Score (`0–10` scale, M4). | Add 8th declarative rule `range_tiers` (e.g., Screen Time `0–60=10`, `61–120=8`, `121–180=6`, `181–240=3`, `>240=0`), configurable `scale_min`/`scale_max`, independent `rating_enabled`, strict overlap/gap validation, and `rating_explanation_json` (`ARD-09`). |
| **D** | Calendar-first experience & manual date marking absent | No `/calendar` route or tables in M1; `/daily/:date` is a `ModulePlaceholderPage` (`Scheduled: M4`). Previous plan deferred all calendar UI to M3 and had no manual mark model. | Add `calendar_status_presets` and `calendar_day_marks` (24 tables total, `0002` creates 10 tables) supporting overall zero-tracker manual marks and per-tracker marks with custom labels/colors/notes and `unlogged` vs `missed` semantics (`ARD-10`). |
| **E** | Private user-created trackers not modeled | Only `user_settings.hide_private_mode` and `vault_*` fields exist in M1; Private Vault is gated on `ARD-07` / `R-06`. | Add `trackers.visibility` (`'standard' \| 'private'`), strict default-exclusion from trackers list/Overall Calendar/Dashboard/CommandPalette/Analytics/Default Exports, separate private calendar, explicit scoring opt-in, and log/error scrubbing — explicitly distinct from gated AES-256-GCM Private Vault (`ARD-11`). |
| **F** | Workspace creation vs Add Tracker discoverability | Neither action exists in M1. | Provide two distinct, top-level discoverable actions: **`+ Add Tracker`** and **`+ Create Workspace`** (`ARD-12`). |
| **G** | Settings page "missing" Save Changes button & legacy 10-category UI | `frontend/src/features/settings/SettingsPage.tsx` **does** have a `Save changes` button (lines 169–171), but it sits in a **non-sticky top header** above a tall ~1,600px+ form (`ScoringTargetsSection.tsx` renders all 10 legacy category cards inline), scrolling off-screen. No sticky bar, no `Unsaved changes` indicator, no `Discard changes` button, no inline client-side validation (and `sleep_min_full_minutes`/`sleep_max_full_minutes` inputs are omitted from the UI). Backend `GET/PATCH /api/v1/settings` **works and persists properly** with `version` optimistic concurrency (`409 VERSION_CONFLICT`) and `user_id` isolation (verified by `test_settings_and_isolation.py` & `SettingsPage.test.tsx`). Copy still shows `"deferred until M2"` for Vault. | Redesign `/settings` with sticky bottom Save/Discard bar, dirty indicator, inline validation, scroll-visible banners, revised sections, and a collapsible `"Legacy v1.0.0 / Starter Default Targets"` accordion preserving full `targets_json` API compatibility (`ARD-12`). |

### 14.2 Approved ARD Amendments (`ARD-09`–`ARD-12` — Approved Individually, 2026-12-21)

| ID | Decision Topic | Approved Decision | Rationale | Consequences | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **ARD-09** | **Configurable Per-Tracker Rating Engine & `range_tiers`** | Decouple per-tracker rating (`trackers.rating_enabled` default `false`, `trackers.rating_config_json`) from overall Daily Performance Score (`scoring_enabled` default `false`). Add **`range_tiers`** as the 8th whitelisted declarative rule (`binary`, `threshold_linear`, `cap_decay`, `target_band`, `scale_linear`, `checklist_ratio`, `range_tiers`, `composite_weighted`) with configurable `scale_min`/`scale_max` (normalized to `0.00–10.00` via exact `Decimal` only when opted into overall scoring), strict non-overlapping/contiguous boundary validation, missing-data neutrality (`NULL`, never `0`), `rating_explanation_json`, and `POST /api/v1/trackers/rating-preview`. Zero `eval()` or user scripts. | Users need intuitive piecewise rules (e.g., Screen Time brackets) on their own scales without being forced into the global Daily Performance Score or unsafe formula scripting. | Adds `rating_enabled`, `rating_config_json`, `'range_tiers'` CHECK value on `trackers` and `computed_rating`, `rating_scale_max`, `rating_explanation_json` on `tracker_daily_summaries`; requires strict interval overlap/gap validator tests. | **Approved (2026-12-21)** |
| **ARD-10** | **Calendar-First Manual Date Marking & Status Presets** | Add 2 tables in `0002b_configurable_platform_core` (`calendar_status_presets` lazy-seeded `green`/`yellow`/`red`/`neutral`, max 20 active; `calendar_day_marks` with `scope_type`: `'overall'` requiring zero trackers or `'tracker'` feeding `recompute_daily_summary`). Preserves label/color snapshots on historical marks, optional notes (`<= 4,000` chars), and distinguishes `unlogged` (`#1F2631`) from explicit `missed` (`#F43F5E`). | Users should be able to open the Calendar immediately and color/annotate dates without creating unrelated trackers first. | Increases M2 platform migration `0002b` from `8` to `10` tables (canonical total `24` with `ARD-10`, **`25` with `ARD-10` + `ARD-13`**); adds preset/mark API endpoints and snapshot preservation obligations. | **Approved (2026-12-21)** |
| **ARD-11** | **Private User-Created Trackers (`visibility='private'`)** | Add `trackers.visibility` (`'standard' \| 'private'`, default `'standard'`) with default-exclusion from `GET /trackers`, Overall Calendar, Dashboard widgets (`422` rejected), `Cmd/Ctrl+K`, Analytics, and Default Exports; dedicated separate calendar; `scoring_enabled=false` by default requiring explicit confirmation; log/error scrubbing; **session authentication + `hide_private_mode` + strict backend authorization (`Q7`)**. **Explicitly NOT encryption and NOT a separate security boundary** — distinct from gated AES-256-GCM Private Vault (`ARD-07` / `R-06`). | Users need low-friction UI/query separation for sensitive-topic personal habits before cryptographic vault storage is evaluated, without falsely claiming encryption at rest. | Enforces `visibility` filter across repositories/UI/exports plus log/error redaction; documents honestly in UI & docs that data sits in standard SQLite on unencrypted `ext4` (`R-06`). | **Approved (2026-12-21)** |
| **ARD-12** | **M2 vs. M3 Split, Coherent Navigation & Settings Redesign** | **M2** delivers: `0002a`/`0002b` (`11` tables total), guided Add Tracker + separate Create Workspace, `range_tiers` Rating Engine + preview API, Calendar Status Presets & Manual Date Marking, working `/calendar` (Monthly + Daily Inspector `/daily/:date` + Per-Tracker Calendar), Private user-created trackers, redesigned `/settings` with sticky Save/Discard bar & backward-compatible collapsible legacy `targets_json`, clean Dashboard onboarding, and coherent nav retiring M1 hardcoded domain routes. **M3** delivers: **52–53w Yearly GitHub Heatmap, Weekly 7-Day Matrix (`Q6`)**, interactive `dashboard_widgets` bento grid (`sm`/`md`/`lg`), and dynamic `Cmd/Ctrl+K` (standard active trackers + workspaces + date jumps only). | Keeps M2 focused and shippable while immediately resolving the M1 UX audit gaps (scrolling-off Save button, hardcoded domain links, synthetic 10-category preview). | Defers Yearly Heatmap & Weekly Matrix to M3; preserves `GET/PATCH /api/v1/settings` and `targets_json` API 100% backward-compatible; redirects legacy M1 routes to `/trackers?tab=templates`. | **Approved (2026-12-21)** |

### 14.3 Schema & API Delta Summary (`ARD-09`–`ARD-12`; See §15.3 for Canonical `25`-Table Matrix)
- **Added M2 Tables in `0002b`:** `calendar_status_presets`, `calendar_day_marks` (`ARD-10`).
- **Extended M2 Columns:** `trackers` adds `visibility`, `rating_enabled`, `rating_config_json`, `'range_tiers'` in `scoring_rule_type` CHECK, and `idx_trackers_user_vis`; `tracker_daily_summaries` adds `computed_rating` (`Numeric(8,2)`), `rating_scale_max` (`Numeric(8,2)`), and `rating_explanation_json` (`JSON`).
- **Added M2 Endpoints:** `POST /api/v1/trackers/rating-preview`, `GET/POST/PATCH/archive/reorder /api/v1/calendar/status-presets`, `GET /api/v1/calendar/marks`, `PUT/DELETE /api/v1/calendar/marks/{date}`, `PUT/DELETE /api/v1/trackers/{id}/calendar/marks/{date}`.
- **Preserved Compatibility:** `0001_initial_core_tables` and `GET/PATCH /api/v1/settings` (including `targets_json` and `version` concurrency) remain 100% intact.

---

## 15. M2 New Requirements Audit & Approved Amendments (`ARD-13`–`ARD-14`)

> **Status:** **Individually Approved (2026-12-21).**  
> **Preservation Notice:** `ARD-01`–`ARD-08`, `OD-01`–`OD-09`, and `ARD-09`–`ARD-12` remain intact and approved.

### 15.1 Audit Findings & Architectural Conflicts Identified

| # | Area | Finding / Conflict | Architectural Impact | Approved Resolution |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Local CLI vs. HTTP Email Recovery** | M1 commit `3f9f262` intentionally provides local-only CLI recovery (`backend/app/cli/recover_account.py`) with zero HTTP recovery endpoints. New requirement asks for `Forgot password?` on `/login` with Resend email delivery. | Needs isolated token table (`password_reset_tokens`), optional HTTPS provider adapter, public routes (`/forgot-password`, `/reset-password`), and strict coexistence with offline CLI. | Keep the local CLI intact as the guaranteed offline recovery path; add optional email recovery disabled by default (`EMAIL_RECOVERY_ENABLED=false`) (`ARD-13`). |
| **2** | **Local-First Principle vs. Internet Email Delivery** | Core SANKALPA operates offline on SQLite with zero external accounts. Resend requires outbound HTTPS internet access, an API key, and a verified sender domain/address. | Email recovery cannot be a mandatory dependency for booting, testing, or using SANKALPA locally. | Default `EMAIL_RECOVERY_ENABLED=false`; clearly document internet/Resend prerequisites and offline fallback behavior (`ARD-13`). |
| **3** | **Outage-Based Email Enumeration** | Returning `503` only when a real user triggers a failing Resend call would leak account existence during network/provider outages. | Must distinguish server-wide disabled state (checked before DB lookup) from per-request delivery failures (checked after DB lookup). | Return `503 EMAIL_RECOVERY_UNAVAILABLE` before DB lookup when globally disabled; when enabled, always return uniform `202 Accepted` (even on Resend/network failure) and revoke the failed token (`ARD-13`). |
| **4** | **Missing Permanent Delete Endpoints** | Prior M2 drafts only defined soft-archive (`POST .../archive`) for workspaces, categories, and trackers — no `DELETE` endpoints existed. | New requirement explicitly asks for users to create, edit, and **delete** custom trackers (and manage workspaces). | Keep **Archive** as the safe reversible default; add explicit confirmed `DELETE /trackers/{id}` (cascade + preserve immutable `tracker_score_snapshots`), `DELETE /categories/{id}` (`SET NULL`), and `DELETE /workspaces/{id}` (`409 WORKSPACE_NOT_EMPTY`, **no force delete [`Q5`]**) (`ARD-14`). |
| **5** | **Mandatory `workspace_id` Restriction** | Earlier `trackers` schema required `workspace_id NOT NULL`, forcing users to create/select a workspace before creating any standalone custom tracker. | Creates friction against unrestricted custom tracker creation. | Make `trackers.workspace_id` nullable (`FK → workspaces.id ON DELETE SET NULL`, `Q4`) plus inline workspace/category creation during Add Tracker (`ARD-14`). |
| **6** | **Custom Calendar Status Label Drift** | `tracker_daily_summaries` stored `status_key`, `status_kind`, and `status_color_token`, but lacked a label snapshot if a user later renamed/removed a custom status inside `status_config_json`. | Historical calendar tooltips could silently change or lose custom status labels. | Add `status_label_snapshot` (`String(60) NOT NULL`) and enforce deterministic custom status precedence in `recompute_daily_summary` (`ARD-14`). |
| **7** | **22-vs-24 Table-Count Discrepancy** | `AGENTS.md` (§2) and `PRODUCT_ARCHITECTURE_REVISION.md` (§11.2) referenced the approved `22`-table `ARD-01` baseline, while `DATABASE.md` (`v2.1.0-proposed`) and §14 referenced `24` tables assuming `ARD-10`. | Ambiguity risked silent drift in migration counts. | Reconciled explicitly across all 10 docs via §15.3 matrix (`22` / `23` / `24` / **`25` active approved canonical total**). |

### 15.2 Approved Amendments (`ARD-13`–`ARD-14` — Approved Individually, 2026-12-21)

| ID | Decision Topic | Approved Decision | Rationale | Consequences | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **ARD-13** | **Optional Email Password Recovery via Resend** | Add `Forgot password?` link on `/login` plus public `/forgot-password` and `/reset-password` routes (in `RESERVED_CORE_SLUGS`). Introduce `EmailProvider` protocol + `ResendEmailProvider` (`POST https://api.resend.com/emails` via **`httpx` runtime dep [`Q2`]**) in `backend/app/core/email.py`. Add isolated migration `0002a_password_reset_tokens` (`+1` table: SHA-256 hash of 256-bit `secrets.token_urlsafe(32)`, **`30`-min TTL default [`Q3`]**, configurable `10..60`, single-use `used_at_utc`, `revoked_at_utc`/`revoked_reason`). Credentials strictly in gitignored `.env` (`EMAIL_RECOVERY_ENABLED=false` default, `RESEND_API_KEY`, `RESEND_FROM_EMAIL`, `APP_PUBLIC_BASE_URL` — never request `Host`/`Origin`). Enforce anti-enumeration (`503` pre-DB when disabled; uniform `202` when enabled even on outage), atomic single-use reset consumption, full `auth_sessions` revocation, `Referrer-Policy: no-referrer` + SPA `?token=` URL strip, lightweight DB/in-process rate limiting, and explicit internet/email disclosure preserving the offline M1 CLI fallback (`recover_account.py`). | Provides modern self-service password reset without sacrificing SANKALPA's local-first offline usability, adding heavy SDK bloat, or weakening M1 security invariants. | Adds `0002a_password_reset_tokens` (`+1` table → `25` canonical total), promotes `httpx` to runtime dependency, requires strict anti-enumeration & session-revocation tests; core app remains fully usable offline. | **Approved (2026-12-21)** |
| **ARD-14** | **Complete Custom Workspace, Category & Tracker Management Lifecycle** | Keep **Archive** (`is_archived = true`) as the default reversible lifecycle operation. Add explicit confirmed permanent deletion: `DELETE /api/v1/trackers/{id}` (cascades fields/entries/summaries/per-tracker marks, cleans targeting `dashboard_widgets`, preserves immutable `tracker_score_snapshots` via `ON DELETE SET NULL` + `tracker_name_snapshot`, UI warns with entry count and recommends Archive first), `DELETE /api/v1/categories/{id}` (`SET NULL` on trackers and child subcategories), and `DELETE /api/v1/workspaces/{id}` (returns `409 WORKSPACE_NOT_EMPTY` while any tracker belongs to it — **no force deletion [`Q5`]**; cleans workspace-bound widgets when empty). Make `trackers.workspace_id` nullable (`ON DELETE SET NULL`, **`Q4`**; `tracker_categories.workspace_id` remains `NOT NULL CASCADE`), support inline "+ New Workspace" / "+ New Category" creation, add `tracker_daily_summaries.status_label_snapshot` (`String(60) NOT NULL`), enforce deterministic custom status precedence in `recompute_daily_summary`, and use upsert returning **`200 OK`** for duplicate `single_daily` `POST` (`Q8`). Scoring remains optional (`scoring_enabled=false` default) and independent. | Removes mandatory structural friction so users truly control workspaces, categories, standalone trackers, custom statuses, and cleanup without risking accidental bulk data loss or mutating score history. | Requires explicit UI confirmation modal for permanent deletes, preserves historical score immutability (`ARD-05` #4), keeps `tracker_categories` workspace-bound while freeing standalone trackers, and prevents silent status-label drift in calendar history. | **Approved (2026-12-21)** |

### 15.3 Reconciled Database Table-Count Matrix (`25` Active Approved Canonical Target)

| Matrix Row | `0001` (M1) | `0002a` (`ARD-13`) | `0002b` (Base + `ARD-10`) | `0003` (M4) | `0004` (M5) | `0005` (M6–M7) | `000x` (Gated Vault) | **Total Tables** | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ARD-01`–`ARD-08` baseline only | 5 | 0 | 8 | 3 | 1 | 4 | 1 | `22` | Superseded baseline |
| Baseline + `ARD-13` only | 5 | 1 | 8 | 3 | 1 | 4 | 1 | `23` | Reference only |
| Baseline + `ARD-10` only | 5 | 0 | 10 | 3 | 1 | 4 | 1 | `24` | Reference only |
| **Baseline + `ARD-10` + `ARD-13` (`ARD-01`–`ARD-15`)** | **5** | **1** | **10** | **3** | **1** | **4** | **1** | **`25`** | **Active Approved Target** |

> **Linear Migration Order (Unambiguous):** `0001_initial_core_tables` → `0002a_password_reset_tokens` → `0002b_configurable_platform_core` → `0003_scoring_v2_and_reflections` → `0004_gamification_events` → `0005_telemetry_and_sync` (+ decoupled gated `000x_private_vault` after independent `gocryptfs` evaluation per `Q9`). No migrations have been created or applied beyond `0001_initial_core_tables`.

---

## 16. M2 Multi-Entry Tracking & Aggregation Audit and Approved Amendment (`ARD-15` — Approved 2026-12-21)

> **Status:** **Approved (`ARD-15` & `Q10`–`Q12`, 2026-12-21).**  
> **Preservation Notice:** Approved decisions `ARD-01`–`ARD-14`, `OD-01`–`OD-09`, and `Q1`–`Q9` above remain **completely untouched**. Zero application code, migrations, or UI files have been created or modified.  
> **Table-Count Impact:** **`0` new tables** — preserves the exact approved **`25`-table canonical schema** (`11` M2 tables across linear `0001 → 0002a → 0002b`).

### 16.1 12-Requirement Audit Matrix (Existing Approved Coverage vs. Identified Gaps)

| # | New M2 Requirement | Existing Approved Coverage | Status | Identified Gap Addressed by Approved `ARD-15` |
| :-: | :--- | :--- | :---: | :--- |
| **1** | Support both `single_daily` and `multi_entry` tracker configurations | `ARD-01`, `ARD-14` / `Q8` (`trackers.entry_mode` `'single_daily' \| 'multi_entry'`, duplicate `POST` upsert `200 OK` vs `201`) | Covered | Safe `entry_mode` transition rule: `single_daily → multi_entry` approved forward-only; `multi_entry → single_daily` rejected with `409 ENTRY_MODE_CONFLICT` whenever any historical date has `> 1` entry; zero auto-delete/merge/overwrite (`Q10`). |
| **2** | Allow users to define custom typed fields for each tracker | `ARD-02` (10 typed fields, dynamic Pydantic v2 validator, exact `Decimal`; Expense, Nutrition, Study, and Water all map cleanly with zero new types) | Covered | Enrich `starter.nutrition` seed definition with manual `meal_type` (`select`), `calories` (`number`), and optional macro fields (`protein_g`, `carbs_g`, `fat_g`) — still 10 starters total. |
| **3** | Allow individual entries to be created, edited, and deleted | `ARD-01`, `M2_PLAN.md` (`POST /trackers/{id}/entries`, `GET /trackers/{id}/entries`, `PATCH /entries/{id}`, `DELETE /entries/{id}`) | Covered | Add reusable chronological `TrackerEntriesList.tsx` UI inside `/trackers/:id` and `/daily/:date` with timestamped create/edit/delete and running day totals. |
| **4** | Preserve entry timestamps and historical records | `ARD-01`, `ARCHITECTURE.md` §8.3 (`occurred_at_utc` + `record_date`, soft-archive retains history) | Covered | Explicitly preserve `occurred_at_utc` and `created_at_utc` on `PATCH` unless `occurred_at_utc` is explicitly edited; refine `idx_tracker_entries_tracker_date` to include `occurred_at_utc` for chronological scans. |
| **5** | Support configurable aggregation: `SUM`, `AVERAGE`, `MIN`, `MAX`, and `COUNT` | Partial — `tracker_fields.aggregation_mode` already allows `'sum'`, `'avg'`, `'latest'`, `'max'`, `'min'`, `'count'` | Partial | Previous schema only rolled up **one** `is_primary_metric` into `tracker_daily_summaries.aggregated_value`. Add `field_aggregates_json` (incl. `unit_snapshot`) for per-field daily stats and expose all 5 aggregations (plus `latest`) over exact Python `Decimal` via a reusable aggregation engine. |
| **6** | Support category/group-wise aggregation and daily, weekly, monthly, and custom date-range summaries | Missing — M2 only defined monthly/daily calendar views; cross-tracker analytics deferred to M5 | **Gap** | Add `GET /api/v1/trackers/{id}/aggregations` supporting `period = daily \| weekly \| monthly \| custom` (max `400` days) and dynamic `group_by_field_key` (`select`, `boolean`, `rating`, `text`, `multi_select`; explicit `uncategorized` bucket; `is_disjoint_partition` / `share_pct` / `overlap_notice`; `Q11`). |
| **7** | Allow users to enter numerical values manually without depending on external databases | `SPEC.md` §1.2 & §5, `ARD-02`, `source = 'manual'` | Covered | Reinforce in `starter.nutrition` seed and UX copy: calories, macros, expenses, study duration, and water intake are 100% manual with zero external database dependency. |
| **8** | Keep aggregation separate from the existing global scoring system | `ARD-05` #1 & #5 (`scoring_enabled = false` default), `ARD-09` (independent per-tracker rating) | Covered | Explicitly place aggregation in the tracking/summary layer (`trackers/aggregation_engine.py`), independent of both Layer 1 per-tracker ratings and Layer 2 global `v2.0.0` scoring. |
| **9** | Handle timezone and date-boundary rules consistently | Partial — `ARCHITECTURE.md` §8.3 (`UTCDateTime`, `user_settings.timezone`, persisted `record_date`, `OD-08`) | Partial | Specify exact omitted-`record_date` derivation (`occurred_at_utc.astimezone(ZoneInfo(user_settings.timezone)).date()`), naive-datetime `422` rejection, strict grouping by persisted `record_date` (no travel drift), and weekly alignment to `user_settings.week_start_day`. |
| **10** | Ensure edits and deletions correctly update derived summaries | Partial — transactional `recompute_daily_summary` & `POST /api/v1/calendar/rebuild` | Partial | Explicitly mandate dual-date recomputation when `PATCH /entries/{id}` changes `record_date` (`D1` and `D2`), and deterministic reset of `field_aggregates_json`, `aggregated_value`, `completion_ratio`, and `computed_rating` when deleting the final entry on a date (preserving `calendar_day_marks` / `daily_records` exemptions, else `unlogged`). |
| **11** | Do not silently change historical data when tracker configurations are modified | Partial — `field_key` immutability, `field_type` lock, soft-archive, forward-only scoring | Partial | Extend forward-only policy explicitly to `unit`, `currency_code`, `aggregation_mode`, `is_primary_metric`, `validation_json`, `status_config_json`, `rating_config_json`, and `entry_mode` (`409` on unsafe downgrade); capture `unit_snapshot`; never silently reinterpret historical entries; preserve untouched legacy values read-only during partial historical edits. |
| **12** | Design as a reusable engine rather than separate hardcoded Expense and Nutrition modules | `ARD-01`, `ARD-04`, `ARD-12` | Covered | All 4 examples (Expense, Nutrition, Study, Water) run on the exact same `trackers` + `tracker_fields` + `tracker_entries` + `tracker_daily_summaries` + `aggregation_engine.py` + `TrackerEntriesList`/`TrackerAggregationSummary` components with zero domain-specific tables, routes, or pages. |

### 16.2 Approved Amendment (`ARD-15` — Approved 2026-12-21)

| ID | Decision Topic | Approved Decision | Rationale | Consequences | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **ARD-15** | **Flexible Multi-Entry Tracking & Reusable Aggregation Engine** | Keep the `25`-table hybrid schema (`11` M2 tables, `0` new tables) and add one additive JSON column `tracker_daily_summaries.field_aggregates_json` plus refined chronological index `idx_tracker_entries_tracker_date (user_id, tracker_id, record_date, occurred_at_utc)` inside `0002b_configurable_platform_core`. Implement a reusable, domain-agnostic `backend/app/modules/trackers/aggregation_engine.py` exposed via `GET /api/v1/trackers/{id}/aggregations` supporting exact Python `Decimal` `SUM`/`AVG`/`MIN`/`MAX`/`COUNT` (plus `latest`; **zero floating-point arithmetic** for currency or numeric aggregation), strict unit & aggregation-mode compatibility validation (`422 INCOMPATIBLE_AGGREGATION_MODE`), `daily`/`weekly` (`week_start_day`)/`monthly`/`custom` (`<= 400` days) deterministic reports grouped strictly by persisted `record_date`, and dynamic `group_by_field_key` (`uncategorized` bucket preserved; `is_disjoint_partition`, `share_pct`, and `overlap_notice` per `Q11`). Enforce omitted-`record_date` timezone derivation, naive-datetime rejection (`422`), timestamp preservation on `PATCH`, dual-date recompute on cross-date edits, last-entry delete summary reset, empty-period `null` semantics (`Q12`), forward-only config evolution with `unit_snapshot` (never silently reinterpreting historical entries; `409 ENTRY_MODE_CONFLICT` on `multi_entry → single_daily` when multi-entry days exist per `Q10`), strict `user_id` ownership & `ARD-11` private tracker authorization, and strict separation from both per-tracker ratings (`ARD-09`) and global `v2.0.0` scoring (`ARD-05`). Add reusable `TrackerEntriesList.tsx` and `TrackerAggregationSummary.tsx` UI components; keep Expense (`starter.financial_discipline`) and Nutrition (`starter.nutrition`, enriched with manual `meal_type`, `calories`, and optional macros) strictly as configurable templates, never hardcoded modules. | Delivers full Expense, Nutrition, Study, Water, and custom multi-entry workflows cleanly through one reusable engine with exact decimal math, honest missing-data handling, deterministic testable reporting, and zero hardcoded domain modules or extra tables. | Adds 1 nullable/default-`{}` JSON column on `tracker_daily_summaries`, 1 refined composite index on `tracker_entries`, 1 read-only aggregation endpoint, 1 backend service module, 2 reusable UI components, and dedicated edge-case tests; preserves `0001 → 0002a → 0002b`, `11` M2 tables, and `25` canonical tables unchanged. | **Approved (2026-12-21)** |

### 16.3 Schema, API Delta, Implementation Requirements & Resolved Decisions (`Q10`–`Q12`)

- **Table-Count Confirmation:** **`0` new tables added.** Active canonical schema remains **`25` tables** (`5` M1 + `1` `0002a` + `10` `0002b` = `11` M2 tables + `3` M4 + `1` M5 + `4` M6–M7 + `1` gated Vault).
- **Additive `0002b` Refinements (`Approved ARD-15`):**
  - `tracker_daily_summaries.field_aggregates_json` (`JSON`, nullable / default `{}`): per-field daily stats `{field_key: {mode, unit_snapshot, value, sum, avg, min, max, count, latest}}` using exact `Decimal` strings (100% rebuildable via `POST /api/v1/calendar/rebuild`).
  - `tracker_entries` index refinement: `idx_tracker_entries_tracker_date (user_id, tracker_id, record_date, occurred_at_utc)`.
  - `starter.nutrition` seed enrichment (still `10` `system_starter` templates total): manual `meal_type` (`select`: breakfast/lunch/snacks/dinner), `calories` (`number`, `kcal`, `sum`), optional `protein_g`/`carbs_g`/`fat_g` (`number`, `g`, `sum`).
- **New Read-Only API Endpoint (`Approved ARD-15`):** `GET /api/v1/trackers/{id}/aggregations?period=&from=&to=&fields=&aggregation=&group_by_field_key=` (honors `user_id` ownership and `ARD-11` privacy isolation — owner-only for `visibility='private'`, never aggregated into cross-tracker overall views).
- **Mandatory Additional Implementation Requirements (`ARD-15`):**
  1. Preserve exact `Decimal` arithmetic for financial and numerical values — **never** use floating-point arithmetic (`float` or SQLite `REAL`) for currency or numeric aggregation.
  2. Validate numeric field units (`unit <= 20` chars; `currency` ISO 4217 code match; never silently sum mismatched units/currencies) and aggregation-mode compatibility (`422 INCOMPATIBLE_AGGREGATION_MODE`: `sum`/`avg`/`min`/`max` restricted to `number`, `duration`, `currency`, `rating`; non-numeric types allow `count`/`latest` only).
  3. Changing a field's configuration (`unit`, `currency_code`, `aggregation_mode`, `is_primary_metric`, `validation_json`, `status_config_json`, `rating_config_json`) applies forward-only and **never silently reinterprets historical entries**.
  4. Aggregation results enforce strict `user_id` ownership (`404` on cross-user IDs), `ARD-11` private tracker authorization, and consistent timezone/date-boundary rules (`record_date`, `ZoneInfo(user_settings.timezone)`, `week_start_day`).
  5. Weekly/monthly/custom reports are **deterministic and testable** (ascending period order, deterministic group order with `group_key` tie-breaker, explicit `uncategorized` bucket, exact `Decimal` `ROUND_HALF_UP`).
  6. Preserve the existing **`25`-table canonical schema** and **`11` M2 tables** (`0` new tables).
  7. Keep Expense (`starter.financial_discipline`) and Nutrition (`starter.nutrition`) strictly as **configurable tracker templates**, not hardcoded application modules.

| ID | Resolved Decision (`ARD-15`) | Approved Terms | Status |
| :---: | :--- | :--- | :---: |
| **Q10** | `entry_mode` transitions | Approve `single_daily → multi_entry` forward-only. Reject `multi_entry → single_daily` with **`409 ENTRY_MODE_CONFLICT`** whenever any date contains `> 1` entry. Never automatically delete, merge, or overwrite historical entries. | **Approved (2026-12-21)** |
| **Q11** | `group_by_field_key` behavior | Allow single-valued fields (`select`, `boolean`, `rating`, `text`) as disjoint partitions (`is_disjoint_partition: true`, `share_pct` sums to `100.00%`). Allow `multi_select` tag attribution as non-disjoint partitions (**`is_disjoint_partition: false`, `share_pct: null`**) with an explicit API `overlap_notice` and UI disclosure stating that group totals may overlap and **must not be added together** as independent categories. | **Approved (2026-12-21)** |
| **Q12** | Empty/unlogged period bucket values | Return **`has_entries: false`, `entry_count: 0`, `count: 0`, and `sum/avg/min/max: null`**. An explicitly entered numerical zero (e.g., `0.00` expense or `0 kcal`) remains a valid logged entry (`has_entries: true`, `entry_count: 1`, `count: 1`, `sum: "0.00"`) and must never be confused with missing data. | **Approved (2026-12-21)** |

### 16.4 Final `ARD-15` Clarification — Universal Tracking Modes (`manual_input` & `yes_no`)

> **Impact on Approved Decisions:** Strictly additive clarification under **`ARD-15`** — reverses **zero** approved `ARD-01`–`ARD-15` or `Q1`–`Q12` decisions and adds **`0` new tables** (preserving `25` canonical / `11` M2 tables).

- **Two Fundamental Domain-Agnostic Modes (Orthogonal to `entry_mode`):** Every user-created tracker (including all starter templates: Expense, Nutrition, Fitness, Study, etc. — zero hardcoded domain modules) selects one of two fundamental tracking modes:
  1. **Manual Input (`manual_input`, default):** Users enter typed values across the 10 `ARD-02` field types, optionally multiple entries/day (`entry_mode`), with compatible aggregations (`SUM`/`AVG`/`MIN`/`MAX`/`COUNT`/`latest`) and optional non-forcing reference target (`target_config_json = NULL` or `{"kind": "reference_target", ..., "auto_evaluate_status": false}`).
  2. **Yes/No (`yes_no`):** Supports two discriminated declarative subtypes under `tracking_mode = 'yes_no'` (zero `eval()` or arbitrary user code; zero hardcoded thresholds):
     - **`simple_binary` (no numeric target required):** `target_config_json = NULL` (uses `tracker.name` as prompt) **or** `{"kind": "simple_binary", "condition_label"?: "..."}` — forbids `operator`/`target_value`/`unit` (`422 INVALID_TARGET_CONFIG`). Example: *"Did I work out today?"*
     - **`threshold_condition`:** `{"kind": "threshold_condition", "operator": "lt"|"lte"|"gt"|"gte"|"eq"|"neq", "target_value": DecimalString, "unit": str (<=20 chars; ISO 4217 for currency), "condition_label"?: "..."}` — requires `operator`, exact `Decimal` `target_value`, and `unit` (`422 INVALID_TARGET_CONFIG`). Examples only: *"Screen time below 50 min?"*, *"Expenses below ₹150?"*.
- **Minimal Justified Schema Additions in `0002b` (`0` New Tables, `4` Additive Columns — No Extra Columns):**
  1. `trackers.tracking_mode` (`String(20) NN DEFAULT 'manual_input'`, `CK IN ('manual_input','yes_no')`) — separates tracking paradigm from `entry_mode`.
  2. `trackers.target_config_json` (`JSON`, **nullable** for `simple_binary` `yes_no` and default `manual_input`; discriminated `kind`: `simple_binary` | `threshold_condition` | `reference_target`) — separates target config from `scoring_config_json`, `rating_config_json`, `status_config_json`, and `validation_json`.
  3. `tracker_entries.target_snapshot_json` (`JSON`, nullable) — freezes **only** target configuration and evaluation metadata (`{tracking_mode, kind, operator?, target_value?, unit?, condition_label?}`) at log time (**never** `observed_value`). Future target edits or switching `simple_binary` ↔ `threshold_condition` apply forward-only and never silently reinterpret historical entries.
  4. `tracker_daily_summaries.status_source` (`String(20) NN DEFAULT 'unlogged'`, `CK IN ('entry','manual_mark','exemption','unlogged')`) — cleanly distinguishes **Achieved** (`entry` + `complete`), **Not Achieved** (`entry` + `missed`), **Mixed / Partial** (`entry` + `partial`), **Manually Marked** (`manual_mark`), and **Unlogged** (`unlogged` `#1F2631`, never treated as `not_achieved`) *(plus `exemption` + `neutral` for rest/sick/travel)*.
- **Verified Storage Correction (`values_json` vs `target_snapshot_json`):**
  - Actual `observed_value` (`Decimal` string) and `evaluation_source` (`'direct_answer' | 'observed_value'`) are stored alongside `achieved: bool` inside **`tracker_entries.values_json`** — **never** inside `target_snapshot_json`.
  - `tracker_entries.target_snapshot_json` stores **frozen target configuration and evaluation metadata only**.
  - `tracker_entries.primary_boolean_value` remains the canonical evaluated outcome (`true` / `false`).
  - Editing `observed_value` via `PATCH /entries/{id}` re-evaluates `achieved` and `primary_boolean_value` strictly against the entry's **frozen `target_snapshot_json`** (never a newer edited tracker target).
- **Zero Columns Added to `tracker_fields`:** `yes_no` reuses one canonical boolean field (`field_key = 'achieved'`, `field_type = 'boolean'`, `is_required = true`, `is_primary_metric = true`, `aggregation_mode = 'latest'` or `'count'`) plus optional notes/context fields. Reserved keys `achieved`, `observed_value`, and `evaluation_source` cannot be shadowed by user-defined custom fields on `yes_no` trackers (`422 RESERVED_FIELD_KEY`).
- **Single-Authoritative-Outcome XOR Rule:**
  - `simple_binary` `yes_no`: accepts `values_json.achieved: bool` only (`evaluation_source = 'direct_answer'`); rejects any `observed_value` (**`422 OBSERVED_VALUE_UNSUPPORTED`**).
  - `threshold_condition` `yes_no`: **strict XOR** — accepts **either** `values_json.achieved: bool` alone (`evaluation_source = 'direct_answer'`) **or** `values_json.observed_value: DecimalString` alone (`evaluation_source = 'observed_value'`; server computes `achieved` + `primary_boolean_value` declaratively via exact `Decimal`, zero `eval()`). Sending both returns **`422 AMBIGUOUS_TARGET_INPUT`**.
  - `manual_input`: typed `values_json` fields are authoritative; optional `reference_target` (`auto_evaluate_status: false`) never writes `primary_boolean_value` or forces `missed`.
- **Deterministic Multi-Entry `yes_no` Rollup (`entry_mode = 'multi_entry'`):** Every `POST` inserts a distinct timestamped `tracker_entries` row (`201 Created`) — never silently overwrites earlier same-day answers. For `N = entry_count`, `A = count(achieved=true)`, `F = count(achieved=false)`: `N == 0` → `unlogged`; `A == N` → `complete`/`achieved` (`1.0000`); `F == N` → `missed`/`not_achieved` (`0.0000`); conflicting `A > 0` & `F > 0` → default `multi_entry_conflict_policy = 'partial'` (`status_source='entry'`, `status_kind='partial'`, `status_key='mixed_achieved'`, `completion_ratio = Decimal(A)/Decimal(N)` `ROUND_HALF_UP`, 4 dp; optional declarative override in `status_config_json`: `'all_achieved'` | `'any_achieved'` | `'latest'`). `field_aggregates_json['achieved']` records `{count: N, achieved_count: A, not_achieved_count: F, achievement_rate, latest}`.
- **API, Compatibility & Privacy Guardrails:** `POST /trackers` enforces valid subtype config (`422 INVALID_TARGET_CONFIG`); `PATCH /trackers/{id}` locks `tracking_mode` once entries exist (**`409 TRACKING_MODE_LOCKED`**). **`ARD-09`:** `yes_no` trackers permit only `binary` rating rule (`422 INCOMPATIBLE_RATING_RULE` for numeric-only rules); mixed `multi_entry` `yes_no` days compute proportional exact `Decimal` rating `scale_min + (A/N) * (scale_max - scale_min)` with `rating_explanation_json`. **`ARD-10`:** `calendar_day_marks` overrides display with `status_source = 'manual_mark'` without mutating entries. **`ARD-11`:** `core/logging.py` & `core/errors.py` scrub `target_config_json`, `target_snapshot_json`, and `condition_label` alongside `notes`, `values_json`, and private tracker titles/descriptions. **`ARD-15` Aggregation:** `yes_no` supports `count`/`latest`/`achieved_count`/`not_achieved_count`/`achievement_rate` (rejects `sum`/`avg`/`min`/`max` w/ `422 INCOMPATIBLE_AGGREGATION_MODE`) and does **not** silently aggregate `values_json.observed_value` as a numeric metric. Logically decoupled from rating (`ARD-09`) and global `v2.0.0` scoring (`ARD-05`).
