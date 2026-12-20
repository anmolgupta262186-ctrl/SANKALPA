# DATABASE.md — SANKALPA Relational Database Schema

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Schema Version:** 1.1.0 (M1 — Added `auth_sessions` per Amendment B)  
> **Total Tables:** **27** (17 core entities + 10 justified supporting entities)  
> **Databases:** SQLite 3 (WAL mode, MVP) → PostgreSQL 16+ (future multi-user)  
> **Last Updated:** 2026-12-21

---

## 1. Relational Design Principles

1. **Normalized 3NF:** Eliminate redundant derived fields where practical; persist intentional historical snapshots **only** where immutability matters (`daily_scores`, `category_scores`).
2. **SQLAlchemy 2.0 Portable Types:** Every column maps cleanly across SQLite and PostgreSQL:
   - `Uuid` → SQLite `CHAR(36)` / PostgreSQL `UUID`
   - `DateTime(timezone=True)` → SQLite ISO-8601 UTC `TEXT` / PostgreSQL `TIMESTAMPTZ`
   - `Numeric(p, s)` → SQLite `NUMERIC` (Python `Decimal`) / PostgreSQL `NUMERIC(p, s)`
   - `JSON` → SQLite `TEXT` (JSON-serialized) / PostgreSQL `JSON`
   - `Date` → SQLite `YYYY-MM-DD TEXT` / PostgreSQL `DATE`
3. **Tenant Isolation Everywhere:** All domain tables (except `users` and `scoring_formula_versions`) carry `user_id NOT NULL` referencing `users.id ON DELETE CASCADE`.
4. **Standard Audit Columns:** Mutable tables include `created_at_utc`, `updated_at_utc`, and `version` (`INTEGER DEFAULT 1`) for optimistic concurrency and sync conflict resolution.
5. **SQLite Connection Pragmas (Mandatory):**
   ```sql
   PRAGMA foreign_keys = ON;
   PRAGMA journal_mode = WAL;
   PRAGMA busy_timeout = 5000;
   PRAGMA synchronous = NORMAL;
   ```

### 1.1 Table Inventory (27 Tables)

| Group | Count | Tables |
| :--- | :---: | :--- |
| **Core Entities (17)** | 17 | `users`, `user_settings`, `daily_records`, `study_sessions`, `study_tasks`, `app_usage`, `meals`, `workouts`, `sleep_records`, `expenses`, `habits`, `habit_logs`, `goals`, `goal_logs`, `category_scores`, `daily_scores`, `reflections` |
| **Supporting Entities (10)** | 10 | `auth_sessions`, `tracked_apps`, `hydration_logs`, `body_metrics`, `budgets`, `private_vault_entries`, `scoring_formula_versions`, `sync_devices`, `sync_batches`, `gamification_events` |

**Rationale for the 10 Supporting Entities:**
- `auth_sessions`: *(Added in M1 — Amendment B)* Persists server-side hashed opaque refresh tokens (`SHA-256`), single-use rotation lineage (`family_id`, `replaced_by_session_id`), persistent logout revocation, session expiration, and family-wide reuse detection—avoiding insecure in-memory-only revocation.
- `tracked_apps`: Stores per-app classification (`distracting`/`neutral`/`productive`) and daily limits separately from daily `app_usage` facts (3NF).
- `hydration_logs`: Separates fast `+250ml` water taps from meal records so hydration timestamps and targets stay clean.
- `body_metrics`: Tracks daily weight, body fat, steps, resting HR, and soreness independently of workout sessions (users weigh in on rest days too).
- `budgets`: Stores monthly overall and category spending caps cleanly apart from individual `expenses`.
- `private_vault_entries`: Physically isolates encrypted sensitive entries (M07) from standard `habits`/`habit_logs` so locked views, analytics, and exports can never leak them.
- `scoring_formula_versions`: Stores versioned formula specs/rubrics (`v1.0.0`, etc.) so historical `daily_scores` remain reproducible.
- `sync_devices`: Tracks paired Android/web clients and revocable hashed bearer tokens.
- `sync_batches`: Provides idempotency ledger (`client_batch_id`) preventing duplicate ingestion on WorkManager retries.
- `gamification_events`: Immutable XP, level-up, and achievement award ledger decoupled from the 0–100 raw score.

---

## 2. Entity-Relationship Diagram (ER Diagram)

