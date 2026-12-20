# ARCHITECTURE.md — SANKALPA Technical Architecture & Feasibility

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Architecture Pattern:** Local-First Modular Monolith  
> **Status:** Approved M0 Baseline (Finalized 2026-12-21)  
> **Research Date:** 2026-12-20  
> **Related Docs:** [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md)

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

### 3.2 Backend Modular Monolith Boundaries

```mermaid
flowchart TD
    Routers["FastAPI API Layer (/api/v1/*)"]

    subgraph Core["Core Infrastructure"]
        Auth["auth\n(Argon2id, JWT, Device Tokens)"]
        Crypto["crypto\n(AES-256-GCM, Key Session)"]
        TZ["timezones & config"]
        Session["SQLAlchemy 2.0 Session & Pragmas"]
    end

    subgraph Domains["Domain Services (M01-M10)"]
        M01["M01 command_centre (read-aggregator)"]
        M02["M02 study"]
        M03["M03 screen_time"]
        M04["M04 nutrition"]
        M05["M05 fitness"]
        M06["M06 finance"]
        M07["M07 habits"]
        M07V["M07 vault (strictly isolated)"]
        M08["M08 goals"]
        M09S["M09 scoring (Formula v1.0.0)"]
        M09A["M09 analytics & gamification"]
        M10["M10 reflections"]
        Sync["sync (batches, backup, export)"]
    end

    Data[("SQLite (MVP) / PostgreSQL (Future)")]

    Routers --> Auth
    Routers --> Domains
    M01 --> M02 & M03 & M04 & M05 & M06 & M07 & M08 & M09S
    M09S --> M02 & M03 & M04 & M05 & M06 & M07 & M08 & M10
    M09A --> M09S
    Sync --> M03
    M07V --> Crypto
    Domains --> Session --> Data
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

## 4. Component Responsibilities & Module Boundaries

| Module / Layer | Owns Tables (Write) | Allowed Read Dependencies | Prohibited Access |
| :--- | :--- | :--- | :--- |
| `auth` | `users`, `auth_sessions`, `user_settings` (auth/vault metadata) | None | Must never expose password hashes, refresh token hashes, or salts |
| `M01 command_centre` | None (pure read aggregator) | Public DTOs from M02–M09 | **Never** accesses `private_vault_entries` |
| `M02 study` | `study_sessions`, `study_tasks` | `goals` (display link validation) | Direct SQL into other modules |
| `M03 screen_time` | `tracked_apps`, `app_usage` | `sync_devices` | Direct access to vault or finance |
| `M04 nutrition` | `meals`, `hydration_logs` | `user_settings.targets_json` | Cross-module writes |
| `M05 fitness` | `workouts`, `sleep_records`, `body_metrics` | `daily_records` (rest flag) | Cross-module writes |
| `M06 finance` | `expenses`, `budgets` | `daily_records` (zero-spend flag) | Cross-module writes |
| `M07 habits` | `habits`, `habit_logs` | `user_settings` | **Never** reads `private_vault_entries` |
| `M07 vault` | `private_vault_entries` | `auth` / `crypto` only | Never exposed to M01, M10, search, or default export |
| `M08 goals` | `goals`, `goal_logs` | `study_tasks` (optional link) | Auto-mutating scoring tables |
| `M09 scoring` | `scoring_formula_versions`, `daily_scores`, `category_scores` | Typed daily summaries from M02–M08, M10 | Raw vault payloads (unless explicit opt-in boolean in memory) |
| `M09 analytics` | `gamification_events` | `daily_scores`, `category_scores`, read summaries | Raw vault payloads |
| `M10 reflections` | `reflections` | `daily_scores`, `category_scores` (summary prompts) | Raw vault payloads |
| `sync` | `sync_devices`, `sync_batches` | Delegates `app_usage` writes to M03 service | Bypassing M03 validation/upsert rules |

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

### 5.2 Endpoint Map

| Group | Base Path | Key Operations |
| :--- | :--- | :--- |
| Health & Setup | `/api/v1/health`, `/api/v1/setup` | Liveness, DB check, first-run single-user onboarding wizard |
| Auth & Settings | `/api/v1/auth/*`, `/api/v1/settings` | Login, refresh cookie, logout, targets JSON, timezone, currency, hide-private toggle |
| M01 Command Centre | `/api/v1/command-centre/today` | Single aggregated daily snapshot (score, KPIs, pinned daily goals, XP/streak) |
| M02 Study & Work | `/api/v1/study/sessions`, `/api/v1/study/tasks`, `/api/v1/study/summary` | Timer start/stop, session CRUD, DSA tasks, revision queue, accuracy summary |
| M03 Digital Discipline | `/api/v1/screen-time/apps`, `/api/v1/screen-time/usage`, `/api/v1/screen-time/trends` | `tracked_apps` CRUD, manual fallback, daily/weekly/monthly trends, stale-sync check |
| M04 Nutrition | `/api/v1/nutrition/meals`, `/api/v1/nutrition/hydration`, `/api/v1/nutrition/summary` | Meal CRUD + template copy, quick water logs, daily macro rollups |
| M05 Fitness & Recovery | `/api/v1/fitness/workouts`, `/api/v1/fitness/sleep`, `/api/v1/fitness/metrics`, `/api/v1/fitness/rest-day` | Workout CRUD, sleep CRUD, body metrics, 7-day rolling weight, rest-day toggle |
| M06 Finance | `/api/v1/finance/expenses`, `/api/v1/finance/budgets`, `/api/v1/finance/zero-spend`, `/api/v1/finance/summary` | Expense CRUD, filters, monthly budgets, zero-spend confirmation, burn rate |
| M07 Habits | `/api/v1/habits`, `/api/v1/habits/{id}/logs`, `/api/v1/habits/matrix` | Build/avoid habits CRUD, archive, daily toggles, Habit Strength %, 30-day matrix |
| M07 Private Vault | `/api/v1/vault/unlock`, `/api/v1/vault/lock`, `/api/v1/vault/entries`, `/api/v1/vault/wipe` | Passcode setup/unlock/lock, encrypted CRUD (requires `X-Vault-Token`), independent wipe |
| M08 Goals | `/api/v1/goals`, `/api/v1/goals/{id}/logs` | 4-horizon CRUD, parent-child hierarchy, progress logs, overdue filters |
| M09 Scoring & Analytics | `/api/v1/scores/daily/{date}`, `/api/v1/scores/recalculate`, `/api/v1/analytics/trends`, `/api/v1/analytics/correlations`, `/api/v1/analytics/compare`, `/api/v1/gamification/summary` | Score snapshots, recalculation, 7/30/90-day charts, Pearson `r` (`n >= 14`), XP/achievements |
| M10 Reflections | `/api/v1/reflections/{period_type}/{period_key}`, `/api/v1/reflections/search` | Daily/weekly/monthly upsert, missed-target reasons, auto-summary context, search |
| Sync, Backup & Export | `/api/v1/sync/devices`, `/api/v1/sync/app-usage`, `/api/v1/backups`, `/api/v1/export` | Device pairing/revocation, idempotent batch ingestion, online backup, JSON/CSV export |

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
| **Web Session** | Short-lived JWT access token (`15 min`, in-memory) + persistent server-side `auth_sessions` hashed opaque refresh token (`SHA-256` in DB) delivered via `HttpOnly`, `SameSite=Lax` cookie (`14 days`) with single-use rotation, persistent logout revocation, expiration, and family-wide reuse detection | Same + `Secure` flag over HTTPS + strict CSRF/CORS |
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
| **Append-Only Logs** | `study_sessions`, `meals`, `hydration_logs`, `workouts`, `expenses`, `goal_logs` | Client-generated UUID (`id`) | Deduplicate by UUID (`ON CONFLICT DO NOTHING` / ignore duplicate); edits use `updated_at` LWW |
| **Android Telemetry** | `app_usage` | `(user_id, device_id, record_date, package_name)` | Authoritative upsert from Android: replace row when incoming `foreground_ms` is newer (`updated_at`) or larger within the same local day |
| **Toggle / Daily Keyed** | `habit_logs`, `sleep_records`, `reflections`, `daily_records` | Natural unique key per user + date/period | Last-Write-Wins (LWW) using server-validated `updated_at_utc` + `version` integer |
| **Mutable Config / Goals** | `habits`, `goals`, `tracked_apps`, `budgets`, `user_settings` | UUID + `version` column | Optimistic concurrency (`version` match); conflict returns `409` or merges non-overlapping fields and logs conflict notice |

### 8.3 Timezone Handling Rules
- Store **every** instant timestamp in UTC (`DateTime(timezone=True)`).
- Store the user's active IANA timezone (e.g., `Asia/Kolkata`) in `user_settings.timezone` and capture the originating timezone (`source_timezone`) on `app_usage` and `sync_batches`.
- Store an explicit logical `record_date` (`DATE`, e.g., `2026-12-20`) on daily-scoped tables so historical days **never** shift retroactively if the user travels across timezones later.
- **Boundary conventions:**
  - `sleep_records`: attributed to **wake-up date** in user's local timezone.
  - `app_usage`: aggregated by Android strictly within local `[00:00:00.000, 23:59:59.999]`.
  - `study_sessions` / `workouts`: attributed to **start date** in user's local timezone (optional midnight split deferred to future).

---

## 9. Offline Support

| Client | Static Shell Caching | Dynamic Read Cache | Offline Write Outbox | Sync Trigger |
| :--- | :--- | :--- | :--- | :--- |
| **Web / PWA (Ubuntu & Mobile Browser)** | `vite-plugin-pwa` (Workbox `generateSW` precaches JS/CSS/fonts/icons) | IndexedDB snapshot of last 30 days (excluding Private Vault plaintext!) | IndexedDB mutation queue (`outbox` store with UUID, endpoint, method, payload, retry count) | Browser `online` event, periodic retry, manual "Sync Now" badge |
| **Android Companion (M6–M7)** | Native Kotlin APK | Room SQLite local tables | Room `sync_outbox` table | `WorkManager` periodic (15–60 min) + expedited manual sync |

> **Security Rule for Offline Caches:** Decrypted Private Vault payloads are **never** written to browser `localStorage`, `sessionStorage`, service worker Cache API, or unencrypted IndexedDB.

---

## 10. Data Ownership, Backup, Export & Future Deployment

### 10.1 Backups
- Automated daily local backup (via script + optional systemd user timer or in-app trigger) using Python `sqlite3.Connection.backup()` into a timestamped directory (default retention: 14 daily + 6 monthly backups).
- Every backup runs `PRAGMA quick_check;` and verifies checksum before marking healthy.
- Optional user-managed encrypted backup copy (e.g., `age` / GPG / Syncthing folder).

### 10.2 Export & Hard Deletion
- **Standard Export:** `GET /api/v1/export?format=json|csv` outputs all user-owned non-vault tables.
- **Vault Export:** Separate endpoint requiring active `X-Vault-Token`; exports encrypted or explicitly decrypted JSON on user confirmation only.
- **Account Deletion:** Deletes `users` row (`ON DELETE CASCADE` removes all child rows) followed by `VACUUM;` on SQLite to reclaim disk pages.

### 10.3 Future Public Multi-User Deployment Strategy
When evolving from personal tool to public SaaS (no rewrite required):
1. Deploy FastAPI monolith behind Caddy/Nginx (TLS 1.3) with `2–4` Uvicorn workers.
2. Swap SQLite → managed **PostgreSQL 16+** (`alembic upgrade head` + data migration script).
3. Move static frontend build to CDN or reverse-proxy static root.
4. Enable strict registration, rate limiting, email verification, and client-side E2EE for Private Vault.
5. Only split components or introduce Redis if measured concurrency/latency bottlenecks actually emerge.
