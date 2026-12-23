# DATABASE.md — SANKALPA Relational Database Schema

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Schema Version:** 2.2.0 (**Approved `ARD-01`–`ARD-15`, 2026-12-21**)  
> **Total Tables:** **`25` Approved Canonical Tables** (`22` `ARD-01`–`ARD-08` baseline + `2` `ARD-10` + `1` `ARD-13`) — see §1.1 matrix  
> **Databases:** SQLite 3 (WAL mode, initial) → PostgreSQL 16+ (future multi-user)  
> **Last Updated:** 2026-12-23 *(M5 migration `0004_gamification_events` verified on `milestone/m5-analytics-gamification`: `20` active tables, `25` canonical target)*  
> **Note on Superseded M0 Baseline:** M0 bespoke domain tables (`study_sessions`, `study_tasks`, `meals`, `hydration_logs`, `workouts`, `sleep_records`, `body_metrics`, `expenses`, `budgets`, `habits`, `habit_logs`, `goals`, `goal_logs`, `category_scores`) were **never migrated in M1** and are cleanly superseded by the approved `ARD-01` hybrid platform schema below. The 5 tables created in M1 migration `0001_initial_core_tables` are preserved untouched.

---

## 1. Relational Design Principles

1. **Hybrid Relational Core (`ARD-01`):** Relational tables govern schema (`tracker_fields`), hierarchy (`workspaces`, `tracker_categories`), templates (`tracker_templates`), widget layout (`dashboard_widgets`), and fast indexes (`tracker_daily_summaries`). Entry payloads live atomically inside `tracker_entries.values_json`, validated strictly at runtime against `tracker_fields`.
2. **SQLAlchemy 2.0 Portable Types:** Every column compiles cleanly across SQLite 3 and PostgreSQL 16+:
   - `Uuid` → SQLite `CHAR(36)` / PostgreSQL `UUID`
   - `UTCDateTime` (`DateTime(timezone=True)`) → SQLite ISO-8601 UTC `TEXT` / PostgreSQL `TIMESTAMPTZ` (rejects naive datetimes)
   - `Numeric(p, s)` → SQLite `NUMERIC` (Python `Decimal`) / PostgreSQL `NUMERIC(p, s)` — never `float` for money, nutrition, or scores
   - `JSON` → SQLite `TEXT` (JSON-serialized) / PostgreSQL `JSON`
   - `Date` → SQLite `YYYY-MM-DD TEXT` / PostgreSQL `DATE`
3. **Strict DB + API Tenant & Cross-FK Isolation:** Every tenant table carries `user_id NOT NULL FK -> users.id ON DELETE CASCADE` (exceptions: `users`, `scoring_formula_versions`, and global `system_starter` rows in `tracker_templates`). Repository queries filter `.where(Model.user_id == current_user_id)` **and** services verify that every referenced FK (`workspace_id`, `category_id`, `parent_category_id`, `tracker_id`, widget targets) belongs to `current_user_id`.
4. **Standard Audit & Concurrency Columns:** Mutable entities include `created_at_utc`, `updated_at_utc`, and `version` (`INTEGER NOT NULL DEFAULT 1`) for optimistic concurrency (`409 VERSION_CONFLICT`) and future sync.
5. **SQLite Connection Pragmas (Mandatory on Every Connection):**
   ```sql
   PRAGMA foreign_keys = ON;
   PRAGMA journal_mode = WAL;
   PRAGMA busy_timeout = 5000;
   PRAGMA synchronous = NORMAL;
   ```

### 1.1 Reconciled Table Inventory & Approval Matrix (`25` Active Approved Canonical Tables)

| Migration | Milestone | `ARD-01`–`08` Base | Approved Additions | Total Count | Tables |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `0001_initial_core_tables` *(applied, untouched)* | M1 | 5 | 0 | 5 | `users`, `auth_sessions`, `user_settings`, `daily_records`, `scoring_formula_versions` *(seeds `v1.0.0`)* |
| `0002a_password_reset_tokens` *(isolated)* | M2 | 0 | `+1` (`ARD-13`) | 1 | `password_reset_tokens` *(Approved `ARD-13`)* |
| `0002b_configurable_platform_core` | M2 | 8 | `+2` (`ARD-10`) | 10 | **Base (8):** `workspaces`, `tracker_categories`, `trackers`, `tracker_fields`, `tracker_entries`, `tracker_daily_summaries`, `tracker_templates` *(seeds 10 starters)*, `dashboard_widgets` · **Added (2, `ARD-10`):** `calendar_status_presets`, `calendar_day_marks` |
| `0003_scoring_v2_and_reflections` | M4 | 3 | 0 | 3 | `daily_scores`, `tracker_score_snapshots`, `reflections` *(+ additive `user_settings.scoring_min_coverage_pct` + `v2.0.0` seed)* |
| `0004_gamification_events` | M5 | 1 | 0 | 1 | `gamification_events` |
| `0005_telemetry_and_sync` | M6–M7 | 4 | 0 | 4 | `sync_devices`, `sync_batches`, `tracked_apps`, `app_usage` |
| `000x_private_vault` *(gated on `ARD-07` / `R-06`)* | Gated | 1 | 0 | 1 | `private_vault_entries` *(strictly isolated: FK only to `users.id`)* |
| **Total** | — | **22** | **`+3`** | **25** | — |

| Historical Matrix Row | M2 Tables Created | Total Schema Tables | Status |
| :--- | :---: | :---: | :---: |
| `ARD-01`–`ARD-08` baseline only | `8` (`0002b`) | `22` | Superseded historical baseline |
| Baseline + `ARD-13` only | `9` (`1` in `0002a` + `8` in `0002b`) | `23` | Reference only |
| Baseline + `ARD-10` only | `10` (`0002b`) | `24` | Reference only |
| **Baseline + `ARD-10` + `ARD-13` (`ARD-01`–`ARD-15`)** | **`11` (`1` in `0002a` + `10` in `0002b`)** | **`25`** | **Active Approved Target (2026-12-21)** |

---

## 2. Entity-Relationship Diagram (All 25 Approved Canonical Tables)