```mermaid
erDiagram
    users ||--|| user_settings : configures
    users ||--o{ auth_sessions : authenticates
    auth_sessions ||--o| auth_sessions : rotates_to
    users ||--o{ daily_records : tracks
    users ||--o{ study_tasks : owns
    users ||--o{ study_sessions : logs
    users ||--o{ tracked_apps : classifies
    users ||--o{ app_usage : records
    users ||--o{ meals : eats
    users ||--o{ hydration_logs : drinks
    users ||--o{ workouts : performs
    users ||--o{ sleep_records : sleeps
    users ||--o{ body_metrics : measures
    users ||--o{ expenses : spends
    users ||--o{ budgets : sets
    users ||--o{ habits : defines
    users ||--o{ habit_logs : completes
    users ||--o{ private_vault_entries : isolates
    users ||--o{ goals : plans
    users ||--o{ goal_logs : updates
    users ||--o{ daily_scores : earns
    users ||--o{ category_scores : breaks_down
    users ||--o{ reflections : writes
    users ||--o{ sync_devices : pairs
    users ||--o{ sync_batches : uploads
    users ||--o{ gamification_events : unlocks

    goals ||--o{ goals : parent_of
    goals ||--o{ goal_logs : tracks_progress
    goals ||--o{ study_tasks : links_to
    study_tasks ||--o{ study_sessions : receives_time
    tracked_apps ||--o{ app_usage : classifies_usage
    sync_devices ||--o{ app_usage : reports
    sync_devices ||--o{ sync_batches : submits
    habits ||--o{ habit_logs : generates
    scoring_formula_versions ||--o{ daily_scores : calculates
    daily_scores ||--|{ category_scores : contains
```

> **Isolation Note:** `private_vault_entries` has **zero foreign keys** to `habits`, `habit_logs`, `daily_scores`, `category_scores`, `goals`, or `reflections`—only to `users.id`—enforcing structural isolation.

---

## 3. Detailed Table Specifications

Notation: `PK` = Primary Key, `FK` = Foreign Key, `UQ` = Unique, `NN` = NOT NULL, `CK` = Check Constraint. Standard `created_at_utc` / `updated_at_utc` are `DateTime(timezone=True) NN DEFAULT CURRENT_TIMESTAMP (UTC)`.

### 3.1 Identity, Settings & Daily Anchor

#### 1. `users`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `email` | `String(255)` | `UQ`, `NN` | Lowercased email (or local username alias) |
| `display_name` | `String(120)` | `NN` | User's display name |
| `password_hash` | `String(255)` | `NN` | Argon2id PHC string |
| `is_active` | `Boolean` | `NN DEFAULT true` | Account status |
| `role` | `String(20)` | `NN DEFAULT 'user'` | `user` \| `admin` |
| `last_login_at_utc` | `DateTime(timezone=True)` | nullable | Security audit |
| `created_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

#### 2. `user_settings`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `user_id` | `Uuid` | `PK`, `FK → users.id CASCADE` | 1:1 with `users` |
| `timezone` | `String(64)` | `NN DEFAULT 'Asia/Kolkata'` | Valid IANA timezone |
| `currency` | `String(3)` | `NN DEFAULT 'INR'` | ISO 4217 code |
| `week_start_day` | `Integer` | `NN DEFAULT 1`, `CK (0..6)` | `1` = Monday |
| `targets_json` | `JSON` | `NN` | **Editable** configurable starting targets for all 10 scoring categories — zero hardcoded targets in code (`OD-08`; see [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md)) |
| `active_formula_version` | `String(20)` | `NN DEFAULT 'v1.0.0'` | Forward-only default formula (`OD-08`) |
| `scoring_missing_policy` | `String(30)` | `NN DEFAULT 'normalize_active'` | Approved default `'normalize_active'` (`OD-05`); alternatives: `neutral_baseline` \| `zero_unlogged` |
| `hide_private_mode` | `Boolean` | `NN DEFAULT false` | Hides Private Vault tab from UI |
| `vault_enabled` | `Boolean` | `NN DEFAULT false` | Whether vault passcode is configured |
| `vault_passcode_hash` | `String(255)` | nullable | Separate Argon2id verifier for vault |
| `vault_kdf_salt` | `LargeBinary(32)` | nullable | Random salt for deriving AES-256-GCM vault key |
| `vault_autolock_seconds` | `Integer` | `NN DEFAULT 300`, `CK (30..3600)` | Auto-lock TTL |
| `vault_include_restraint_signal` | `Boolean` | `NN DEFAULT false` | **OFF by default**; explicit opt-in for anonymized boolean in Cat 10 (`OD-07`) |
| `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

#### 3. `daily_records`
Daily anchor table for day-level flags (prevents overloading unrelated tables with day status).

| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local logical date `YYYY-MM-DD` |
| `day_timezone` | `String(64)` | `NN` | IANA tz active on that date |
| `is_rest_day` | `Boolean` | `NN DEFAULT false` | Marks `fitness_activity` as `rest_exempt` |
| `is_sick_or_travel_day` | `Boolean` | `NN DEFAULT false` | Optional context flag for reflections/consistency |
| `zero_spend_confirmed` | `Boolean` | `NN DEFAULT false` | Confirms `₹0` spend is `logged`, not `missing` |
| `day_plan_created_at_utc` | `DateTime(timezone=True)` | nullable | Used by `time_management` (morning planning) |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

