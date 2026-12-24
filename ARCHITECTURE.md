# ARCHITECTURE.md — SANKALPA Technical Architecture & Feasibility

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Architecture Pattern:** Local-First Configurable Modular Monolith (Hybrid Relational Core + Typed JSON Payload + Materialized Summaries)  
> **Status:** **Approved Platform Architecture v2.0 (`ARD-01`–`ARD-15`, 2026-12-21)**  
> **Research Date:** 2026-12-20  
> **Last Updated:** 2026-12-24 *(M7 RC on `milestone/m7-security-polish-v1`: global OWASP headers/CSP, production OpenAPI disable, bounded rate limiting, strict `X-Request-ID`, Alembic `NullPool`, PG 16+ DDL compile verified)*  
> **Related Docs:** [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) · [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md)

---

## 1. Technical Research & Feasibility Validation

All technical choices below were validated against official documentation and primary sources on **2026-12-20**. Each area explicitly separates **Verified Capabilities**, **Limitations / Caveats**, and **Assumptions**.

### 1.1 Area A — Android Tracking (`UsageStatsManager` & Background Execution)

**Primary Sources (checked 2026-12-20):**
- [Android UsageStatsManager Reference](https://developer.android.com/reference/android/app/usage/UsageStatsManager)
- [Android UsageEvents.Event Reference](https://developer.android.com/reference/android/app/usage/UsageEvents.Event)
- [Android WorkManager Persistent Work](https://developer.android.com/develop/background-work/background-tasks/persistent)
- [Android Doze & App Standby](https://developer.android.com/training/monitoring-device-state/doze-standby)
- [Android Package Visibility (API 30+)](https://developer.android.com/training/package-visibility)
- [Android Network Security Configuration](https://developer.android.com/privacy-and-security/security-config)

| Aspect | Verified Capability | Verified Limitation / Caveat | SANKALPA Design Decision |
| :--- | :--- | :--- | :--- |
| **Usage Permission** | `android.permission.PACKAGE_USAGE_STATS` grants access to other packages' usage history. | Protected system permission; cannot be requested via normal runtime popup. Must check via `AppOpsManager.checkOpNoThrow(OPSTR_GET_USAGE_STATS, ...)` and redirect user to `Settings.ACTION_USAGE_ACCESS_SETTINGS`. | Onboarding checklist guides user directly to Usage Access settings and displays live grant status. |
| **Event vs Aggregate APIs** | `queryUsageStats()` returns buckets (`INTERVAL_DAILY`, `WEEKLY`, `MONTHLY`, `YEARLY`, `BEST`). `queryEvents()` returns chronological millisecond-precision lifecycle events. | `MOVE_TO_FOREGROUND` / `MOVE_TO_BACKGROUND` were **deprecated in Android 10 (API 29)** in favor of `ACTIVITY_RESUMED` and `ACTIVITY_PAUSED`. `INTERVAL_DAILY` buckets can misalign across OEM builds and timezone shifts. | Set `minSdk = 29`. Aggregate primarily via `queryEvents()` (`ACTIVITY_RESUMED` → `ACTIVITY_PAUSED`/`STOPPED`) clipped strictly to local `[00:00:00, 23:59:59.999]`; keep `INTERVAL_DAILY` only as sanity check/fallback. |
| **OS Retention Window** | System keeps recent raw events and daily buckets for querying after app restarts. | Retention is short and varies across AOSP/OEM builds (typically ~7 days for raw events/daily stats; upper bounds around 30 days max before older queries return empty). | Persist daily aggregates locally in **Room** at least daily (plus on app open) so historical data never expires. |
| **Background Execution** | `WorkManager` (`PeriodicWorkRequest` min 15 min, `OneTimeWorkRequest`, `setExpedited()` on 2.7+) schedules durable jobs via `JobScheduler`. | **Doze** defers regular jobs until maintenance windows; `Rare`/`Restricted` App Standby buckets heavily throttle background runs; aggressive OEM killers (MIUI, Samsung, OnePlus, Oppo) may suspend workers. | Never assume exact-minute sync. Sync opportunistically via WorkManager + manual "Sync Now" button + battery optimization exemption prompt. |
| **Sideloaded APKs (Android 13+)** | Personal APK can be installed directly without Google Play fees or review. | Android 13 (API 33+) **Restricted Settings** can block sideloaded apps from enabling certain sensitive permissions until user taps "Allow restricted settings" in App Info. | Document one-time sideload setup instructions inside the companion onboarding screen. |
| **App Labels / Icons** | `PackageManager` resolves user-friendly labels/icons for tracked apps. | Android 11+ (API 30+) package visibility filters require `<queries>` declarations or `QUERY_ALL_PACKAGES` (strictly policed on Google Play). | Acceptable for personal sideloaded builds; prefer launcher-intent `<queries>` if ever publishing to Play Store. |
| **Network Security** | HTTPS works out of the box; `network_security_config.xml` configures domain policies. | **Cleartext HTTP is blocked by default since Android 9 (API 28).** | **Approved (`OD-03`):** Use **Tailscale HTTPS** for Android-to-laptop sync in v1.0 (no cleartext LAN HTTP required by default). |

- **Approved v1.0 Scope (`OD-04`):** User's primary Android phone runs Android 10 (API 29) or newer. v1.0 ships as a **personal sideloaded APK**, avoiding Play Store `PACKAGE_USAGE_STATS` / `QUERY_ALL_PACKAGES` review until any future public release.

### 1.2 Area B — Frontend Stack

**Primary Sources (checked 2026-12-20):**
- [React](https://react.dev/) · [TypeScript Docs](https://www.typescriptlang.org/docs/) · [Vite Guide](https://vite.dev/guide/)
- [Tailwind CSS v4 + Vite](https://tailwindcss.com/docs/installation/using-vite)
- [Recharts](https://recharts.org/en-US/) · [vite-plugin-pwa](https://vite-pwa-org.netlify.app/)

| Aspect | Verified Capability | Verified Limitation / Caveat |
| :--- | :--- | :--- |
| **Build & Styling** | Vite + React 19 + TypeScript + **Tailwind CSS v4** (`@tailwindcss/vite` plugin, CSS-first `@import "tailwindcss";` and `@theme` tokens; no `tailwind.config.js`). | Verify any third-party UI library supports Tailwind v4 CSS-first theming before adopting. |
| **Charts** | **Recharts (`>=2.15`)** supports React 19 with SVG + `ResponsiveContainer`. | Some transitive helpers (e.g., `react-is`) can emit strict npm peer-dependency warnings on React 19; pin compatible versions cleanly in M1. |
| **PWA & Offline** | `vite-plugin-pwa` (Workbox `generateSW` / `injectManifest`) caches static shell assets for instant offline loading. | Service workers require HTTPS or `localhost`. Caching static assets alone does **not** persist offline `POST`/`PATCH` mutations reliably—requires an explicit **IndexedDB outbox** queue. |

- **Observed Local Toolchain (2026-12-20):** Node `v24.22.3`, npm `11.19.1`, git `2.53.0`.

### 1.3 Area C — Backend & Database Stack

**Primary Sources (checked 2026-12-20):**
- [FastAPI SQL Databases](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Alembic Batch Mode for SQLite](https://alembic.sqlalchemy.org/en/latest/batch.html)
- [SQLite WAL Mode](https://www.sqlite.org/wal.html) · [SQLite Foreign Keys](https://www.sqlite.org/foreignkeys.html) · [SQLite Backup API](https://www.sqlite.org/backup.html)
- [Python `sqlite3.Connection.backup`](https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup)

| Aspect | Verified Capability | Verified Limitation / Caveat |
| :--- | :--- | :--- |
| **Python Runtime** | Target Python `3.12` with FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic. | Host OS currently has **`Python 3.14.4`**. **Approved (`OD-01`):** Pin **Python `3.12`** via `uv`/`pyenv` in M1 for guaranteed prebuilt wheel compatibility (`pydantic-core`, `argon2-cffi`, `cryptography`, `sqlalchemy`). |
| **Portable ORM Types** | SQLAlchemy 2.0 generic `Uuid`, `DateTime(timezone=True)`, `Numeric(p, s)`, and `JSON` compile cleanly to both SQLite and PostgreSQL. | SQLite stores `DateTime` as ISO-8601 text (no native tz offset math) and `Uuid` as `CHAR(36)`. Application code must always pass timezone-aware UTC `datetime` objects and avoid dialect-specific SQL. |
| **SQLite Integrity & Concurrency** | `WAL` mode allows concurrent readers during a single writer. | `PRAGMA foreign_keys = ON;` is **disabled by default** in SQLite and must run per connection. Single-writer limit requires `busy_timeout = 5000;` and short transactions. |
| **Schema Migrations** | Alembic `render_as_batch=True` handles SQLite's limited `ALTER TABLE` via safe copy-and-move while emitting native `ALTER TABLE` on PostgreSQL. | Batch migrations rely on reflection and require `PRAGMA foreign_keys` care during table rebuilds—always test `upgrade` and `downgrade` against a temp DB copy. |
| **Online Backups** | Python `sqlite3.Connection.backup()` produces a transactionally consistent snapshot even under active WAL writes. | Raw OS `cp`/`shutil.copy` on a live WAL database risks missing uncommitted `-wal` frames or corruption. Always follow backups with `PRAGMA quick_check;`. |

### 1.4 Area D — Synchronization

**Primary Sources (checked 2026-12-20):**
- [Android Offline-First Architecture](https://developer.android.com/topic/architecture/data-layer/offline-first)
- [Android NsdManager (mDNS Discovery)](https://developer.android.com/develop/connectivity/network-ops/connect-devices-wirelessly/nsd)

- **Verified:** Room + WorkManager forms the official offline-first persistence/sync pattern. `NsdManager` can discover local `.local` LAN services, though modern Android enforces stricter local-network permission/privacy controls and multicast reliability varies across home routers.
- **Limitation:** Off-LAN sync requires a reachable endpoint. Rather than risky router port forwarding, **Tailscale / WireGuard** mesh VPN is recommended for private encrypted laptop-to-phone sync outside home Wi-Fi without exposing the server publicly.

### 1.5 Area E — Security & Privacy

**Primary Sources (checked 2026-12-20):**
- [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [Python `cryptography` AESGCM](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM)
- [SQLCipher Documentation](https://www.zetetic.net/sqlcipher/documentation/)

- **Verified:** **Argon2id** (`argon2-cffi`) with OWASP minimum baseline (`memory_cost=19456` KiB, `time_cost=2`, `parallelism=1`) resists GPU/ASIC cracking. **AES-256-GCM** (`AESGCM`) provides authenticated encryption with fresh 12-byte random nonces (`os.urandom(12)`) and AAD integrity binding.
- **Tradeoff (`OD-02` — Approved):** **SQLCipher** (`sqlcipher3`) transparently encrypts the entire SQLite file + WAL at rest, but adds native C compilation/packaging complexity and complicates standard SQLite inspection tools. **Approved v1.0 decision:** **Ubuntu LUKS full-disk encryption + application-level AES-256-GCM for `private_vault_entries`** (`sqlcipher3` excluded from v1.0).

---

## 2. Architectural Overview & Hardware Budget

### 2.1 Why a Modular Monolith?
A single FastAPI backend + single SQLite file + static Vite React PWA avoids distributed failure modes, eliminates container/broker memory overhead, keeps debugging linear, and still enforces clean internal module boundaries matching `M01`–`M10`.

| Rejected Technology | Reason Excluded in v1.0 |
| :--- | :--- |
| Microservices / K8s | Unnecessary network latency, ops overhead, and memory footprint for 1 user (or early cloud multi-user) |
| Redis / Celery | SQLite WAL + in-process tasks + OS cron/systemd timer handle single-node workloads easily |
| Vector DBs / LLM Frameworks | Product relies on deterministic math, versioned rubrics, and classical statistics (Pearson `r`) |

### 2.2 Hardware Resource Budget (`Intel i5-1334U`, ~14 GiB RAM)

| Component | Est. RAM (Idle / Active) | Notes |
| :--- | :--- | :--- |
| FastAPI (1 Uvicorn worker) + SQLAlchemy | ~80–150 MiB | Plenty of throughput for personal + LAN sync workloads |
| SQLite WAL file (in-process) | ~20–60 MiB page cache | Sub-millisecond local reads for years of personal data |
| Vite Dev Server / Built Static PWA | ~120–250 MiB (dev) / ~0 MiB (static served) | Production build served directly or via lightweight local static mount |
| **Total Runtime** | **~250–500 MiB** | Leaves >12 GiB free for VS Code, browser, and Android Studio/Gradle builds |

---

## 3. System Architecture Diagrams

### 3.1 High-Level System Context

```mermaid
flowchart LR
    subgraph Laptop["Ubuntu Linux Laptop (Local-First Host)"]
        Browser["Web / PWA Client\n(React + TS + Tailwind v4 + Recharts)"]
        IDB["IndexedDB\n(Offline Outbox Queue)"]
        API["FastAPI Modular Monolith\n(Python 3.12 pinned, Uvicorn)"]
        DB[("SQLite DB\n(WAL + FK ON)")]
        Backup[("Encrypted/Verified\nLocal Backups")]
        Browser <--> IDB
        Browser <-->|"REST JSON /api/v1"| API
        API <-->|"SQLAlchemy 2.0"| DB
        API -->|"sqlite3.backup()"| Backup
    end

    subgraph Phone["Android Smartphone (minSdk 29)"]
        Companion["Kotlin Companion App\n(Jetpack Compose)"]
        USM["UsageStatsManager\n(queryEvents)"]
        Room[("Room Local DB\n+ Sync Outbox")]
        WM["WorkManager\n(Periodic + Expedited)"]
        USM --> Companion
        Companion --> Room
        Room --> WM
    end

    WM -->|"Tailscale HTTPS\n(Encrypted Mesh Sync)"| API
```

### 3.2 Backend Modular Monolith Boundaries (Platform v2.0)

```mermaid
flowchart TD
    Routers["FastAPI API Layer (/api/v1/*)"]

    subgraph Core["Core Infrastructure (Preserved from M1)"]
        Auth["auth\n(Argon2id, JWT, auth_sessions,\nreset tokens [ARD-13])"]
        Email["email (ARD-13 / Q2)\n(ResendEmailProvider via httpx)"]
        Settings["settings\n(user_settings, coverage, tz)"]
        Crypto["crypto (Gated Vault)\n(AES-256-GCM)"]
        Session["SQLAlchemy 2.0 Session & Pragmas"]
    end

    subgraph Platform["Core Platform Modules (ARD-01..ARD-07)"]
        WS["workspaces\n(Workspaces & 1-level Categories)"]
        Trk["trackers\n(Builder, 10-Type Validator, Rating Engine, Entries)"]
        Tpl["templates\n(10 Starters + User Templates)"]
        Cal["calendar\n(Summaries, Presets, Manual Marks, Rebuild)"]
        Dash["dashboard\n(Widgets sm/md/lg & Today Read)"]
        Scr["scoring\n(v1.0.0 Preserved + v2.0.0 Declarative)"]
        Ref["reflections\n(Core Daily/Period Notes)"]
        Ana["analytics\n(Trends, Pearson r, XP/Streaks)"]
        Tel["telemetry & sync (M6–M7)\n(connector_key, UsageStats, Batches)"]
        Vault["vault (Gated ARD-07 / R-06)\n(STRICTLY ISOLATED)"]
    end

    Data[("SQLite 3 WAL (Initial)\nPostgreSQL 16+ (Future)")]

    Routers --> Auth
    Auth -.->|"Optional HTTPS\n(disabled by default)"| Email
    Routers --> Platform
    Tpl --> WS
    Tpl --> Trk
    Trk --> WS
    Trk --> Cal
    Tel --> Trk
    Dash --> Cal
    Dash --> Scr
    Dash --> Trk
    Scr --> Cal
    Scr --> Trk
    Scr --> Ref
    Ana --> Cal
    Ana --> Scr
    Vault --> Crypto
    Platform --> Session --> Data
    Auth --> Session
```

### 3.3 Android Offline-First Sync & Idempotent Ingestion

```mermaid
sequenceDiagram
    autonumber
    participant OS as Android UsageStatsManager
    participant Agg as Local Aggregator
    participant Room as Room DB & Outbox
    participant WM as WorkManager
    participant API as FastAPI /api/v1/sync/app-usage
    participant DB as SQLite DB

    OS->>Agg: queryEvents(localDayStart, localDayEnd)
    Agg->>Agg: Pair ACTIVITY_RESUMED -> PAUSED/STOPPED\nClip to midnight boundaries
    Agg->>Room: Upsert DailyAppUsage(recordDate, packageName, foregroundMs)
    WM->>Room: Read pending unsynced batches
    WM->>API: POST batch {client_batch_id, device_id, timezone, records[]}
    Note over WM,API: Bearer hashed device token over Tailscale HTTPS
    API->>DB: Check sync_batches(client_batch_id) for idempotency
    alt Batch already processed
        API-->>WM: 200 OK (already_processed: true)
    else New batch
        API->>DB: Upsert app_usage on (user_id, device_id, record_date, package_name)
        API->>DB: Insert sync_batches status='applied'
        API->>DB: Trigger M09 daily score recalculation (affected dates)
        API-->>WM: 200 OK {accepted, upserted, server_time_utc}
    end
    WM->>Room: Mark records synced
```

### 3.4 Private Vault Unlock & Encrypted Read/Write

```mermaid
sequenceDiagram
    autonumber
    participant UI as Web UI (/habits)
    participant API as FastAPI /api/v1/vault/*
    participant KDF as Argon2id / Key Cache
    participant AEAD as AES-256-GCM
    participant DB as SQLite private_vault_entries

    UI->>API: POST /vault/unlock {passcode}
    API->>KDF: Verify passcode against user_settings.vault_passcode_hash
    alt Invalid passcode
        API-->>UI: 403 Forbidden (rate-limited)
    else Valid passcode
        KDF->>KDF: Derive 32-byte key (Argon2id + vault_kdf_salt)\nStore in ephemeral TTL memory cache (5 min)
        API-->>UI: 200 OK {vault_session_token, expires_at_utc}
    end

    UI->>API: POST /vault/entries (X-Vault-Token + JSON payload)
    API->>AEAD: nonce = os.urandom(12)\nAAD = user_id || entry_id\nciphertext = encrypt(key, nonce, json, AAD)
    API->>DB: Store (id, user_id, record_date, opaque_type, nonce, ciphertext, tag)
    API-->>UI: 201 Created (masked metadata)

    Note over UI,KDF: On lock, logout, or 5-min idle timeout: zero key from cache
```

---

## 4. Component Responsibilities & Key Architectural Pipelines

| Module / Layer | Owns Tables (Write) | Allowed Read Dependencies | Prohibited Access |
| :--- | :--- | :--- | :--- |
| `auth` | `users`, `auth_sessions`, `password_reset_tokens` *(ARD-13)* | `core/email.py` *(optional, `ARD-13`)* | Must never expose password hashes, refresh/reset token hashes, raw tokens, or `RESEND_API_KEY` |
| `settings` | `user_settings` | None | Must never bypass optimistic concurrency (`version`) |
| `workspaces` | `workspaces`, `tracker_categories` | None | Must reject reserved core slugs and subcategory depth `> 1` |
| `trackers` | `trackers`, `tracker_fields`, `tracker_entries` | `workspaces` (ownership check) | Must never accept unvalidated `values_json`, invalid/overlapping rating ranges, or foreign-user IDs |
| `templates` | `tracker_templates` | `workspaces`, `trackers` | Must never copy personal entry records into saved templates |
| `calendar` | `tracker_daily_summaries`, `calendar_status_presets`, `calendar_day_marks`, `daily_records` | `trackers`, `tracker_fields`, `tracker_entries` | Must never treat `unlogged` as `missed` failure; **never** includes `visibility = 'private'` trackers in Overall Calendar |
| `dashboard` | `dashboard_widgets` | `calendar`, `scoring`, `trackers`, `workspaces` | **Never** reads `private_vault_entries` or binds `visibility = 'private'` trackers (`422`) |
| `scoring` | `scoring_formula_versions`, `daily_scores`, `tracker_score_snapshots` | Typed daily DTOs from `calendar`, `trackers`, `reflections` | Zero `eval()`/user code; never reads raw vault payloads; private trackers excluded unless explicit opt-in |
| `reflections` | `reflections` | `daily_scores` (context prompts) | **Never** accesses `private_vault_entries` |
| `analytics` | Read-only (no owned write tables) | `tracker_daily_summaries`, `daily_records`, `daily_scores`, `tracker_score_snapshots`, `reflections`, `trackers`, `workspaces`, `tracker_categories` | Zero writes; excludes `visibility = 'private'` trackers (`422` on explicit private ID) and private snapshots |
| `gamification` *(M5)* | `gamification_events` | `tracker_daily_summaries` (standard only), `daily_records`, `daily_scores`, `reflections`, `user_settings.gamification_enabled` | Append-only idempotent ledger (`uq_gamification_user_code`); never mutates scores or deletes history; zero private metadata |
| `telemetry` / `sync` *(M6–M7)* | `sync_devices`, `sync_batches`, `tracked_apps`, `app_usage` | Delegates tracker updates to `trackers` service via `connector_key` | Bypassing `trackers/validator.py` or idempotency checks |
| `vault` *(gated `ARD-07`)* | `private_vault_entries` | `auth` / `crypto` only | Never exposed to dashboards, calendars, templates, search, or default export |

### 4.1 Core Platform Mechanisms
1. **Dynamic Field Validation Pipeline (`trackers/validator.py`):** Every `POST`/`PATCH` entry builds a strict runtime Pydantic v2 validation pass from active `tracker_fields` definitions — enforcing exact `Decimal` serialization for `number`/`currency`, `is_required`, bounds, valid `select`/`multi_select` keys, checklist integrity, and DoS caps (`<= 20` active fields/tracker, `<= 50` checklist items, `<= 30` options, `<= 4,000` chars text, `<= 32 KiB` total `values_json`, zero user regex, zero `eval()`). Archived field keys are preserved read-only on historical edits.
2. **Materialized Daily Summaries, Manual Marks & Deterministic Rebuild (`calendar/summary_service.py`, `marks_service.py`, `presets_service.py`):** Every entry create/update/delete, per-tracker manual mark mutation (`calendar_day_marks`), or `daily_records` flag update recomputes the affected `(user_id, tracker_id, record_date)` row inside the same DB transaction. Because `tracker_daily_summaries` is purely derived from canonical records (`tracker_entries`, `trackers`, `tracker_fields`, `calendar_day_marks`, `daily_records`), calling `rebuild_daily_summary` / `rebuild_tracker_summaries` (or `POST /api/v1/calendar/rebuild`) safely wipes and regenerates exact identical state. Overall manual marks (`scope_type = 'overall'`, `tracker_id = NULL`) operate independently without requiring any tracker.
3. **DB + API Ownership & Core Separation (IDOR Prevention):** All tenant tables carry `user_id NOT NULL FK -> users.id ON DELETE CASCADE`. Every repository query filters `.where(Model.user_id == current_user_id)`. Services verify that **every** referenced FK (`workspace_id`, `category_id`, `parent_category_id`, `tracker_id`, `preset_id`, widget target IDs inside `config_json`) belongs to `current_user_id`, returning `404` on mismatch. Reserved core slugs keep user workspaces (`/w/:slug`) strictly separated from Core System routes.
4. **Future Android Telemetry & Sync Integration Path (No Schema Redesign):** `sync_devices`, `sync_batches` (`payload_type`: `'app_usage'` | `'tracker_entries'`), `tracked_apps`, and `app_usage` attach cleanly to the platform core. Trackers opt into telemetry via `trackers.connector_key` (e.g., `'android_app_usage'`); ingested records land in `tracker_entries` with `source = 'telemetry'`, partial-unique `client_entry_id`, `version` optimistic concurrency, UTC `occurred_at_utc`, and local `record_date`.
5. **Declarative Per-Tracker Rating Engine (`trackers/rating_engine.py` — Approved `ARD-09`):** Pure deterministic evaluator supporting `range_tiers` (8th whitelisted declarative rule) plus 6 single-field rules (`binary`, `threshold_linear`, `cap_decay`, `target_band`, `scale_linear`, `checklist_ratio`) over exact Python `Decimal` and configurable `scale_min`/`scale_max`. Validates ordered non-overlapping contiguous range boundaries (rejecting overlaps/inversions/unintended gaps via `422 RATING_RULE_OVERLAP`), treats missing/unlogged/exempt data as `NULL` (never `0`), emits structured `rating_explanation_json`, and remains strictly decoupled from overall Daily Performance Score (`scoring_enabled`). Zero `eval()`, `exec()`, or user scripts.
6. **Private Tracker Access Controls & Log/Error Redaction (Approved `ARD-11` / `Q7`):** Ordinary private trackers (`trackers.visibility = 'private'`) rely on **session authentication, `hide_private_mode`, and strict backend authorization** — **NOT encryption and NOT a separate security boundary** (explicitly distinct from the gated AES-256-GCM Private Vault [`ARD-07` / `R-06` / `Q9`]). Excluded by default from `GET /trackers`, Overall Calendar, Dashboard widgets (`422 PRIVATE_TRACKER_DISALLOWED_ON_DASHBOARD`), `Cmd/Ctrl + K`, Analytics, and Default Exports; `scoring_enabled = false` until explicit confirmation; dedicated separate calendar (`/trackers/:id?tab=calendar`). `backend/app/core/logging.py` and `errors.py` are extended so `notes`, `values_json`, `target_config_json`, `target_snapshot_json`, `condition_label`, private tracker names/descriptions, and raw validation input echoes never leak into logs or `422`/`500` responses.
7. **Optional Email Password Recovery Pipeline (`core/email.py` & `modules/auth/*` — Approved `ARD-13`, `Q2`, `Q3`):** Preserves the local-first M1 CLI (`app.cli.recover_account`) while adding an optional `EmailProvider` protocol + `ResendEmailProvider` (`POST https://api.resend.com/emails` via **`httpx` runtime dep [`Q2`]**). Disabled by default (`EMAIL_RECOVERY_ENABLED=false`). When disabled, `POST /api/v1/auth/forgot-password` returns `503 EMAIL_RECOVERY_UNAVAILABLE` before any DB lookup. When enabled, it stores only SHA-256 digests of 256-bit reset tokens (`password_reset_tokens`, **`30`-min TTL default [`Q3`]**), builds links solely from `APP_PUBLIC_BASE_URL` (no Host-header poisoning), always returns uniform `202 Accepted` (even on Resend/network outages, revoking the failed token with `revoked_reason='delivery_failed'`), consumes tokens atomically in one transaction while revoking all active `auth_sessions` (`revoked_reason='password_changed'`), scrubs API keys/raw tokens from logs, and applies `Referrer-Policy: no-referrer` + client URL token stripping.
8. **Reusable Multi-Entry, Universal Modes & Aggregation Pipeline (`trackers/target_evaluator.py` + `trackers/aggregation_engine.py` — *Approved `ARD-15`, `Q10`–`Q12`, 2026-12-21*):** Domain-agnostic engine supporting both universal tracking modes orthogonal to `entry_mode`: `manual_input` (typed fields + optional non-forcing `reference_target`) and `yes_no` supporting both `simple_binary` (nullable `target_config_json`, no numeric target required) and `threshold_condition` (declarative 6 operators `lt`/`lte`/`gt`/`gte`/`eq`/`neq`, exact `Decimal` target value, unit — zero `eval()` or hardcoded domain thresholds; `422 INVALID_TARGET_CONFIG`; `409 TRACKING_MODE_LOCKED` once entries exist). Enforces the **single-authoritative-outcome XOR rule** (`simple_binary`: `achieved` only, rejecting `observed_value` w/ `422 OBSERVED_VALUE_UNSUPPORTED`; `threshold_condition`: `achieved` XOR `observed_value`, rejecting both w/ `422 AMBIGUOUS_TARGET_INPUT`). Stores actual `observed_value` (`Decimal` string) and `evaluation_source` (`direct_answer` | `observed_value`) alongside `achieved` in `tracker_entries.values_json`, keeps `primary_boolean_value` as the canonical evaluated outcome, and freezes **only** target configuration & evaluation metadata in `tracker_entries.target_snapshot_json` (editing `observed_value` re-evaluates strictly against the frozen snapshot). `multi_entry` `yes_no` preserves every timestamped entry and resolves conflicting same-day answers deterministically with default `multi_entry_conflict_policy = 'partial'` (`status_kind='partial'`, `status_key='mixed_achieved'`, `completion_ratio = A/N`). Reserved `yes_no` keys (`achieved`, `observed_value`, `evaluation_source`) cannot be shadowed (`422 RESERVED_FIELD_KEY`). Computes exact Python `Decimal` rollups (`SUM`, `AVG`, `MIN`, `MAX`, `COUNT`, plus `latest`; **zero floating-point arithmetic** for currency or numeric aggregation) with **`0` new tables / `0` additional columns** (`25` canonical / `11` M2 preserved) and Expense/Nutrition kept strictly as configurable templates, never hardcoded modules. Enforces unit validation (`unit <= 20` chars, ISO 4217 currency match, never silently summing mismatched units/currencies) and aggregation-mode compatibility (`422 INCOMPATIBLE_AGGREGATION_MODE`; `yes_no` boolean exposes `count`, `latest`, `achieved_count`, `not_achieved_count`, `achievement_rate` — never silently aggregating `values_json.observed_value` as a numeric metric). Enforces `ARD-09` rating compatibility (`binary` only on `yes_no`; `422 INCOMPATIBLE_RATING_RULE` for numeric-only rules). Stores per-field daily stats (including `unit_snapshot`) in `tracker_daily_summaries.field_aggregates_json` and explicit origin in `tracker_daily_summaries.status_source` (`entry`, `manual_mark`, `exemption`, `unlogged`) to distinguish achieved, mixed/partial, not achieved, manually marked, and unlogged states (deterministically rebuildable via `POST /api/v1/calendar/rebuild`). `GET /api/v1/trackers/{id}/aggregations` produces deterministic, testable reports (ascending period order, deterministic group order with `group_key` tie-breaker, `ROUND_HALF_UP`) over persisted `record_date` across `daily`, `weekly` (aligned to `user_settings.week_start_day`), `monthly`, and `custom` (`<= 400` days) windows, plus dynamic `group_by_field_key` (disjoint single-valued partitions vs non-disjoint `multi_select` with `is_disjoint_partition: false`, `share_pct: null`, and explicit `overlap_notice`; explicit `uncategorized` bucket; `Q11`). Empty buckets return `has_entries: false`, `entry_count: 0`, `count: 0`, `sum/avg/min/max: null`, while explicit numerical zero remains valid (`Q12`). Cross-date `PATCH` recomputes both old and new `record_date` summaries; deleting the final entry resets derived numeric/rating fields while preserving explicit marks/exemptions; config changes apply forward-only without silently reinterpreting historical entries (`409 ENTRY_MODE_CONFLICT` on `multi_entry → single_daily` when multi-entry days exist; `Q10`). Enforces strict `user_id` ownership (`404`), `ARD-11` private tracker authorization, and strict independence from both per-tracker ratings (`ARD-09`) and global `v2.0.0` scoring (`ARD-05`).

---

## 5. API Architecture

### 5.1 Conventions
- **Base prefix:** `/api/v1`
- **Format:** UTF-8 JSON; ISO-8601 UTC timestamps (`Z`); logical dates `YYYY-MM-DD`; decimal money/scores serialized as numeric strings (e.g., `"180.50"`) to prevent JS float drift where exact precision matters.
- **OpenAPI:** Auto-generated by FastAPI at `/openapi.json` and `/docs` (disabled in future public prod if desired).
- **Idempotency:** Sync endpoints require `client_batch_id` (UUID); create endpoints accept optional `client_id` (UUID) for offline-outbox deduplication.
- **Error Envelope:**
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "duration_minutes must be between 1 and 1440",
      "details": { "field": "duration_minutes" },
      "request_id": "req_01J..."
    }
  }
  ```

### 5.2 Endpoint Map (`/api/v1/*`)

| Group | Base Path(s) | Key Operations |
| :--- | :--- | :--- |
| Health, Setup, Auth & Settings *(M1 Live; Reset `ARD-13` M2; Self-Service M6)* | `/health`, `/setup/*`, `/auth/*` (`recovery-status`, `forgot-password`, `reset-password`, `change-password`, `sessions`, `sessions/revoke-others`), `/account`, `/settings` | Liveness, first-run wizard, Argon2id + persistent rotating refresh, optional Resend email recovery, password change, active session view/revoke, confirmed hard account delete (`CASCADE` + `VACUUM`), editable settings (**backward-compatible `targets_json` & `version` contract preserved**) |
| Workspaces & Categories *(M2)* | `/workspaces`, `/workspaces/{id}/categories`, `/categories/{id}` | User module CRUD, reorder, archive/restore (default), safe delete (`ARD-14`: `DELETE /categories/{id}` `SET NULL`, `DELETE /workspaces/{id}` `409` if non-empty, **no force delete [`Q5`]**), reserved-slug guard, max 1-level subcategories |
| Trackers, Fields & Rating Preview *(M2)* | `/trackers`, `/trackers/{id}/fields`, `/trackers/rating-preview` | Custom Tracker Builder CRUD (nullable `workspace_id` [`Q4`] & confirmed `DELETE /trackers/{id}` [`ARD-14`]; `visibility`: `'standard'` default \| `'private'` explicit), archive/restore, immutable `field_key`, status/rating (`range_tiers`)/scoring config, live rating preview |
| Entries & Aggregations *(M2)* | `/trackers/{id}/entries`, `/entries/{id}`, `/trackers/{id}/aggregations` *(Approved `ARD-15`)* | Dynamic runtime-validated entry CRUD, `client_entry_id` idempotency, transactional rollup + rating evaluation, deterministic read-only period (`daily`/`weekly`/`monthly`/`custom`) & `group_by_field_key` aggregation |
| Templates *(M2)* | `/templates`, `/templates/{id}/instantiate` | 10 `system_starter` + `user_custom` templates, save-from-tracker (no personal data) |
| Calendar, Presets, Manual Marks & Summaries *(M2–M3 Live)* | `/calendar/status-presets`, `/calendar/marks`, `/calendar/marks/{date}`, `/calendar/month`, `/calendar/day/{date}/summaries` (`?include_entries=true`), `/calendar/rebuild`, `/calendar/heatmap` (`?year=&tracker_id=`), `/calendar/week` (`?date=&include_archived=`), `/trackers/{id}/calendar/month`, `/trackers/{id}/calendar/heatmap`, `/trackers/{id}/calendar/marks/{date}` | Status presets, zero-tracker overall & per-tracker manual date marks + notes, Monthly/Daily/Per-Tracker (M2) & Yearly leap-year-aware Heatmap / Weekly Mon–Sun Matrix (M3), batched day entries, day flags, deterministic summary rebuild (**excludes private trackers from overall views; `422` on `/calendar/heatmap?tracker_id=<private>`**) |
| Dashboard *(M2–M3 Live)* | `/dashboard/today`, `/dashboard/widgets`, `/dashboard/widgets/reorder`, `/dashboard/widgets/reset` | Single batched read (`today_summary`, `tracker_snapshots`, `workspace_snapshots`, `overall_streak`, 91d `recent_heatmap` + bound standard `tracker_heatmaps`, overall `recent_notes`), customizable bento widgets (`add`/`remove`/`pin`/`reorder`/`sm`/`md`/`lg`, `MAX_WIDGETS_PER_USER=24`, atomic restore defaults; rejects private trackers with `422`) |
| Scoring `v2.0.0` *(M4 Live)* | `/scoring/daily/{date}`, `/scoring/daily/{date}/history`, `/scoring/range`, `/scoring/formulas`, `/scoring/formulas/{version}/activate`, `/scoring/recalculate`, `/scoring/validate-rule` | Immutable snapshots (`v1.0.0` preserved + `v2.0.0` + custom versions), 8 declarative rules, scoped explicit recalculation, private masking |
| Reflections *(M4 Live)* | `/reflections`, `/reflections/search`, `/reflections/{period_type}/{period_key}` | Core daily/weekly/monthly lookup/upsert/delete, missed-target standard tracker validation, search, log redaction (zero Vault leakage) |
| Analytics & Gamification *(M5 Live)* | `/analytics/overview`, `/analytics/trends`, `/analytics/breakdown`, `/analytics/compare`, `/analytics/correlations`, `/analytics/gamification`, `/gamification/profile`, `/gamification/history`, `/gamification/achievements`, `/gamification/sync` | Read-only exact-`Decimal` trends (`daily`/`weekly`/`monthly`/`yearly`), workspace/category/tracker breakdown, period comparison, Pearson `r` (`n >= 14`, zero-variance safe, non-causation disclaimer), decoupled append-only XP ledger, levels, non-punishing streaks w/ 1/7d grace token, 22 catalog rewards, idempotent sync |
| Backups & Export *(M6 Planned)* | `/backups`, `/backups/{filename}/verify`, `/export` | Online SQLite backups (`sqlite3.Connection.backup()`, SHA-256 manifest, retention, CLI-only restore), Decimal-exact JSON & formula-safe CSV ZIP export (`ARD-11` private exclusion by default) |
| Telemetry & Sync *(M8 Planned)* | `/sync/devices`, `/sync/app-usage`, `/sync/tracker-entries` | Device pairing/revocation, idempotent batches, `connector_key` telemetry bridge |
| Private Vault *(Gated `ARD-07`)* | `/vault/unlock`, `/vault/lock`, `/vault/entries`, `/vault/wipe` | Separate passcode, `X-Vault-Token`, `423 Locked` default, independent wipe |

---

## 6. Database & Migration Strategy

Full table-by-table design lives in [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md).
- **Engine:** SQLite 3 (WAL mode, `foreign_keys = ON`, `busy_timeout = 5000`, `synchronous = NORMAL`) via SQLAlchemy 2.0.
- **Portability Rules:** Use only `Uuid`, `DateTime(timezone=True)`, `Numeric(p, s)`, `Date`, `Integer`, `Boolean`, `String`, `Text`, and `JSON`. Zero SQLite-only functions (`strftime`, `GLOB`) inside core domain queries.
- **Migrations:** Alembic with `render_as_batch=True` in `alembic/env.py` for both online and offline modes.
- **Future PostgreSQL Migration:** Change `DATABASE_URL` to `postgresql+psycopg://...`, run `alembic upgrade head`, transfer data via deterministic Python export/import script preserving UUIDs and UTC timestamps, and verify row counts + score checksums.

---

## 7. Authentication, Authorization & Security

| Layer | Personal Local Mode (MVP) | Future Public Multi-User Mode |
| :--- | :--- | :--- |
| **Account Setup** | One-time local setup wizard creates single primary user (`users`) with Argon2id password hash | Standard registration/invite flow with email verification |
| **Password Recovery** | **Always available (offline):** M1 local CLI `python -m app.cli.recover_account --email <email>` (no HTTP endpoint in M1). **Optional (`ARD-13`):** Resend HTTPS email recovery via `httpx` (`Q2`), `EMAIL_RECOVERY_ENABLED=false` default, SHA-256 hashed single-use **`30`-min** (`Q3`) expiring tokens, anti-enumeration (`503` pre-DB disabled / uniform `202` enabled), full `auth_sessions` revocation, credentials strictly in gitignored `.env`, requires outbound internet only for recovery email | Same provider abstraction (`EmailProvider`) with production verified domain & strict rate limiting |
| **Web Session** | Short-lived JWT access token (`15 min`, in-memory) + persistent server-side `auth_sessions` hashed opaque refresh token (`SHA-256` in DB) delivered via `HttpOnly`, `SameSite=Lax` cookie (`14 days`) with single-use rotation, persistent logout revocation, expiration, family-wide reuse detection, immediate access-token revocation (`SEC-M1`), placeholder secret rejection (`SEC-L1`), dummy Argon2id timing protection (`SEC-L2`), atomic conditional rotation (`SEC-L3`), cookie/token log redaction (`SEC-L4`), and frontend Web Locks cross-tab refresh coordination (`8f21e00`) | Same + `Secure` flag over HTTPS + strict CSRF/CORS |
| **Android Companion Auth** | One-time QR/code pairing issues random 256-bit device token; only SHA-256 hash stored in `sync_devices.token_hash`; revocable anytime | Same + per-device rate limiting & token expiry |
| **Private Vault (`M07`)** | Separate Argon2id vault passcode verifier + ephemeral AES-256-GCM key cached in memory (`5 min` TTL, zeroed on lock) | Option to move AES-256-GCM encryption client-side (zero-knowledge E2EE) |
| **Database at Rest** | **M1 `R-06` Amendment:** Host Ubuntu root (`/dev/nvme0n1p7`) is currently unencrypted `ext4` (preserved without in-place LUKS conversion). Owner-only filesystem permissions (`0o700` dir / `0o600` DB) provide OS user-level access control only—**not** encryption at rest. Evaluate `gocryptfs` or equivalent user-space encrypted storage before M2 Private Vault (`OD-02`, no `sqlcipher3` in v1.0). Never store sensitive personal records in plaintext | Managed PostgreSQL encrypted storage + client-side vault E2EE |
| **API Transport** | `127.0.0.1` loopback by default; **Tailscale HTTPS** for Android sync (`OD-03`) | Reverse proxy (Caddy/Nginx) with TLS 1.3 |
| **Multi-User Isolation** | Every query scoped by `user_id == current_user.id` from day one | Same + optional PostgreSQL Row-Level Security (RLS) |

---

## 8. Synchronization, Conflict Resolution & Timezone Handling

### 8.1 Network Discovery & Transport
1. **Primary — Approved v1.0 (`OD-03`):** **Tailscale HTTPS** private mesh VPN (encrypted end-to-end, works on both home Wi-Fi and mobile data, zero router port forwarding, no cleartext LAN HTTP needed).
2. **Optional Fallback (Offline Home LAN only):** Manual server URL/QR pairing or optional `NsdManager` (`_sankalpa._tcp.local.`) discovery if operating strictly without Tailscale (still preferring pinned TLS).
3. **Transport Security:** Tailscale HTTPS certificates by default; avoid `cleartextTrafficPermitted="true"` in v1.0 Android builds unless explicitly opted in for air-gapped debugging.

### 8.2 Offline Queue & Conflict Resolution Matrix

| Entity Class | Examples | Primary Key / Idempotency | Conflict Resolution Strategy |
| :--- | :--- | :--- | :--- |
| **Tracker Entries** | `tracker_entries` (multi-entry & single-daily logs across all custom/starter trackers) | Client-generated UUID `id` + partial unique `(user_id, client_entry_id)` | Deduplicate by `client_entry_id` (`ON CONFLICT DO NOTHING` / return existing); edits use `version` optimistic concurrency (`409 VERSION_CONFLICT`) |
| **Android Telemetry** | `app_usage` (mapped into opted-in trackers via `connector_key`) | `(user_id, device_id, record_date, package_name)` | Authoritative upsert from Android: replace row when incoming `foreground_ms` is newer (`updated_at_utc`) or larger within the same local day |
| **Daily Records & Calendar Marks** | `daily_records`, `calendar_day_marks` *(`ARD-10`)*, `reflections` | Natural unique key per `(user_id, record_date)` / `(user_id, tracker_id, record_date)` / `(user_id, period_type, period_key)` | Optimistic concurrency (`version` match) with Last-Write-Wins fallback only for offline replay notices |
| **Derived Rollups** | `tracker_daily_summaries` | `(user_id, tracker_id, record_date)` | Never synced directly; deterministically recomputed from canonical `tracker_entries`, `calendar_day_marks`, and `daily_records` (`POST /api/v1/calendar/rebuild`) |
| **Mutable Config / Schema** | `workspaces`, `tracker_categories`, `trackers`, `tracker_fields`, `tracker_templates`, `dashboard_widgets`, `tracked_apps`, `user_settings` | UUID + `version` column | Optimistic concurrency (`version` match); conflict returns `409 VERSION_CONFLICT` |

### 8.3 Timezone Handling Rules
- Store **every** instant timestamp in UTC (`DateTime(timezone=True)`).
- Store the user's active IANA timezone (e.g., `Asia/Kolkata`) in `user_settings.timezone` and capture the originating timezone (`source_timezone`) on `app_usage` and `sync_batches`.
- Store an explicit logical `record_date` (`DATE`, e.g., `2026-12-20`) on daily-scoped tables so historical days **never** shift retroactively if the user travels across timezones later.
- **Boundary conventions:**
  - Sleep-type trackers (`starter.sleep_recovery`): attributed to **wake-up date** in user's local timezone.
  - `app_usage` telemetry: aggregated by Android strictly within local `[00:00:00.000, 23:59:59.999]`.
  - Session-type `tracker_entries` (e.g., `starter.study_productivity` / `starter.fitness_activity`): attributed to **start date** in user's local timezone (`OD-08`; optional midnight split deferred to future).
  - Multi-entry `record_date` derivation & aggregation grouping *(Approved `ARD-15`, 2026-12-21)*: if `record_date` is omitted on `POST`, derive deterministically via `occurred_at_utc.astimezone(ZoneInfo(user_settings.timezone)).date()` (reject naive datetimes with `422`). Group **all** daily, weekly, monthly, and custom aggregations strictly by persisted `record_date` (never re-converting historical `occurred_at_utc` using a newer timezone), aligning weekly buckets strictly to `user_settings.week_start_day` (default `1` = Monday) and monthly buckets to calendar months.

---

## 9. Offline Support

| Client | Static Shell Caching | Dynamic Read Cache | Offline Write Outbox | Sync Trigger |
| :--- | :--- | :--- | :--- | :--- |
| **Web / PWA (Ubuntu & Mobile Browser — M6 Read-Only)** | `vite-plugin-pwa` (Workbox `generateSW` precaches JS/CSS/self-hosted fonts/icons) | Read-only Cache API allowlist of safe non-private `GET` endpoints (excludes `/auth/*`, `/backups*`, `/export*`, `/trackers/:id*`, private queries, & Vault; purged on logout/expiry/delete) | **Deferred beyond M6** (strictly read-only offline in M6; zero offline entry creation/editing) | N/A in M6 (mutations require live local server) |
| **Android Companion (M8 Planned, `v1.1.0`)** | Native Kotlin APK | Room SQLite local tables | Room `sync_outbox` table | `WorkManager` periodic (15–60 min) + expedited manual sync |

> **Security Rule for Offline Caches:** Decrypted Private Vault payloads, ordinary private tracker payloads, auth/session responses, backups, and exports are **never** written to browser `localStorage`, `sessionStorage`, service worker Cache API, or unencrypted IndexedDB.

---

## 10. Data Ownership, Backup, Export & Future Deployment

### 10.1 Backups & CLI-First Restore (M6 Implemented)
- Automated daily local backup (via `app.cli.backup` + optional `systemd --user` timer `sankalpa-backup.timer`) or manual in-app trigger (`POST /api/v1/backups`) using Python `sqlite3.Connection.backup()` into `backend/data/backups/` (`0o700` dir / `0o600` files; default retention: 14 daily + 6 monthly).
- Every backup runs `PRAGMA quick_check;` and `PRAGMA foreign_key_check;`, computes a SHA-256 digest, and updates `manifest.json` atomically.
- **Restore is intentionally CLI-only (`python -m app.cli.restore --backup <file> --confirm`)** while the backend service is stopped — never via an HTTP database-replacement endpoint — and creates an automatic `pre_restore_*.db` safety backup first.
- Optional user-managed encrypted backup copy (e.g., `age` / GPG / Syncthing folder).

### 10.2 Export & Hard Deletion (M6 Implemented)
- **Standard Export:** `GET /api/v1/export?format=json|csv` exports user-owned non-vault tables with exact `Decimal` strings and CSV formula-injection protection; ordinary `visibility = 'private'` trackers are excluded by default (`ARD-11`) unless `include_private=true&confirm_private=true` is explicitly supplied. Auth credentials/tokens are always excluded.
- **Vault Export:** Separate gated endpoint (`ARD-07`) requiring active `X-Vault-Token`; exports encrypted or explicitly decrypted JSON on user confirmation only.
- **Account Deletion (`DELETE /api/v1/account`):** Requires Argon2id password re-verification, matching email, and exact confirmation phrase. Deletes `users` row (`ON DELETE CASCADE` removes owned child rows), then runs `PRAGMA wal_checkpoint(TRUNCATE);` + `VACUUM;` on SQLite.
  - *Realistic SQLite erasure limitation:* `DELETE` + `VACUUM` removes rows from active DB pages and compacts the file, but does **not** guarantee forensic/cryptographic erasure on SSD/NVMe wear-leveling blocks or unencrypted `ext4` journals (`R-06`). Existing files in `backend/data/backups/` and previously downloaded exports are not automatically erased.

### 10.3 Future Public Multi-User Deployment Strategy
When evolving from personal tool to public SaaS (no rewrite required):
1. Deploy FastAPI monolith behind Caddy/Nginx (TLS 1.3) with `2–4` Uvicorn workers.
2. Swap SQLite → managed **PostgreSQL 16+** (`alembic upgrade head` + data migration script).
3. Move static frontend build to CDN or reverse-proxy static root.
4. Enable strict registration, rate limiting, email verification, and client-side E2EE for Private Vault.
5. Only split components or introduce Redis if measured concurrency/latency bottlenecks actually emerge.

### 10.4 Ubuntu Desktop Local App Packaging (M6 Implemented)
- **Single-Origin Serving:** FastAPI optionally serves the built `frontend/dist/` SPA alongside `/api/v1/*` (`SERVE_FRONTEND_DIST=true`, strict path-traversal guard, JSON `404` boundary on `/api/*`), bound strictly to `127.0.0.1:8000` (zero Electron/Tauri overhead).
- **Managed Lifecycle:** `systemd --user` service (`sankalpa.service`) manages startup (`ExecStartPre` Alembic upgrade), restarts, and `journald` logging; optional `sankalpa-backup.timer` runs daily backups.
- **GNOME Launcher:** `sankalpa.desktop` invokes `scripts/sankalpa-desktop.sh`, ensures the backend passes `/api/v1/health`, and launches Chrome `--app=http://127.0.0.1:8000` with dedicated `StartupWMClass=sankalpa-app` (fallback chain: `chromium` → `xdg-open`), plus right-click `Stop SANKALPA Backend` action. Uninstall removes units/icon/`.desktop` while preserving `backend/data/` and `.env`.