```mermaid
erDiagram
    users ||--|| user_settings : configures
    users ||--o{ auth_sessions : authenticates
    auth_sessions ||--o| auth_sessions : rotates_to
    users ||--o{ password_reset_tokens : resets_password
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
    users ||--o{ tracker_entries : logs
    users ||--o{ tracker_daily_summaries : views
    users ||--o{ calendar_status_presets : defines_presets
    users ||--o{ calendar_day_marks : marks_dates
    calendar_status_presets ||--o{ calendar_day_marks : styles_mark
    trackers ||--o{ calendar_day_marks : marks_tracker_date
    users ||--o{ tracker_templates : saves
    users ||--o{ dashboard_widgets : arranges
    users ||--o{ daily_scores : earns
    scoring_formula_versions ||--o{ daily_scores : calculates
    daily_scores ||--|{ tracker_score_snapshots : breaks_down
    trackers ||--o{ tracker_score_snapshots : scored_in
    users ||--o{ tracker_score_snapshots : owns_snapshot
    users ||--o{ reflections : writes
    users ||--o{ gamification_events : unlocks
    users ||--o{ sync_devices : pairs
    users ||--o{ sync_batches : uploads
    users ||--o{ tracked_apps : classifies
    tracked_apps ||--o{ app_usage : logs_usage
    sync_devices ||--o{ app_usage : reports
    sync_devices ||--o{ sync_batches : submits
    users ||--o{ private_vault_entries : isolates
```

> **Structural Isolation Guarantee:** `private_vault_entries` links **only** to `users.id` — zero foreign keys to `password_reset_tokens`, `workspaces`, `tracker_categories`, `trackers`, `tracker_fields`, `tracker_entries`, `tracker_daily_summaries`, `calendar_status_presets`, `calendar_day_marks`, `tracker_templates`, `dashboard_widgets`, `daily_scores`, `tracker_score_snapshots`, or `reflections`.

---

## 3. Detailed Table Specifications (25 Approved Canonical Tables)

Notation: `PK` = Primary Key, `FK` = Foreign Key, `UQ` = Unique, `NN` = NOT NULL, `CK` = Check Constraint. Constraint names follow `backend/app/models/base.py` `NAMING_CONVENTION`.

### 3.1 M1 Core Foundation (`0001_initial_core_tables` — Preserved Untouched)

#### 1. `users`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `email` | `String(255)` | `UQ`, `NN` | Lowercased email / local username alias |
| `display_name` | `String(120)` | `NN` | User display name |
| `password_hash` | `String(255)` | `NN` | Argon2id PHC string |
| `is_active` | `Boolean` | `NN DEFAULT true` | Account status |
| `role` | `String(20)` | `NN DEFAULT 'user'`, `CK IN ('user','admin')` | Role |
| `last_login_at_utc` | `UTCDateTime` | nullable | Security audit |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |

#### 2. `auth_sessions`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Owning user |
| `family_id` | `Uuid` | `NN` | Rotation lineage for reuse revocation |
| `token_hash` | `String(64)` | `UQ`, `NN` | SHA-256 hex digest of opaque refresh token |
| `replaced_by_session_id` | `Uuid` | `FK → auth_sessions.id SET NULL`, nullable | Rotated successor |
| `user_agent` / `ip_address` | `String(255)` / `String(64)` | nullable | Diagnostics |
| `created_at_utc` / `last_used_at_utc` / `expires_at_utc` | `UTCDateTime` | `NN` | UTC lifecycle |
| `revoked_at_utc` | `UTCDateTime` | nullable | Set on rotate/revoke |
| `revoked_reason` | `String(40)` | nullable, `CK IN ('rotated','logout','reuse_detected','password_changed','admin_revoked','expired')` | Audit reason |
- **Indexes:** `idx_auth_sessions_family (family_id)`, `idx_auth_sessions_user_active (user_id, revoked_at_utc, expires_at_utc)`

#### 3. `user_settings`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `user_id` | `Uuid` | `PK`, `FK → users.id CASCADE` | 1:1 with `users` |
| `timezone` | `String(64)` | `NN DEFAULT 'Asia/Kolkata'` | Valid IANA timezone |
| `currency` | `String(3)` | `NN DEFAULT 'INR'` | ISO 4217 code |
| `week_start_day` | `Integer` | `NN DEFAULT 1`, `CK (0..6)` | `1` = Monday |
| `targets_json` | `JSON` | `NN` | Editable starting targets (preserved for backward compatibility) |
| `active_formula_version` | `String(20)` | `NN DEFAULT 'v1.0.0'` | Updated to `'v2.0.0'` opt-in in M4 |
| `scoring_missing_policy` | `String(30)` | `NN DEFAULT 'normalize_active'`, `CK IN ('normalize_active','neutral_baseline','zero_unlogged')` | Default `'normalize_active'` (`OD-05`) |
| `scoring_min_coverage_pct` *(added in `0003`)* | `Numeric(5, 2)` | `NN DEFAULT 50.00`, `CK (0..100)` | Configurable valid-day threshold (`ARD-05`) |
| `gamification_enabled` *(added in `0004`)* | `Boolean` | `NN DEFAULT true` | Optional toggle to pause new XP/achievement grants without altering historical ledger |
| `hide_private_mode` | `Boolean` | `NN DEFAULT false` | Hides `/vault` from nav |
| `vault_enabled` | `Boolean` | `NN DEFAULT false` | Vault passcode status |
| `vault_passcode_hash` | `String(255)` | nullable | Separate Argon2id verifier |
| `vault_kdf_salt` | `LargeBinary(32)` | nullable | KDF salt for AES-256-GCM key |
| `vault_autolock_seconds` | `Integer` | `NN DEFAULT 300`, `CK (30..3600)` | Auto-lock TTL |
| `vault_include_restraint_signal` | `Boolean` | `NN DEFAULT false` | **OFF by default** (`OD-07`) |
| `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

#### 4. `daily_records`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local logical date `YYYY-MM-DD` |
| `day_timezone` | `String(64)` | `NN` | Active IANA tz on that date |
| `is_rest_day` | `Boolean` | `NN DEFAULT false` | Exemption flag |
| `is_sick_or_travel_day` | `Boolean` | `NN DEFAULT false` | Context/exemption flag |
| `zero_spend_confirmed` | `Boolean` | `NN DEFAULT false` | Explicit zero-spend marker |
| `day_plan_created_at_utc` | `UTCDateTime` | nullable | Morning plan timestamp |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `uq_daily_records_user_date (user_id, record_date)` · **Index:** `idx_daily_records_user_date (user_id, record_date)`

#### 5. `scoring_formula_versions`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `version` | `String(20)` | `PK` | `'v1.0.0'` (M1, untouched), `'v2.0.0'` (M4 seed) |
| `name` | `String(120)` | `NN` | Formula title |
| `description` | `Text` | `NN` | Change summary |
| `rubric_definition_json` | `JSON` | `NN` | Declarative formula specification |
| `is_deprecated` | `Boolean` | `NN DEFAULT false` | Forward deprecation flag |
| `released_at_utc` | `UTCDateTime` | `NN` | UTC |

---

### 3.1b Optional Email Password Recovery (`0002a_password_reset_tokens` — *Approved `ARD-13`*)

#### 5b. `password_reset_tokens` *(Approved `ARD-13`, 2026-12-21)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Owning user |
| `token_hash` | `String(64)` | `UQ`, `NN` | SHA-256 hex digest of 256-bit `secrets.token_urlsafe(32)` — **never** raw token |
| `created_at_utc` | `UTCDateTime` | `NN` | Issue instant (UTC) |
| `expires_at_utc` | `UTCDateTime` | `NN` | Expiry instant (UTC; default **`+30 min` [`Q3`]**, configurable `10..60`) |
| `used_at_utc` | `UTCDateTime` | nullable | Set atomically on single-use reset consumption |
| `revoked_at_utc` | `UTCDateTime` | nullable | Set on supersede, delivery failure, password change, or expiry sweep |
| `revoked_reason` | `String(40)` | nullable, `CK IN ('superseded','password_changed','delivery_failed','expired')` | Audit reason |
| `requested_ip` | `String(64)` | nullable | Diagnostic / rate-limit telemetry |
| `requested_user_agent` | `String(255)` | nullable | Diagnostic context |
- **Index:** `idx_password_reset_tokens_user_active (user_id, used_at_utc, revoked_at_utc, expires_at_utc)`
- **Note:** Resetting login password does **not** reset or unlock the separate Private Vault passcode (`ARD-07`).

---

### 3.2 Configurable Platform Core (`0002b_configurable_platform_core` — M2)

#### 6. `workspaces` *(User-Created Modules)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `slug` | `String(80)` | `NN` | URL-safe `/w/:slug`; reserved core slugs rejected |
| `name` | `String(80)` | `NN` | Display name |
| `description` | `String(280)` | nullable | Optional summary |
| `icon` | `String(40)` | `NN DEFAULT 'folder'` | Whitelisted Lucide icon key |
| `color_token` | `String(24)` | `NN DEFAULT 'indigo'` | Whitelisted token or validated `#RRGGBB` |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Sidebar order |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive preserves history |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `uq_workspaces_user_slug (user_id, slug)` · **Index:** `idx_workspaces_user_order (user_id, is_archived, sort_order)`