- **Unique:** `UQ (user_id, record_date)`
- **Index:** `idx_daily_records_user_date (user_id, record_date DESC)`

#### 27. `auth_sessions` *(supporting — added in M1)*
Persistent server-side session ledger storing SHA-256 digests of opaque refresh tokens for rotation, logout revocation, expiration, and family-wide reuse detection.

| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Owning user |
| `family_id` | `Uuid` | `NN` | Shared across rotated successors for family-wide reuse revocation |
| `token_hash` | `String(64)` | `UQ`, `NN` | SHA-256 hex digest of raw 384-bit opaque refresh token (never stored raw) |
| `replaced_by_session_id` | `Uuid` | `FK → auth_sessions.id SET NULL`, nullable | Points to rotated successor session |
| `user_agent` | `String(255)` | nullable | Optional client diagnostics |
| `ip_address` | `String(64)` | nullable | Optional client diagnostics |
| `created_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `last_used_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `expires_at_utc` | `DateTime(timezone=True)` | `NN` | UTC expiry instant |
| `revoked_at_utc` | `DateTime(timezone=True)` | nullable | Non-null once rotated/revoked |
| `revoked_reason` | `String(40)` | nullable, `CK IN ('rotated','logout','reuse_detected','password_changed','admin_revoked','expired')` | Audit reason |

- **Unique:** `uq_auth_sessions_token_hash (token_hash)`
- **Indexes:** `idx_auth_sessions_user_active (user_id, revoked_at_utc, expires_at_utc)`, `idx_auth_sessions_family (family_id)`

---

### 3.2 Study & Work (`M02`)

#### 4. `study_tasks`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `goal_id` | `Uuid` | `FK → goals.id SET NULL`, nullable | Optional link (display only) |
| `task_type` | `String(20)` | `NN`, `CK IN ('study','dsa','project','revision')` | Item kind |
| `subject` | `String(80)` | `NN` | e.g., `DSA`, `OS`, `DBMS`, `SANKALPA` |
| `title` | `String(255)` | `NN` | Concise title |
| `difficulty` | `String(10)` | nullable, `CK IN ('easy','medium','hard')` | Primarily for DSA |
| `outcome` | `String(20)` | nullable, `CK IN ('solved_clean','solved_with_hint','unsolved')` | Work accuracy input |
| `attempts` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Number of attempts |
| `accuracy_pct` | `Numeric(5, 2)` | nullable, `CK (0..100)` | Auto-derived or overridden |
| `planned_minutes` | `Integer` | nullable, `CK (1..1440)` | Planned duration |
| `scheduled_date` | `Date` | nullable | Target execution date |
| `next_revision_date` | `Date` | nullable | Revision queue date |
| `revision_count` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Times revised |
| `status` | `String(15)` | `NN DEFAULT 'todo'`, `CK IN ('todo','in_progress','done','deferred')` | Workflow state |
| `completed_at_utc` | `DateTime(timezone=True)` | nullable | Completion instant |
| `notes` | `Text` | nullable | Key learnings / pitfalls |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

- **Indexes:** `idx_study_tasks_user_sched (user_id, scheduled_date, status)`, `idx_study_tasks_revision (user_id, next_revision_date)`

#### 5. `study_sessions`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `study_task_id` | `Uuid` | `FK → study_tasks.id SET NULL`, nullable | Optional task link |
| `subject` | `String(80)` | `NN` | Subject / project label |
| `session_type` | `String(20)` | `NN`, `CK IN ('deep_work','dsa','project','revision','lecture','reading')` | Session kind |
| `record_date` | `Date` | `NN` | Local start date |
| `started_at_utc` | `DateTime(timezone=True)` | `NN` | Session start |
| `ended_at_utc` | `DateTime(timezone=True)` | nullable | Null while timer active |
| `planned_minutes` | `Integer` | nullable, `CK (1..1440)` | Planned focus block |
| `duration_minutes` | `Integer` | `NN DEFAULT 0`, `CK (0..1440)` | Focused duration |
| `distraction_count` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Self-reported interruptions |
| `quality_rating` | `Integer` | nullable, `CK (1..5)` | Subjective focus quality |
| `notes` | `Text` | nullable | Summary |
| `source` | `String(15)` | `NN DEFAULT 'manual'` | `timer` \| `manual` |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Index:** `idx_study_sessions_user_date (user_id, record_date DESC)`

---

### 3.3 Digital Discipline (`M03`)

#### 6. `tracked_apps` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `package_name` | `String(255)` | `NN` | e.g., `com.instagram.android` |
| `display_name` | `String(120)` | `NN` | e.g., `Instagram` |
| `app_category` | `String(30)` | `NN DEFAULT 'other'` | `social` \| `video` \| `gaming` \| `productivity` \| `messaging` \| `browser` \| `other` |
| `classification` | `String(15)` | `NN DEFAULT 'neutral'`, `CK IN ('distracting','neutral','productive')` | Scoring classification |
| `daily_limit_minutes` | `Integer` | nullable, `CK (0..1440)` | Optional per-app limit |
| `is_tracked` | `Boolean` | `NN DEFAULT true` | Include in M03 reports |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

- **Unique:** `UQ (user_id, package_name)`

#### 7. `app_usage`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `device_id` | `Uuid` | `FK → sync_devices.id SET NULL`, nullable | Null for manual fallback |
| `tracked_app_id` | `Uuid` | `FK → tracked_apps.id SET NULL`, nullable | Linked classification |
| `package_name` | `String(255)` | `NN` | Raw package ID |
| `record_date` | `Date` | `NN` | Local midnight-aligned date |
| `source_timezone` | `String(64)` | `NN` | Device timezone at capture |
| `foreground_ms` | `BigInteger` | `NN`, `CK >= 0` | Milliseconds in foreground |
| `launch_count` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Foreground resume count |
| `late_night_ms` | `BigInteger` | `NN DEFAULT 0`, `CK >= 0` | Usage inside configured sleep buffer window |
| `source` | `String(20)` | `NN DEFAULT 'android_usm'`, `CK IN ('android_usm','manual')` | Provenance |
| `synced_at_utc` | `DateTime(timezone=True)` | nullable | Last ingest instant |
| `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Unique:** `UQ (user_id, device_id, record_date, package_name)` *(Note: SQLite treats `NULL` as distinct in unique indexes; manual fallback rows assign a synthetic virtual `"manual"` `sync_devices` record or enforce partial unique index on `device_id IS NULL` so duplicates remain impossible across SQLite and PostgreSQL.)*
- **Index:** `idx_app_usage_user_date (user_id, record_date DESC)`

---

### 3.4 Nutrition (`M04`)

#### 8. `meals`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local date |
| `consumed_at_utc` | `DateTime(timezone=True)` | `NN` | Meal instant |
| `meal_type` | `String(15)` | `NN`, `CK IN ('breakfast','lunch','dinner','snack')` | Meal slot |
| `name` | `String(160)` | `NN` | Meal label |
| `calories_kcal` | `Numeric(7, 2)` | `NN`, `CK >= 0` | Total kcal |
| `protein_g` | `Numeric(6, 2)` | `NN DEFAULT 0`, `CK >= 0` | Protein grams |
| `carbs_g` | `Numeric(6, 2)` | `NN DEFAULT 0`, `CK >= 0` | Carbs grams |
| `fat_g` | `Numeric(6, 2)` | `NN DEFAULT 0`, `CK >= 0` | Fat grams |
| `fiber_g` | `Numeric(6, 2)` | nullable, `CK >= 0` | Fiber grams |
| `quality_tag` | `String(15)` | `NN DEFAULT 'home_cooked'`, `CK IN ('home_cooked','healthy_out','junk')` | Quality indicator |
| `is_template` | `Boolean` | `NN DEFAULT false` | Reusable quick-log template |
| `notes` | `Text` | nullable | Optional |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Indexes:** `idx_meals_user_date (user_id, record_date DESC)`, `idx_meals_templates (user_id, is_template)`

#### 9. `hydration_logs` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local date |
| `amount_ml` | `Integer` | `NN`, `CK (1..5000)` | Milliliters logged |
| `logged_at_utc` | `DateTime(timezone=True)` | `NN` | Instant |
| `created_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Index:** `idx_hydration_user_date (user_id, record_date DESC)`

---

### 3.5 Fitness & Recovery (`M05`)

#### 10. `workouts`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local start date |
| `workout_type` | `String(20)` | `NN`, `CK IN ('strength','cardio','mobility','sports','walk','hiit','rest_active')` | Type |
| `title` | `String(140)` | `NN` | e.g., `Push Day A` |
| `started_at_utc` | `DateTime(timezone=True)` | nullable | Optional |
| `duration_minutes` | `Integer` | `NN`, `CK (1..600)` | Minutes |
| `intensity_rpe` | `Integer` | nullable, `CK (1..10)` | Effort |
| `calories_burned_est` | `Integer` | nullable, `CK >= 0` | Optional estimate |
| `exercises_json` | `JSON` | nullable | Array of `{name, sets:[{reps, weight_kg}]}` |
| `notes` | `Text` | nullable | Optional |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Index:** `idx_workouts_user_date (user_id, record_date DESC)`