#### 7. `tracker_categories` *(Categories + Max 1-Level Subcategories — `ARD-03`)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `workspace_id` | `Uuid` | `FK → workspaces.id CASCADE`, `NN` | Verified same `user_id` (categories always belong to a workspace) |
| `parent_category_id` | `Uuid` | `FK → tracker_categories.id SET NULL`, nullable | Max depth 1; same `user_id` + `workspace_id`; cycles rejected |
| `name` | `String(80)` | `NN` | Label |
| `icon` | `String(40)` | `NN DEFAULT 'tag'` | Whitelisted Lucide icon key |
| `color_token` | `String(24)` | `NN DEFAULT 'slate'` | Whitelisted token or `#RRGGBB` |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Display order |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Index:** `idx_tracker_categories_ws (user_id, workspace_id, parent_category_id, sort_order)`

#### 8. `trackers` *(Custom Tracker Definitions)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `workspace_id` | `Uuid` | `FK → workspaces.id SET NULL`, nullable *(Approved `ARD-14` / `Q4`)* | Verified same `user_id` when set; nullable allows standalone trackers without mandatory workspace |
| `category_id` | `Uuid` | `FK → tracker_categories.id SET NULL`, nullable | Verified same `user_id` & `workspace_id` |
| `template_key` | `String(64)` | nullable | Provenance (overlap check for scoring) |
| `name` | `String(100)` | `NN` | Display name |
| `description` | `String(400)` | nullable | Purpose/guidance |
| `icon` | `String(40)` | `NN DEFAULT 'activity'` | Whitelisted Lucide icon key |
| `color_token` | `String(24)` | `NN DEFAULT 'indigo'` | Whitelisted token or `#RRGGBB` |
| `entry_mode` | `String(20)` | `NN`, `CK IN ('single_daily','multi_entry')` | 1/day upsert vs multi-entry log (orthogonal to `tracking_mode`) |
| `tracking_mode` *(Approved `ARD-15` Clarification)* | `String(20)` | `NN DEFAULT 'manual_input'`, `CK IN ('manual_input','yes_no')` | Fundamental universal mode: typed manual entry vs declarative yes/no target achievement (locked once entries exist: `409 TRACKING_MODE_LOCKED`) |
| `target_config_json` *(Approved `ARD-15` Clarification)* | `JSON` | nullable | Nullable for `simple_binary` `yes_no` (`NULL` or `{"kind":"simple_binary","condition_label"?}`) and default `manual_input`; required `{"kind":"threshold_condition","operator":"lt"|"lte"|"gt"|"gte"|"eq"|"neq","target_value":DecimalString,"unit","condition_label"?}` for threshold-based `yes_no`; optional non-forcing `{"kind":"reference_target",...,"auto_evaluate_status":false}` for `manual_input`; zero `eval()` |
| `schedule_json` | `JSON` | `NN` | `daily`, `weekdays`, `weekly_target`, `flexible` |
| `status_config_json` | `JSON` | `NN` | Custom labels, colors, thresholds mapped to 5 `status_kind` buckets |
| `show_in_calendar` | `Boolean` | `NN DEFAULT true` | Independent of scoring |
| `visibility` *(Approved `ARD-11`)* | `String(20)` | `NN DEFAULT 'standard'`, `CK IN ('standard','private')` | `'private'` excluded from default lists, Overall Calendar, Dashboard (`422`), `Cmd/Ctrl+K`, Analytics, Default Exports *(session auth + `hide_private_mode` + backend authz — NOT encryption or a separate security boundary, `Q7`)* |
| `rating_enabled` *(Approved `ARD-09`)* | `Boolean` | `NN DEFAULT false` | Independent per-tracker rating toggle (works with `scoring_enabled = false`) |
| `rating_config_json` *(Approved `ARD-09`)* | `JSON` | nullable | Declarative rating rule (`range_tiers`, `scale_min`, `scale_max`, `tiers[]`, etc.); zero `eval()` |
| `scoring_enabled` | `Boolean` | `NN DEFAULT false` | Opt-in contribution (`ARD-05`); forced `false` on private tracker creation |
| `scoring_weight` | `Numeric(6, 2)` | `NN DEFAULT 10.00`, `CK >= 0` | Relative weight |
| `scoring_rule_type` | `String(30)` | nullable, `CK IN ('binary','threshold_linear','cap_decay','target_band','scale_linear','checklist_ratio','range_tiers','composite_weighted')` | 8 whitelisted declarative rules incl. `range_tiers` (Approved `ARD-09`; zero `eval()`) |
| `scoring_config_json` | `JSON` | nullable | Editable rule params |
| `connector_key` | `String(40)` | nullable | Optional M6 telemetry binding (e.g., `'android_app_usage'`) |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Order inside workspace |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Non-destructive soft archive |
| `archived_at_utc` | `UTCDateTime` | nullable | Audit timestamp |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Indexes:** `idx_trackers_user_ws (user_id, workspace_id, is_archived, sort_order)`, `idx_trackers_user_scoring (user_id, scoring_enabled, is_archived)`, `idx_trackers_user_vis (user_id, visibility, is_archived)`