#### 11. `sleep_records`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | **Wake-up date** in local tz |
| `sleep_start_utc` | `DateTime(timezone=True)` | `NN` | Bedtime |
| `sleep_end_utc` | `DateTime(timezone=True)` | `NN`, `CK (sleep_end_utc > sleep_start_utc)` | Wake time |
| `duration_minutes` | `Integer` | `NN`, `CK (1..1440)` | Server-derived minutes |
| `quality_rating` | `Integer` | nullable, `CK (1..5)` | Subjective sleep quality |
| `interruptions_count` | `Integer` | `NN DEFAULT 0`, `CK >= 0` | Night awakenings |
| `recovery_score_subjective` | `Integer` | nullable, `CK (1..5)` | Morning refreshed feeling |
| `notes` | `Text` | nullable | Optional |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Unique:** `UQ (user_id, record_date)` *(primary night sleep per wake date; naps can be noted or extended later)*
- **Index:** `idx_sleep_user_date (user_id, record_date DESC)`

#### 12. `body_metrics` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local date |
| `weight_kg` | `Numeric(5, 2)` | nullable, `CK (20..400)` | Morning weight |
| `body_fat_pct` | `Numeric(4, 2)` | nullable, `CK (2..70)` | Optional |
| `steps_count` | `Integer` | nullable, `CK (0..200000)` | Daily steps |
| `resting_hr` | `Integer` | nullable, `CK (25..220)` | BPM |
| `energy_level` | `Integer` | nullable, `CK (1..5)` | Subjective |
| `soreness_level` | `Integer` | nullable, `CK (1..5)` | Subjective |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Unique:** `UQ (user_id, record_date)`

---

### 3.6 Finance (`M06`)

#### 13. `expenses`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local purchase date |
| `occurred_at_utc` | `DateTime(timezone=True)` | `NN` | Timestamp |
| `amount` | `Numeric(12, 2)` | `NN`, `CK > 0` | Exact decimal |
| `currency` | `String(3)` | `NN DEFAULT 'INR'` | ISO 4217 |
| `category` | `String(50)` | `NN` | e.g., `Food`, `Transport`, `Education`, `Shopping` |
| `payment_method` | `String(20)` | `NN`, `CK IN ('upi','card','cash','netbanking','wallet','other')` | Method |
| `necessity_tag` | `String(10)` | `NN DEFAULT 'need'`, `CK IN ('need','want','impulse')` | Discipline tag |
| `merchant` | `String(120)` | nullable | Optional |
| `notes` | `Text` | nullable | Optional |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Indexes:** `idx_expenses_user_date (user_id, record_date DESC)`, `idx_expenses_user_cat (user_id, category, record_date)`

#### 14. `budgets` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `month_key` | `String(7)` | `NN` | Format `YYYY-MM` |
| `category` | `String(50)` | nullable | `NULL` = overall monthly budget |
| `limit_amount` | `Numeric(12, 2)` | `NN`, `CK > 0` | Exact decimal cap |
| `rollover_enabled` | `Boolean` | `NN DEFAULT false` | Future rollover support |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

- **Unique:** `UQ (user_id, month_key, COALESCE(category, '__OVERALL__'))` (portable unique index / app-validated with sentinel `'__OVERALL__'` stored internally for clean SQLite & PG uniqueness).

---

### 3.7 Habits & Private Vault (`M07`)

#### 15. `habits`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `name` | `String(120)` | `NN` | Habit label |
| `description` | `Text` | nullable | Cue/reward notes |
| `habit_type` | `String(10)` | `NN DEFAULT 'build'`, `CK IN ('build','avoid')` | Build vs quit/avoid |
| `frequency_type` | `String(20)` | `NN DEFAULT 'daily'`, `CK IN ('daily','weekdays','custom_per_week')` | Cadence |
| `target_count_per_period` | `Integer` | `NN DEFAULT 1`, `CK >= 1` | Target completions |
| `target_days_json` | `JSON` | nullable | e.g., `[1,2,3,4,5]` |
| `is_core` | `Boolean` | `NN DEFAULT false` | Highlighted daily core habit |
| `reminder_time` | `String(5)` | nullable | Local `HH:MM` |
| `sort_order` | `Integer` | `NN DEFAULT 0` | UI ordering |
| `is_archived` | `Boolean` | `NN DEFAULT false` | Soft archive preserves history |
| `archived_at_utc` | `DateTime(timezone=True)` | nullable | Archive date |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

- **Index:** `idx_habits_user_active (user_id, is_archived, sort_order)`

#### 16. `habit_logs`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `habit_id` | `Uuid` | `FK → habits.id CASCADE`, `NN` | Parent habit |
| `record_date` | `Date` | `NN` | Local date |
| `status` | `String(20)` | `NN`, `CK IN ('completed','partial','skipped_exempt','missed')` | Completion state |
| `value_numeric` | `Numeric(8, 2)` | nullable | Optional count |
| `notes` | `Text` | nullable | Optional |
| `logged_at_utc` | `DateTime(timezone=True)` | `NN` | Instant |
| `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Unique:** `UQ (habit_id, record_date)`
- **Index:** `idx_habit_logs_user_date (user_id, record_date DESC)`

#### 17. `private_vault_entries` *(supporting — strictly isolated)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 (also bound in AES-GCM AAD) |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant (also bound in AES-GCM AAD) |
| `record_date` | `Date` | `NN` | Local date for range queries |
| `entry_bucket` | `String(20)` | `NN DEFAULT 'e1'` | Opaque code — real label stays encrypted inside payload |
| `crypto_version` | `Integer` | `NN DEFAULT 1` | `1` = AES-256-GCM |
| `nonce` | `LargeBinary(12)` | `NN` | Unique random 12-byte GCM nonce per row |
| `ciphertext` | `LargeBinary` | `NN` | AES-256-GCM ciphertext + 16-byte auth tag |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Index:** `idx_vault_user_date (user_id, record_date DESC)`
- **Decrypted JSON Payload Schema (example, never stored plaintext):**
  `{ "kind": "frequency_event" | "urge_resisted" | "private_note", "occurred_at_utc": "...", "count": 1, "intensity": 3, "trigger_tags": ["late_night"], "note": "..." }`

---

### 3.8 Goals & Planning (`M08`)

#### 18. `goals`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `parent_goal_id` | `Uuid` | `FK → goals.id SET NULL`, nullable | Self-hierarchy (no cycles) |
| `horizon` | `String(15)` | `NN`, `CK IN ('daily','weekly','monthly','long_term')` | Time horizon |
| `domain_tag` | `String(30)` | `NN DEFAULT 'general'` | Category tag |
| `title` | `String(200)` | `NN` | Goal statement |
| `description` | `Text` | nullable | Success criteria |
| `priority` | `String(5)` | `NN DEFAULT 'p2'`, `CK IN ('p1','p2','p3')` | Priority |
| `metric_type` | `String(15)` | `NN DEFAULT 'boolean'`, `CK IN ('boolean','numeric','percentage')` | Progress style |
| `target_value` | `Numeric(12, 2)` | `NN DEFAULT 1`, `CK > 0` | Target |
| `current_value` | `Numeric(12, 2)` | `NN DEFAULT 0`, `CK >= 0` | Current progress |
| `unit` | `String(30)` | nullable | e.g., `problems`, `kg`, `hours` |
| `start_date` | `Date` | `NN` | Start date |
| `due_date` | `Date` | `NN` | Deadline |
| `is_pinned_today` | `Boolean` | `NN DEFAULT false` | Surfaces on M01 |
| `status` | `String(15)` | `NN DEFAULT 'active'`, `CK IN ('active','completed','paused','missed','cancelled')` | State |
| `completed_at_utc` | `DateTime(timezone=True)` | nullable | Completion time |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

- **Indexes:** `idx_goals_user_horizon_due (user_id, horizon, due_date, status)`

#### 19. `goal_logs`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | Client or server UUID |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `goal_id` | `Uuid` | `FK → goals.id CASCADE`, `NN` | Parent goal |
| `record_date` | `Date` | `NN` | Local date |
| `delta_value` | `Numeric(12, 2)` | `NN` | Change applied |
| `new_value` | `Numeric(12, 2)` | `NN` | Resulting value |
| `note` | `Text` | nullable | Optional |
| `logged_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Index:** `idx_goal_logs_goal_date (goal_id, record_date DESC)`

---

### 3.9 Scoring, Intelligence & Gamification (`M09`)