#### 9. `tracker_fields` *(Relational Field Definitions — Validates Every Entry Payload)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `tracker_id` | `Uuid` | `FK → trackers.id CASCADE`, `NN` | Verified same `user_id` |
| `field_key` | `String(64)` | `NN` | Immutable `snake_case` key once entries exist |
| `label` | `String(80)` | `NN` | Editable label |
| `field_type` | `String(20)` | `NN`, `CK IN ('boolean','number','duration','rating','checklist','text','select','multi_select','currency','time_of_day')` | Exact 10 `ARD-02` types |
| `unit` | `String(20)` | nullable | e.g., `min`, `kcal`, `g`, `ml`, `INR`; validated `<= 20` chars (`currency` ISO 4217 code match; never silently sum mismatched units/currencies per `ARD-15`) |
| `is_required` | `Boolean` | `NN DEFAULT false` | Enforced on entry write |
| `is_primary_metric` | `Boolean` | `NN DEFAULT false` | Max 1 active per tracker (partial unique index) |
| `aggregation_mode` | `String(15)` | `NN DEFAULT 'sum'`, `CK IN ('sum','avg','latest','max','min','count')` | Daily summary rollup mode; validated compatible w/ `field_type` (`422 INCOMPATIBLE_AGGREGATION_MODE`: `sum`/`avg`/`min`/`max` only for `number`, `duration`, `currency`, `rating`; non-numeric allow `count`/`latest` only per `ARD-15`) |
| `default_value_json` | `JSON` | nullable | Quick-entry prefill |
| `validation_json` | `JSON` | `NN` | Bounds, options (`<=30`), checklist items (`<=50`), lengths (`<=4000`) |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Form order |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Forward-only hide; history preserved (`0` new columns for `ARD-15` `yes_no` — reuses canonical boolean `achieved` field; reserved keys `achieved`, `observed_value`, `evaluation_source` rejected for custom fields on `yes_no` w/ `422 RESERVED_FIELD_KEY`) |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `uq_tracker_fields_tracker_key (tracker_id, field_key)` · **Partial Unique:** `uq_tracker_fields_primary_metric (tracker_id) WHERE is_primary_metric = true AND is_archived = false` · **Index:** `idx_tracker_fields_tracker (user_id, tracker_id, is_archived, sort_order)`

#### 10. `tracker_entries` *(Atomic Entry Records + Validated Typed JSON Payload)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `tracker_id` | `Uuid` | `FK → trackers.id CASCADE`, `NN` | Verified same `user_id` |
| `record_date` | `Date` | `NN` | Local logical date (`YYYY-MM-DD`) |
| `occurred_at_utc` | `UTCDateTime` | `NN` | Exact UTC event instant |
| `values_json` | `JSON` | `NN` | Validated map (`<= 32 KiB`, exact decimal strings for `number`/`currency`). On `yes_no`, stores `achieved: bool`, `evaluation_source: 'direct_answer'\|'observed_value'`, and optional `observed_value: DecimalString` *(never stored in `target_snapshot_json`)* |
| `primary_numeric_value` | `Numeric(14, 4)` | nullable | Denormalized from primary metric for fast SQL trends |
| `primary_boolean_value` | `Boolean` | nullable | Canonical evaluated boolean outcome (reused directly for `yes_no` achievement outcome) |
| `target_snapshot_json` *(Approved `ARD-15` Clarification)* | `JSON` | nullable | Freezes **only** target config & evaluation metadata `{tracking_mode, kind, operator?, target_value?, unit?, condition_label?}` at log time (**never** `observed_value`) so later target edits never silently reinterpret historical entries; editing `observed_value` re-evaluates `achieved`/`primary_boolean_value` strictly against this frozen snapshot |
| `completion_ratio` | `Numeric(5, 4)` | nullable, `CK (0..1)` | Per-entry progress ratio |
| `computed_status_key` | `String(40)` | `NN DEFAULT 'unlogged'` | Derived from `status_config_json` |
| `status_override_key` | `String(40)` | nullable | Optional user status override |
| `notes` | `Text` | nullable | `<= 4,000` chars |
| `source` | `String(20)` | `NN DEFAULT 'manual'`, `CK IN ('manual','timer','telemetry','import')` | Provenance (Android ready) |
| `client_entry_id` | `String(64)` | nullable | Idempotency key for PWA outbox / Android sync |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Partial Unique:** `uq_tracker_entries_user_client_id (user_id, client_entry_id) WHERE client_entry_id IS NOT NULL` *(SQLite/PG safe)* · **Index:** `idx_tracker_entries_tracker_date (user_id, tracker_id, record_date, occurred_at_utc)` *(extended with `occurred_at_utc` per Approved `ARD-15` for chronological scans)* · **Index:** `idx_tracker_entries_user_date (user_id, record_date)`
- **Single-Daily Upsert Rule (`Q8`, Approved 2026-12-21):** Duplicate `POST /api/v1/trackers/{id}/entries` for the same `(user_id, tracker_id, record_date)` on `entry_mode = 'single_daily'` upserts atomically and returns **`200 OK`**.
- **Timestamp & Cross-Date Recompute Rule *(Approved `ARD-15`, 2026-12-21)*:** When `record_date` is omitted on `POST`, derive via `occurred_at_utc.astimezone(ZoneInfo(user_settings.timezone)).date()`. Reject naive datetimes (`422`). `PATCH /entries/{id}` preserves `occurred_at_utc` and `created_at_utc` unless `occurred_at_utc` is explicitly updated; changing `record_date` (`D1` → `D2`) transactionally recomputes `tracker_daily_summaries` for **both** `D1` and `D2`.

#### 11. `tracker_daily_summaries` *(Materialized Calendar & Heatmap Index — Rebuildable)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `tracker_id` | `Uuid` | `FK → trackers.id CASCADE`, `NN` | Owning tracker |
| `record_date` | `Date` | `NN` | Local logical date |
| `is_scheduled` | `Boolean` | `NN` | Evaluated from `schedule_json` |
| `is_exempt` | `Boolean` | `NN DEFAULT false` | From `daily_records` exemption |
| `entry_count` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Entry count that day |
| `aggregated_value` | `Numeric(14, 4)` | nullable | Rolled-up primary numeric metric |
| `field_aggregates_json` *(Approved `ARD-15`, 2026-12-21)* | `JSON` | nullable | Default `{}`; per-field daily stats `{field_key: {mode, unit_snapshot, value, sum, avg, min, max, count, latest}}` serialized as exact `Decimal` strings (zero float for currency/numeric; `0` new tables) |
| `target_value` | `Numeric(14, 4)` | nullable | Target active at computation time |
| `completion_ratio` | `Numeric(5, 4)` | nullable, `CK (0..1)` | Normalized ratio |
| `status_key` | `String(40)` | `NN` | Custom label key |
| `status_label_snapshot` *(Approved `ARD-14`)* | `String(60)` | `NN` | Preserves custom status label in calendar history even if `status_config_json` is edited later |
| `status_kind` | `String(20)` | `NN`, `CK IN ('complete','partial','missed','neutral','unlogged')` | Canonical 5 semantic states |
| `status_source` *(Approved `ARD-15` Clarification)* | `String(20)` | `NN DEFAULT 'unlogged'`, `CK IN ('entry','manual_mark','exemption','unlogged')` | O(1) distinction of **achieved** (`entry`+`complete`), **not achieved** (`entry`+`missed`), **mixed/partial** (`entry`+`partial`, `status_key='mixed_achieved'` for conflicting `multi_entry` `yes_no` answers w/ `completion_ratio = A/N`), **manually marked** (`manual_mark`), **exemption** (`exemption`+`neutral`), and **unlogged** (`unlogged`). For `yes_no`, `field_aggregates_json['achieved']` records `{count, achieved_count, not_achieved_count, achievement_rate, latest}` |
| `status_color_token` | `String(24)` | `NN` | Resolved color token / `#RRGGBB` snapshot |
| `computed_rating` *(Approved `ARD-09`)* | `Numeric(8, 2)` | nullable | Per-tracker rating (`NULL` when unlogged/exempt/missing_field — never `0`) |
| `rating_scale_max` *(Approved `ARD-09`)* | `Numeric(8, 2)` | nullable | Active scale ceiling snapshot (e.g., `10.00`, `5.00`, `100.00`) |
| `rating_explanation_json` *(Approved `ARD-09`)* | `JSON` | nullable | Calculation trace `{status, rule_type, field_key, input_value, unit, matched_tier, rating, scale_min, scale_max, normalized_10, summary}` |
| `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Unique:** `uq_tds_user_tracker_date (user_id, tracker_id, record_date)` · **Indexes:** `idx_tds_user_date (user_id, record_date)`, `idx_tds_tracker_date (user_id, tracker_id, record_date)`

**Deterministic Rebuild Specification:** Every column of `tracker_daily_summaries` (including `field_aggregates_json` per *Approved `ARD-15`*) is strictly computed from canonical tables (`tracker_entries`, `trackers`, `tracker_fields`, `calendar_day_marks`, `daily_records`). Running `rebuild_daily_summary(user_id, tracker_id, record_date)` or `rebuild_tracker_summaries(user_id, tracker_id?, from_date, to_date)` (exposed via `POST /api/v1/calendar/rebuild`) deletes stale summary rows in range and regenerates exact rows inside one transaction. Deleting the final entry on a date resets `entry_count = 0`, `aggregated_value = NULL`, `field_aggregates_json = {}`, `completion_ratio = NULL`, and `computed_rating = NULL` while preserving explicit `calendar_day_marks` / `daily_records` exemptions (otherwise `unlogged`).

#### 12. `tracker_templates` *(10 System Starters + User-Reusable Templates)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, nullable | `NULL` for `system_starter`; required for `user_custom` |
| `template_key` | `String(64)` | `NN` | e.g., `starter.goal_completion` |
| `scope` | `String(20)` | `NN`, `CK IN ('system_starter','user_custom')` | Read-only system vs editable user |
| `name` | `String(100)` | `NN` | Title |
| `description` | `String(400)` | nullable | Summary |
| `icon` | `String(40)` | `NN` | Whitelisted Lucide icon key |
| `suggested_workspace_name` | `String(80)` | nullable | Default workspace suggestion |
| `definition_json` | `JSON` | `NN` | Tracker + fields + status + scoring defaults (zero personal entries) |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Check:** `(scope = 'system_starter' AND user_id IS NULL) OR (scope = 'user_custom' AND user_id IS NOT NULL)`
- **Partial Unique Indexes (SQLite/PG safe):** `uq_tracker_templates_system_key (template_key) WHERE scope = 'system_starter'` and `uq_tracker_templates_user_key (user_id, template_key) WHERE scope = 'user_custom'`

#### 13. `dashboard_widgets` *(Customizable Home Layout — `ARD-06`)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `widget_type` | `String(30)` | `NN`, `CK IN ('score_ring','calendar_heatmap','tracker_kpi','tracker_quick_log','workspace_summary','streak_xp','daily_notes','analytics_trend')` | Registry allowlist (`'analytics_trend'` added in `0004`) |
| `title_override` | `String(80)` | nullable | Optional custom title |
| `config_json` | `JSON` | `NN` | Target `tracker_id`/`workspace_id`/window (verified same `user_id`) |
| `is_pinned` | `Boolean` | `NN DEFAULT false` | Pinned widgets render first |
| `size` | `String(10)` | `NN DEFAULT 'md'`, `CK IN ('sm','md','lg')` | Responsive bento preset |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Display order |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Index:** `idx_dashboard_widgets_user (user_id, is_pinned, sort_order)`

#### 14. `calendar_status_presets` *(Approved `ARD-10`, 2026-12-21)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `status_key` | `String(40)` | `NN` | Stable user key (e.g., `green`, `yellow`, `red`, `neutral`, `travel`) |
| `label` | `String(60)` | `NN` | Display label (e.g., `"On Track"`, `"Partial"`, `"Missed"`) |
| `status_kind` | `String(20)` | `NN`, `CK IN ('complete','partial','missed','neutral')` | Canonical semantic bucket (`unlogged` is absence of mark/entry) |
| `color_token` | `String(24)` | `NN` | Whitelisted token or validated `#RRGGBB` hex |
| `sort_order` | `Integer` | `NN DEFAULT 0` | Picker order |
| `is_default` | `Boolean` | `NN DEFAULT false` | Flags lazy-seeded defaults (`green`, `yellow`, `red`, `neutral`) |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive preserves past mark snapshots |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `uq_calendar_status_presets_user_key (user_id, status_key)` · **Index:** `idx_csp_user_order (user_id, is_archived, sort_order)`
- **Defaults (lazy-seeded per user, max 20 active):** `green` (`"On Track"`, `complete`, `#10b981`), `yellow` (`"Partial"`, `partial`, `#f59e0b`), `red` (`"Missed"`, `missed`, `#f43f5e`), `neutral` (`"Rest / Neutral"`, `neutral`, `#475569`).