#### 20. `scoring_formula_versions` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `version` | `String(20)` | `PK` | e.g., `'v1.0.0'` |
| `name` | `String(120)` | `NN` | e.g., `'Baseline Objective Rubric v1'` |
| `description` | `Text` | `NN` | Change summary |
| `rubric_definition_json` | `JSON` | `NN` | Weights, caps, parameters |
| `is_deprecated` | `Boolean` | `NN DEFAULT false` | Forward deprecation flag |
| `released_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

#### 21. `daily_scores`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Local date |
| `formula_version` | `String(20)` | `FK → scoring_formula_versions.version`, `NN` | Immutable formula link |
| `total_score` | `Numeric(5, 2)` | nullable, `CK (0..100)` | Null if `< min_active_categories` |
| `raw_points_sum` | `Numeric(5, 2)` | `NN` | Sum of active category scores |
| `active_categories_count` | `Integer` | `NN`, `CK (0..10)` | Denominator count |
| `coverage_pct` | `Numeric(5, 2)` | `NN`, `CK (0..100)` | `logged/applicable * 100` |
| `is_valid_day` | `Boolean` | `NN DEFAULT false` | `active_categories_count >= 5` |
| `work_accuracy_index` | `Numeric(5, 2)` | nullable, `CK (0..100)` | Separate from total score |
| `consistency_index_14d` | `Numeric(5, 2)` | nullable, `CK (0..100)` | Rolling 14-day stability |
| `missing_policy_used` | `String(30)` | `NN` | e.g., `'normalize_active'` |
| `target_snapshot_json` | `JSON` | `NN` | Frozen copy of targets on that day |
| `is_current` | `Boolean` | `NN DEFAULT true` | Active version for this date |
| `computed_at_utc` | `DateTime(timezone=True)` | `NN` | Calculation timestamp |

- **Indexes:** `idx_daily_scores_user_date_curr (user_id, record_date DESC, is_current)`
- **Unique (Partial/Logical):** Enforce only one `is_current = true` row per `(user_id, record_date)` (partial unique index in SQLite/PG: `WHERE is_current = true`).

#### 22. `category_scores`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `daily_score_id` | `Uuid` | `FK → daily_scores.id CASCADE`, `NN` | Parent snapshot |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Denormalized for fast trend queries |
| `category_key` | `String(40)` | `NN`, `CK IN (...)` | Exact 10 canonical keys (see §3.10) |
| `score` | `Numeric(4, 2)` | nullable, `CK (0..10)` | Null when `missing` or `rest_exempt` |
| `objective_component` | `Numeric(4, 2)` | nullable, `CK (0..10)` | Objective sub-score |
| `subjective_component` | `Numeric(4, 2)` | nullable, `CK (0..10)` | Subjective sub-score |
| `data_status` | `String(15)` | `NN`, `CK IN ('logged','partial','rest_exempt','missing')` | Missing-data honesty flag |
| `inputs_snapshot_json` | `JSON` | `NN` | Exact inputs & provenance for audit tooltip |

- **Unique:** `UQ (daily_score_id, category_key)`
- **Index:** `idx_cat_scores_user_cat_date (user_id, category_key, record_date DESC)`

#### 23. `gamification_events` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `record_date` | `Date` | `NN` | Event date |
| `event_type` | `String(25)` | `NN`, `CK IN ('daily_xp','streak_bonus','achievement','manual_adjust')` | Kind |
| `code` | `String(60)` | `NN` | e.g., `'ach_7d_valid_streak'` (unique per user for achievements) |
| `xp_delta` | `Integer` | `NN` | Positive XP earned |
| `metadata_json` | `JSON` | nullable | Display context |
| `created_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Index:** `idx_gamification_user_date (user_id, record_date DESC)`

---

### 3.10 Canonical `category_key` Values (Exact Match with `SCORING.md`)
1. `study_productivity`
2. `digital_discipline`
3. `nutrition`
4. `fitness_activity`
5. `sleep_recovery`
6. `personal_habits`
7. `financial_discipline`
8. `goal_completion`
9. `time_management`
10. `self_discipline_consistency`

---

### 3.11 Review & Reflection (`M10`)

#### 24. `reflections`
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `period_type` | `String(10)` | `NN`, `CK IN ('daily','weekly','monthly')` | Scope |
| `period_key` | `String(10)` | `NN` | `2026-12-20` \| `2026-W51` \| `2026-12` |
| `mood_rating` | `Integer` | nullable, `CK (1..5)` | Subjective |
| `energy_rating` | `Integer` | nullable, `CK (1..5)` | Subjective |
| `wins_text` | `Text` | nullable | What went well |
| `friction_text` | `Text` | nullable | Obstacles |
| `missed_targets_json` | `JSON` | nullable | `[{category_key, reason_code, note}]` |
| `next_focus_text` | `Text` | nullable | Primary adjustment |
| `freeform_markdown` | `Text` | nullable | Journal entry |
| `honesty_check_completed` | `Boolean` | `NN DEFAULT false` | Feeds Cat 10 (`self_discipline_consistency`) |
| `created_at_utc` / `updated_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |
| `version` | `Integer` | `NN DEFAULT 1` | Optimistic concurrency |

- **Unique:** `UQ (user_id, period_type, period_key)`

---

### 3.12 Synchronization (`sync`)

#### 25. `sync_devices` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `device_name` | `String(100)` | `NN` | e.g., `Pixel 7` / `Manual Fallback` |
| `platform` | `String(20)` | `NN`, `CK IN ('android','web_pwa','manual_virtual')` | Platform |
| `app_version` | `String(30)` | nullable | Companion version |
| `token_hash` | `String(64)` | nullable | SHA-256 hex hash of bearer token (never raw token) |
| `last_sync_at_utc` | `DateTime(timezone=True)` | nullable | Stale-sync monitoring |
| `revoked_at_utc` | `DateTime(timezone=True)` | nullable | Instant token revocation |
| `created_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Index:** `idx_sync_devices_user (user_id, revoked_at_utc)`