#### 15. `calendar_day_marks` *(Approved `ARD-10`, 2026-12-21)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local logical date (`YYYY-MM-DD`) |
| `scope_type` | `String(20)` | `NN`, `CK IN ('overall','tracker')` | Zero-tracker overall mark vs per-tracker mark |
| `tracker_id` | `Uuid` | `FK → trackers.id CASCADE`, nullable | `NULL` when `scope_type='overall'`; required when `'tracker'` |
| `preset_id` | `Uuid` | `FK → calendar_status_presets.id SET NULL`, nullable | Optional originating preset |
| `status_key` | `String(40)` | `NN` | Active status key snapshot |
| `status_kind` | `String(20)` | `NN`, `CK IN ('complete','partial','missed','neutral')` | Semantic bucket |
| `status_label_snapshot` | `String(60)` | `NN` | Preserves historical label if preset changes/archives |
| `color_token_snapshot` | `String(24)` | `NN` | Preserves historical color snapshot |
| `notes` | `Text` | nullable | Optional note (`<= 4,000` chars; never logged) |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Check:** `(scope_type = 'overall' AND tracker_id IS NULL) OR (scope_type = 'tracker' AND tracker_id IS NOT NULL)`
- **Partial Unique Indexes (SQLite/PG safe):** `uq_calendar_day_marks_overall (user_id, record_date) WHERE scope_type = 'overall'` and `uq_calendar_day_marks_tracker (user_id, tracker_id, record_date) WHERE scope_type = 'tracker'`
- **Indexes:** `idx_cdm_user_date (user_id, record_date)`, `idx_cdm_tracker_date (user_id, tracker_id, record_date)`

---

### 3.3 Configurable Scoring `v2.0.0` & Core Reflections (`0003_scoring_v2_and_reflections` — M4)

#### 16. `daily_scores`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Logical date |
| `formula_version` | `String(20)` | `FK → scoring_formula_versions.version`, `NN` | Immutable formula link |
| `total_score` | `Numeric(5, 2)` | nullable, `CK (0..100)` | Null when `< min_coverage_pct` |
| `coverage_pct` | `Numeric(5, 2)` | `NN`, `CK (0..100)` | Active scored weight % |
| `min_coverage_pct_snapshot` | `Numeric(5, 2)` | `NN`, `CK (0..100)` | Frozen threshold active on day |
| `active_trackers_count` | `Integer` | `NN`, `CK >= 0` | Trackers included |
| `scheduled_scored_count` | `Integer` | `NN`, `CK >= 0` | Scheduled opted-in trackers |
| `is_valid_day` | `Boolean` | `NN DEFAULT false` | `coverage_pct >= min_coverage_pct_snapshot` |
| `output_quality_index` | `Numeric(5, 2)` | nullable, `CK (0..100)` | Separate quality index |
| `consistency_index_14d` | `Numeric(5, 2)` | nullable, `CK (0..100)` | Rolling 14d stability |
| `missing_policy_used` | `String(30)` | `NN` | e.g., `'normalize_active'` |
| `config_snapshot_json` | `JSON` | `NN` | Frozen policy, weights, targets |
| `is_current` | `Boolean` | `NN DEFAULT true` | Preserves prior rows on explicit recalc |
| `computed_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Partial Unique:** `uq_daily_scores_user_date_current (user_id, record_date) WHERE is_current = true` · **Index:** `idx_daily_scores_user_date_curr (user_id, record_date, is_current)`

#### 17. `tracker_score_snapshots` *(Immutable Per-Tracker Score Breakdown)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `daily_score_id` | `Uuid` | `FK → daily_scores.id CASCADE`, `NN` | Parent snapshot |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `tracker_id` | `Uuid` | `FK → trackers.id SET NULL`, nullable | Survives tracker deletion |
| `tracker_name_snapshot` | `String(100)` | `NN` | Frozen display name |
| `weight_snapshot` | `Numeric(6, 2)` | `NN`, `CK >= 0` | Frozen weight |
| `rule_type_snapshot` | `String(30)` | `NN` | Frozen declarative rule |
| `score` | `Numeric(5, 2)` | nullable, `CK (0..10)` | Null when `missing`/`rest_exempt`/`not_scheduled` |
| `data_status` | `String(20)` | `NN`, `CK IN ('logged','partial','rest_exempt','missing','not_scheduled')` | Exact 5 `v2.0.0` states |
| `inputs_snapshot_json` | `JSON` | `NN` | Exact frozen inputs used |
- **Indexes:** `idx_tss_user_tracker (user_id, tracker_id, daily_score_id)`, `idx_tss_user_daily_score (user_id, daily_score_id)` *(added in `0004`)*

#### 18. `reflections` *(Core System Daily/Weekly/Monthly Reflections — `ARD-04`)*
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `period_type` | `String(10)` | `NN`, `CK IN ('daily','weekly','monthly')` | Period scope |
| `period_key` | `String(10)` | `NN` | `2026-12-21` \| `2026-W52` \| `2026-12` |
| `mood_rating` / `energy_rating` | `Integer` | nullable, `CK (1..5)` | Subjective check-in |
| `wins_text` / `friction_text` / `next_focus_text` | `Text` | nullable | Structured prompts |
| `missed_targets_json` | `JSON` | nullable | `[{tracker_id, reason_code, note}]` |
| `freeform_markdown` | `Text` | nullable | Journal text |
| `honesty_check_completed` | `Boolean` | `NN DEFAULT false` | Meta-discipline signal |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `uq_reflections_user_period (user_id, period_type, period_key)`

---

### 3.4 Gamification (`0004_gamification_events` — M5)

#### 19. `gamification_events`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Event date |
| `event_type` | `String(25)` | `NN`, `CK IN ('daily_xp','streak_bonus','milestone_bonus','achievement','manual_adjust')` | Kind |
| `code` | `String(60)` | `NN` | Idempotent reward code |
| `xp_delta` | `Integer` | `NN`, `CK >= 0` | Non-negative XP earned |
| `metadata_json` | `JSON` | nullable | Display context (zero private tracker metadata) |
| `created_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Unique:** `uq_gamification_user_code (user_id, code)` · **Indexes:** `idx_gamification_user_date (user_id, record_date)`, `idx_gamification_user_type_created (user_id, event_type, created_at_utc)`

---

### 3.5 Telemetry & Offline Synchronization (`0005_telemetry_and_sync` — M6–M7)

#### 20. `sync_devices`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `device_name` | `String(100)` | `NN` | e.g., `Pixel 7` / `Manual Fallback` |
| `platform` | `String(20)` | `NN`, `CK IN ('android','web_pwa','manual_virtual')` | Client platform |
| `app_version` | `String(30)` | nullable | Companion version |
| `token_hash` | `String(64)` | nullable | SHA-256 hex hash of bearer token |
| `last_sync_at_utc` | `UTCDateTime` | nullable | Stale-sync monitor |
| `revoked_at_utc` | `UTCDateTime` | nullable | Instant revocation |
| `created_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Index:** `idx_sync_devices_user (user_id, revoked_at_utc)`

#### 21. `sync_batches`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `device_id` | `Uuid` | `FK → sync_devices.id CASCADE`, `NN` | Verified same `user_id` |
| `client_batch_id` | `Uuid` | `NN` | Idempotency key |
| `payload_type` | `String(30)` | `NN`, `CK IN ('app_usage','tracker_entries')` | Supports Android telemetry & tracker sync |
| `record_count` / `upserted_count` | `Integer` | `NN`, `CK >= 0` | Counts |
| `status` | `String(20)` | `NN`, `CK IN ('applied','duplicate','rejected')` | Outcome |
| `error_message` | `Text` | nullable | Diagnostics (no secrets/PII) |
| `received_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Unique:** `uq_sync_batches_user_batch (user_id, client_batch_id)`

#### 22. `tracked_apps`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `package_name` | `String(255)` | `NN` | Android package ID |
| `display_name` | `String(120)` | `NN` | Human label |
| `app_category` | `String(30)` | `NN DEFAULT 'other'` | Category |
| `classification` | `String(15)` | `NN DEFAULT 'neutral'`, `CK IN ('distracting','neutral','productive')` | Classification |
| `daily_limit_minutes` | `Integer` | nullable, `CK (0..1440)` | Optional cap |
| `is_tracked` | `Boolean` | `NN DEFAULT true` | Active toggle |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |
- **Unique:** `uq_tracked_apps_user_pkg (user_id, package_name)`