#### 26. `sync_batches` *(supporting)*
| Column | SQLAlchemy Type | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `Uuid` | `PK` | UUIDv4 |
| `user_id` | `Uuid` | `FK → users.id CASCADE`, `NN` | Tenant |
| `device_id` | `Uuid` | `FK → sync_devices.id CASCADE`, `NN` | Uploading device |
| `client_batch_id` | `Uuid` | `NN` | Idempotency key |
| `payload_type` | `String(30)` | `NN` | e.g., `'app_usage'` |
| `record_count` | `Integer` | `NN`, `CK >= 0` | Records received |
| `upserted_count` | `Integer` | `NN`, `CK >= 0` | Records written |
| `status` | `String(20)` | `NN`, `CK IN ('applied','duplicate','rejected')` | Outcome |
| `error_message` | `Text` | nullable | Diagnostics (no PII/secrets) |
| `received_at_utc` | `DateTime(timezone=True)` | `NN` | UTC |

- **Unique:** `UQ (user_id, client_batch_id)`

---

## 4. Private Data Isolation Architecture

1. **Zero Relational Leakage:** `private_vault_entries` shares no FK with any analytics, study, habit, goal, or reflection table.
2. **Cryptographic Isolation & At-Rest Storage (`OD-02` / `R-06` M1 Amendment):** The current Ubuntu host root partition (`/dev/nvme0n1p7`) is unencrypted `ext4` (preserved as-is; no in-place LUKS conversion). Owner-only POSIX permissions (`0o700` on `backend/data/`, `0o600` on SQLite files) provide OS user-level access control only—**not** encryption at rest. Before implementing the Private Vault in **M2**, evaluate `gocryptfs` or an equivalent user-space encrypted storage solution. Do not store sensitive personal records in plaintext; once implemented in M2, each row in `private_vault_entries` will use a unique 12-byte random nonce (`os.urandom(12)`) and **AES-256-GCM** keyed by an Argon2id-derived 256-bit key held exclusively in volatile memory while unlocked. **AAD = `user_id.bytes + id.bytes`** binds ciphertext to both owner and row, preventing row-swap attacks.
3. **Opaque Metadata:** `entry_bucket` uses neutral codes (`e1`, `e2`, ...) so even raw SQLite inspection cannot reveal whether an entry represents masturbation/frequency tracking, urges, or private notes.
4. **Strict Service Gate:** Only `modules/vault/service.py` may query `private_vault_entries`, and every endpoint requires a valid unlocked `X-Vault-Token` (returning `423 Locked` otherwise).
5. **Independent Wipe:** `DELETE /api/v1/vault/wipe` deletes all rows for `user_id`, zeroes vault passcode/salt if requested, and runs `VACUUM` on SQLite.

---

## 5. Timezone & Historical Preservation Rules

- **UTC Instants + Local `record_date`:** Every timestamp is stored in UTC; every daily aggregate binds to an explicit `record_date` captured in the user's active timezone. Traveling from `Asia/Kolkata` to `UTC` will **never** retroactively shift past days.
- **Immutability of Historical Scores:**
  - When a user updates `targets_json`, historical `daily_scores` keep their original `target_snapshot_json`.
  - If a user explicitly opts to re-score a past date under a newer formula version (`v2.0.0`), the previous `daily_scores` row flips `is_current = false` and a **new** row is inserted with `is_current = true`—preserving audit history.
- **Soft Archiving:** `habits` and `tracked_apps` use `is_archived` / `is_tracked` rather than hard deletes so past `habit_logs` and `app_usage` charts stay intact.

---

## 6. SQLite → PostgreSQL Migration Checklist

1. Ensure `alembic/env.py` configures `render_as_batch=True` for SQLite compatibility.
2. Provision PostgreSQL 16+ database and set `DATABASE_URL=postgresql+psycopg://...`.
3. Run `alembic upgrade head` against empty PostgreSQL schema.
4. Verify partial unique index (`daily_scores WHERE is_current = true`) and sentinel category uniqueness on `budgets` created cleanly.
5. Run deterministic export script from SQLite → import script into PostgreSQL preserving all UUIDs, `Decimal` strings, binary `nonce`/`ciphertext`, and UTC timestamps.
6. Compare row counts per table (all 27 tables) and SHA-256 checksums of `daily_scores.total_score` series before cutover.