#### 23. `app_usage`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `device_id` | `Uuid` | `FK → sync_devices.id SET NULL`, nullable | Device link |
| `tracked_app_id` | `Uuid` | `FK → tracked_apps.id SET NULL`, nullable | Classification link |
| `package_name` | `String(255)` | `NN` | Package ID |
| `record_date` | `Date` | `NN` | Local midnight-aligned date |
| `source_timezone` | `String(64)` | `NN` | Device timezone |
| `foreground_ms` | `BigInteger` | `NN`, `CK >= 0` | Foreground duration |
| `launch_count` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Resume count |
| `late_night_ms` | `BigInteger` | `NN DEFAULT 0`, `CK >= 0` | Late-night window |
| `source` | `String(20)` | `NN DEFAULT 'android_usm'`, `CK IN ('android_usm','manual')` | Provenance |
| `synced_at_utc` | `UTCDateTime` | nullable | Last ingest |
| `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Partial Unique:** `(user_id, device_id, record_date, package_name)` (virtual `"manual"` device for manual fallback avoids SQLite NULL-distinct quirk) · **Index:** `idx_app_usage_user_date (user_id, record_date)`

---

### 3.6 Strictly Isolated Private Vault (`000x_private_vault` — Gated on `ARD-07` / `R-06`)

#### 24. `private_vault_entries`
| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 (bound in AES-GCM AAD) |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant (bound in AES-GCM AAD) |
| `record_date` | `Date` | `NN` | Local date |
| `entry_bucket` | `String(20)` | `NN DEFAULT 'e1'` | Opaque code (real label encrypted) |
| `crypto_version` | `Integer` | `NN DEFAULT 1` | `1` = AES-256-GCM |
| `nonce` | `LargeBinary(12)` | `NN` | Unique random 12-byte GCM nonce |
| `ciphertext` | `LargeBinary` | `NN` | Ciphertext + 16-byte auth tag |
| `created_at_utc` / `updated_at_utc` | `UTCDateTime` | `NN` | UTC |
- **Index:** `idx_vault_user_date (user_id, record_date)`

---

## 4. Non-Destructive Evolution, Isolation & At-Rest Storage Rules

1. **Non-Destructive Archive & Permanent Delete Policy (`ARD-01` + Approved `ARD-14` / `Q5`):**
   - **Archive is the default reversible lifecycle operation.** Soft-archiving (`is_archived = true`) on `workspaces`, `tracker_categories`, `trackers`, `tracker_fields`, and `calendar_status_presets` never deletes `tracker_entries`, `tracker_daily_summaries`, `calendar_day_marks` (which retain label/color snapshots), or `tracker_score_snapshots`. `field_key` is immutable once an entry exists; incompatible `field_type` changes require archiving the old field and creating a new one.
   - **Forward-only configuration evolution *(Approved `ARD-15`, `Q10`, 2026-12-21)*:** Changing `unit`, `currency_code`, `aggregation_mode`, `is_primary_metric`, `validation_json`, `status_config_json`, `rating_config_json`, or `target_config_json` applies forward-only and never silently mutates or reinterprets historical `tracker_entries` (`target_snapshot_json` remains frozen at log time), `tracker_daily_summaries` (`unit_snapshot` preserved), or `daily_scores`. Changing `tracking_mode` (`manual_input` ↔ `yes_no`) once entries exist returns `409 TRACKING_MODE_LOCKED` (archive and create a new tracker instead). Switching `entry_mode` from `single_daily` → `multi_entry` is allowed forward-only; switching `multi_entry` → `single_daily` returns `409 ENTRY_MODE_CONFLICT` whenever any historical date contains `> 1` entry (never automatically deleting, merging, or overwriting historical entries). Partial edits on historical entries preserve untouched legacy values (e.g., previously valid, later-removed `select` option keys) read-only.
   - **Permanent deletion requires explicit confirmation:** `DELETE /trackers/{id}` cascades child `tracker_fields`, `tracker_entries`, `tracker_daily_summaries`, and per-tracker `calendar_day_marks`, removes `dashboard_widgets` targeting that `tracker_id` transactionally, and **preserves immutable `tracker_score_snapshots`** (`ON DELETE SET NULL` + `tracker_name_snapshot`). `DELETE /categories/{id}` safely sets `trackers.category_id` and child `parent_category_id` to `NULL`. `DELETE /workspaces/{id}` returns `409 WORKSPACE_NOT_EMPTY` while any tracker (active or archived) remains assigned — **no force deletion (`Q5`)**.
2. **Password-Reset Token Hygiene (Approved `ARD-13` / `Q3`):** Only SHA-256 hex digests of 256-bit CSPRNG tokens are persisted in `password_reset_tokens.token_hash` (default TTL **`30` minutes**, configurable `10..60`). Requesting a new reset supersedes prior active tokens (`revoked_reason='superseded'`). Delivery failures revoke the newly issued token (`revoked_reason='delivery_failed'`). Consuming a token atomically marks `used_at_utc` (`WHERE used_at_utc IS NULL AND revoked_at_utc IS NULL AND expires_at_utc > now`) and revokes all active `auth_sessions` (`revoked_reason='password_changed'`) inside one transaction. Email recovery remains optional and disabled by default (`EMAIL_RECOVERY_ENABLED=false`), preserving the offline M1 CLI (`recover_account.py`).
3. **Cross-Table Ownership Invariants:** Repository methods always include `.where(Model.user_id == current_user_id)` and verify FK ownership before writes: `tracker_categories.workspace_id`, `tracker_categories.parent_category_id` (same workspace & depth `<= 1`), `trackers.workspace_id` (when set)/`category_id` (matching workspace), `tracker_fields.tracker_id`, `tracker_entries.tracker_id`, `calendar_day_marks.tracker_id`/`preset_id`, and `dashboard_widgets.config_json` target IDs.
4. **Private User-Created Trackers vs. Gated Private Vault (`ARD-11` / `Q7` vs `ARD-07` / `Q9`):**
   - `trackers.visibility = 'private'` stores typed records, notes, ratings, and separate calendar marks inside standard SQLite tables using **session authentication, `hide_private_mode`, and strict backend authorization** (default-excluded from lists, Overall Calendar, Dashboard widgets [`422`], `Cmd/Ctrl + K`, Analytics, and Default Exports; `notes`/`values_json`/names scrubbed from logs & errors). It is **NOT encryption and NOT a separate security boundary**.
   - `private_vault_entries` remains completely separate and gated on an independent `gocryptfs` (or equivalent user-space encrypted storage) evaluation (`Q9` — does not block M1 sign-off or M2 planning) before adding `000x_private_vault`.
5. **Host Storage Posture (`R-06`):** Host Ubuntu root (`/dev/nvme0n1p7`) is currently unencrypted `ext4` (preserved without in-place LUKS conversion). Owner-only POSIX permissions (`0o700` dir / `0o600` DB) provide OS access control only — **not** encryption at rest.

---

## 5. Exact Alembic Migration Sequence (Unambiguous Linear Order)

| Revision | `down_revision` | Milestone | Tables | Action |
| :--- | :--- | :---: | :---: | :--- |
| `0001_initial_core_tables` | `None` | M1 *(applied)* | `5` | Preserved untouched (`5` tables + `v1.0.0` seed). Never rewrite. |
| `0002a_password_reset_tokens` | `0001_initial_core_tables` | M2 *(Approved `ARD-13`)* | `1` | `render_as_batch=True`: creates `password_reset_tokens` with unique `token_hash` and active-token index. |
| `0002b_configurable_platform_core` | `0002a_password_reset_tokens` | M2 *(Approved `ARD-01`–`15`)* | `10` | `render_as_batch=True`: creates `workspaces`, `tracker_categories`, `trackers` (nullable `workspace_id`, `visibility`, `tracking_mode`, `target_config_json`, `rating_enabled`, `rating_config_json`, `'range_tiers'`), `tracker_fields`, `tracker_entries` *(chronological index includes `occurred_at_utc`; `target_snapshot_json`)*, `tracker_daily_summaries` (`status_label_snapshot`, `status_source`, `computed_rating`, `rating_scale_max`, `rating_explanation_json`, `field_aggregates_json`), `tracker_templates`, `dashboard_widgets`, `calendar_status_presets`, `calendar_day_marks`, SQLite/PG partial unique indexes, and seeds `10` `system_starter` templates (incl. `starter.goal_completion` and enriched manual `starter.nutrition`). |
| `0003_scoring_v2_and_reflections` | `0002b_configurable_platform_core` | M4 | `3` | Batch-adds `user_settings.scoring_min_coverage_pct` (`DEFAULT 50.00`), seeds `scoring_formula_versions` row `'v2.0.0'` (`'v1.0.0'` untouched), creates `daily_scores`, `tracker_score_snapshots`, `reflections`. |
| `0004_gamification_events` | `0003_scoring_v2_and_reflections` | M5 | `1` | Creates `gamification_events` (`uq_gamification_user_code`, `milestone_bonus`, `xp_delta >= 0`), batch-adds `user_settings.gamification_enabled` (`DEFAULT true`), adds `'analytics_trend'` to `dashboard_widgets.widget_type` CHECK, and adds `idx_tss_user_daily_score`. |
| `0005_telemetry_and_sync` | `0004_gamification_events` | M6–M7 | `4` | Creates `sync_devices`, `sync_batches`, `tracked_apps`, `app_usage`. |
| `000x_private_vault` | Active head at approval | Gated *(Independent `Q9`)* | `1` | Added **only after** independent `gocryptfs`/encrypted-storage evaluation (`ARD-07` / `R-06`) is approved; creates `private_vault_entries`. |

---

## 6. SQLite → PostgreSQL 16+ Migration Checklist
1. Confirm `alembic/env.py` uses `render_as_batch=True` for SQLite compatibility and emits native DDL on PostgreSQL.
2. Run `alembic upgrade head` against an empty PostgreSQL 16+ database.
3. Verify all partial unique indexes (`client_entry_id`, `is_primary_metric`, `tracker_templates`, `calendar_day_marks`, `daily_scores.is_current`) exist with expected `WHERE` predicates.
4. Export/import deterministically via Python preserving UUIDs, `Decimal` strings, `JSON`, `UTCDateTime`, and binary `nonce`/`ciphertext`.
5. Rebuild `tracker_daily_summaries` checksums and verify exact row counts across all `25` approved tables (`24` prior to gated Vault) before cutover.
