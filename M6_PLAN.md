# M6_PLAN.md — Desktop Experience, Backups, Export, Account Self-Service & Read-Only PWA

> **Milestone:** M6 (`milestone/m6-desktop-sovereignty-pwa`, branched from `master` @ `9609a3df4d21dcac2a7e2b8596423759a76ada47`)  
> **Schema Target:** **Zero new database migrations** (`0004_gamification_events` remains single head; `20` active tables of `25` canonical target)  
> **Architecture Baseline:** Modular monolith, local-first SQLite 3 WAL, strict `127.0.0.1` loopback binding, zero microservices/Redis/Celery/Docker/Electron/Tauri  
> **Status:** **Implemented & Verified on `milestone/m6-desktop-sovereignty-pwa` — awaiting explicit user approval for integration (NO merge/tag/push yet)**  
> **Related Docs:** [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) · [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) · [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md)

---

## 1. Scope Summary & Non-Goals

M6 delivers a **zero-terminal Ubuntu desktop experience**, **verifiable data sovereignty (backups, CLI-first restore, portable exports)**, **in-app account self-service**, and a **self-hosted, installable, strictly read-only offline PWA shell** — completing the core desktop-first foundation ahead of M7 (`v1.0.0` security audit, E2E, PostgreSQL dry-run & release) and M8 (`v1.1.0` Android companion, `0005_telemetry_and_sync` & cross-device sync).

### 1.1 In Scope for M6
- **A. Ubuntu Desktop Experience:** FastAPI single-origin production SPA + API serving, `systemd --user` backend service + optional daily backup timer, GNOME `.desktop` icon launching Chrome `--app=` mode with clean fallback chain, install/uninstall/startup/shutdown scripts, strictly bound to `127.0.0.1`.
- **B. Online SQLite Backup & Safe CLI Restore:** `sqlite3.Connection.backup()` online snapshots, `PRAGMA quick_check` & `PRAGMA foreign_key_check`, SHA-256 `manifest.json`, configurable daily/monthly retention pruning, backup management API + Settings UI, and a safe offline CLI restore workflow (no HTTP database replacement endpoint).
- **C. Portable Data Export (JSON & CSV):** Authenticated export of user-owned data, exact `Decimal` string preservation, `visibility = 'private'` tracker exclusion by default (`ARD-11`) with explicit opt-in confirmation, and CSV formula-injection neutralization.
- **D. Account Self-Service:** Change password, view and revoke active sessions (single or all others), and hard account deletion with Argon2id password re-verification, explicit confirmation phrase, `ON DELETE CASCADE`, `PRAGMA wal_checkpoint(TRUNCATE)` + `VACUUM`, and honest SQLite data-erasure disclosures.
- **E. Installable PWA Shell & Read-Only Offline Support:** Self-hosted `Inter` and `JetBrains Mono` fonts (eliminating external Google Fonts requests), `vite-plugin-pwa` installable manifest & Workbox shell precache, runtime read-only cache for non-private `GET` data, clear online/offline indicators & banner, and strict blocking of mutations while offline.
- **F. Settings & UX Reorganization:** Clean non-nested Settings layout preserving the existing Obsidian design tokens, sticky bottom Save/Discard bar, and 100% backward compatibility with `GET/PATCH /api/v1/settings`.

### 1.2 Explicit Non-Goals & Deferrals
- **No offline entry creation or editing in M6.** Mutating requests require the local SANKALPA server.
- **No IndexedDB mutation outbox or automatic background sync in M6** (deferred to M8 alongside Android/sync workflows).
- **No Android companion APK, `0005_telemetry_and_sync` migration, or Tailscale HTTPS pairing in M6** (moved to revised M8, `v1.1.0`).
- **No global CSP/security-header audit, Playwright E2E suite, PostgreSQL 16+ dry-run, or `v1.0.0` release tagging in M6** (scheduled for revised M7, `v1.0.0`).
- **No Private Vault (`000x_private_vault`) implementation in M6.** Vault remains independently gated pending separate `gocryptfs`/encrypted-storage evaluation (`ARD-07` / `R-06` / `Q9`).
- **No in-app HTTP database restore endpoint.** Restore is intentionally CLI-only.
- **No new database migrations** and **no new Python runtime dependencies** (stdlib `sqlite3`, `hashlib`, `fcntl`, `zipfile`, `csv`, `json`, `os`, `shutil`, `pathlib`).

---

## 2. Architecture Constraints & Dependency Inventory

### 2.1 Existing Architecture Preserved
- **Single modular monolith** in `backend/app/` (`FastAPI`, `Pydantic v2`, `SQLAlchemy 2.0`, `SQLite 3 WAL`, `PRAGMA foreign_keys = ON`, `0o700`/`0o600` filesystem permissions).
- **Schema head untouched:** `0004_gamification_events` (`20` active tables). Existing `AuthSession.revoked_reason` CHECK (`'rotated','logout','reuse_detected','password_changed','admin_revoked','expired'`) and `PasswordResetToken.revoked_reason` CHECK (`'superseded','password_changed','delivery_failed','expired'`) already support every M6 account self-service transition without schema changes.
- **Dev workflow preserved:** `scripts/dev.sh` (`uvicorn --reload` on `127.0.0.1:8000` + Vite dev server on `127.0.0.1:5173`) remains intact and unchanged.
- **Layering rule:** `router.py` → `service.py` → `repository.py` (or filesystem service for backups); every DB query scoped by `user_id == current_user.id`.

### 2.2 New Dependencies
| Layer | Package | Purpose | Approved Justification |
| :--- | :--- | :--- | :--- |
| Backend (`backend/pyproject.toml`) | **None** | — | Uses Python 3.12 stdlib exclusively (`sqlite3`, `hashlib`, `fcntl`, `zipfile`, `csv`, `tempfile`, `pathlib`) |
| Frontend (`frontend/package.json`) | `vite-plugin-pwa` (dev) | Workbox precaching, `manifest.webmanifest`, SW registration | Canonical stack dependency already specified in `ARCHITECTURE.md` §1.2 & `AGENTS.md` §4.2 |
| Frontend (`frontend/package.json`) | `@fontsource/inter`, `@fontsource/jetbrains-mono` | Self-hosted fonts in `dist/assets/` | Eliminates outbound `fonts.googleapis.com` requests for true offline typography & privacy |
| Host OS (`Ubuntu GNOME`) | **None** | Uses preinstalled `systemd --user`, `google-chrome`, `xdg-desktop-menu`, `gtk-update-icon-cache`, `notify-send`, `uv`, `node` | Already verified installed on the host |

### 2.3 Proposed File Layout Additions (During M6 Implementation)
```text
backend/app/
├── cli/
│   ├── backup.py             # Offline/timer SQLite online backup CLI
│   └── restore.py            # Safe CLI-only restore workflow with pre-restore safety backup
├── modules/
│   ├── backups/
│   │   ├── __init__.py
│   │   ├── router.py         # /api/v1/backups (no HTTP restore endpoint)
│   │   ├── schemas.py
│   │   └── service.py        # sqlite3.backup(), SHA-256 manifest, retention, flock guard
│   └── exports/
│       ├── __init__.py
│       ├── router.py         # /api/v1/export
│       ├── schemas.py
│       └── service.py        # Decimal-exact JSON + formula-safe CSV ZIP export
packaging/linux/
├── sankalpa.service.in       # systemd --user backend service template
├── sankalpa-backup.service.in # systemd --user oneshot backup service template
├── sankalpa-backup.timer     # daily user timer for automated backups
└── sankalpa.desktop.in       # GNOME desktop entry (Chrome app mode + StopBackend action)
scripts/
├── sankalpa-desktop.sh       # Start/health-check/launch Chrome --app= (+ --stop)
├── install_desktop.sh        # Build dist, install units, icon, .desktop, verify health
└── uninstall_desktop.sh      # Remove units/icon/.desktop while preserving DB/backups/.env
frontend/src/features/settings/
├── BackupExportSection.tsx   # Backups table, verify/delete, CLI restore box, JSON/CSV exports
└── AccountSecuritySection.tsx # Change password, active sessions, delete account modal
```

---

## 3. Section A — Ubuntu Desktop Experience

### 3.1 Single-Origin FastAPI Production Serving
Add typed settings to `backend/app/core/config.py`:
| Env Variable | Default | Validation / Notes |
| :--- | :--- | :--- |
| `SERVE_FRONTEND_DIST` | `false` | Keeps dev mode (`scripts/dev.sh`) completely unchanged |
| `FRONTEND_DIST_DIR` | `"../frontend/dist"` | Resolved relative to `backend/`; verified at startup when `SERVE_FRONTEND_DIST=true` |
| `BACKUP_DIR` | `"./data/backups"` | Created with `0o700` owner-only permissions |
| `BACKUP_RETENTION_DAILY` | `14` | `ge=1, le=90` |
| `BACKUP_RETENTION_MONTHLY` | `6` | `ge=0, le=36` |

**Routing & Static Safety Rules (`backend/app/main.py`):**
1. **Startup check:** When `serve_frontend_dist=True`, verify `dist_dir.resolve()` exists and contains `index.html`; fail fast with a clear startup error if missing (never serve a blank directory silently).
2. **Hashed assets:** Mount `/assets` strictly from `(dist_dir / "assets")` returning `Cache-Control: public, max-age=31536000, immutable`.
3. **Allowlisted root static files:** Serve only known top-level files inside resolved `dist_dir`: `favicon.svg`, `manifest.webmanifest`, `sw.js`, `registerSW.js`, `workbox-*.js`, and `pwa-*.png` / `apple-touch-icon.png` icons (with appropriate MIME types and `no-cache` for `sw.js` and `manifest.webmanifest`).
4. **Path traversal & symlink protection:** Reject any path containing `\x00`, `..`, backslashes, or resolving outside `dist_dir.resolve()` via `candidate.resolve().is_relative_to(dist_root)`. Return `404` without exposing host filesystem paths.
5. **SPA fallback:** For unmatched non-API `GET`/`HEAD` routes (e.g., `/calendar`, `/analytics`, `/w/study`, `/daily/2026-12-23`), serve `index.html` with `Cache-Control: no-cache`.
6. **Strict `/api` boundary:** Paths equal to `/api` or starting with `/api/` **must never** fall through to `index.html`; unmatched API paths always return the standard JSON `404 NOT_FOUND` error envelope.
7. **Strict loopback binding:** Desktop service binds strictly to `127.0.0.1:8000` (`APP_HOST=127.0.0.1`, `APP_PORT=8000`). No `0.0.0.0` binding, no LAN exposure, zero CORS needed on single origin (`http://127.0.0.1:8000`).

### 3.2 `systemd --user` Backend & Optional Daily Backup Timer
- **`packaging/linux/sankalpa.service.in`:**
  - `WorkingDirectory=@REPO_ROOT@/backend`
  - `EnvironmentFile=@REPO_ROOT@/backend/.env`
  - `Environment=SERVE_FRONTEND_DIST=true`
  - `Environment=FRONTEND_DIST_DIR=@REPO_ROOT@/frontend/dist`
  - `Environment=APP_HOST=127.0.0.1`
  - `Environment=APP_PORT=8000`
  - `ExecStartPre=@UV_BIN@ run alembic upgrade head`
  - `ExecStart=@UV_BIN@ run uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --workers 1`
  - `Restart=on-failure`, `RestartSec=3`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, stdout/stderr to `journald` (`systemctl --user status sankalpa.service`, `journalctl --user -u sankalpa.service`).
- **`packaging/linux/sankalpa-backup.service.in` & `sankalpa-backup.timer`:**
  - Runs daily (`OnCalendar=daily`, `Persistent=true`, `RandomizedDelaySec=10m`) executing `@UV_BIN@ run python -m app.cli.backup --prune --trigger scheduled`.
  - Enabled during install only when user opts in (`--with-backup-timer` flag, or enabled explicitly via `systemctl --user enable --now sankalpa-backup.timer`).

### 3.3 GNOME Desktop Icon & Launcher (`scripts/sankalpa-desktop.sh`)
- **`packaging/linux/sankalpa.desktop.in`:**
  - `Type=Application`, `Name=SANKALPA`, `Comment=Personal Discipline & Performance Intelligence Platform`, `Exec=@REPO_ROOT@/scripts/sankalpa-desktop.sh`, `Icon=sankalpa`, `Categories=Utility;Office;`, `Terminal=false`, `StartupNotify=true`, `StartupWMClass=sankalpa-app`, `Actions=StopBackend;`.
  - `[Desktop Action StopBackend]`: `Name=Stop SANKALPA Backend`, `Exec=@REPO_ROOT@/scripts/sankalpa-desktop.sh --stop`.
- **Startup Flow (`sankalpa-desktop.sh`):**
  1. Verify `http://127.0.0.1:8000/api/v1/health` first; if already healthy (e.g., running via `systemd --user` or already warm), skip straight to launching window.
  2. Otherwise, if `sankalpa.service` is installed (`systemctl --user list-unit-files sankalpa.service`), run `systemctl --user start sankalpa.service`.
  3. **Non-systemd fallback:** If no user unit is installed, start a detached single-worker Uvicorn process bound to `127.0.0.1:8000` with PID recorded in `${XDG_STATE_HOME:-$HOME/.local/state}/sankalpa/backend.pid` and logs in `backend.log` (`0o700` dir, `0o600` log).
  4. **Readiness polling:** Poll `http://127.0.0.1:8000/api/v1/health` every `200ms` up to `10s`. On timeout or failure, emit a desktop alert via `notify-send` (if present, else stderr) pointing to `journalctl --user -u sankalpa.service` and exit non-zero.
  5. **Browser app-mode launch & fallback chain:**
     - Primary: `google-chrome --app=http://127.0.0.1:8000 --class=sankalpa-app --user-data-dir="$HOME/.local/share/sankalpa/chrome-profile"` (chromeless standalone window, isolated dock icon/Alt+Tab grouping, preserves cookies/IndexedDB/SW cleanly).
     - Secondary fallback: `chromium` or `chromium-browser` with identical `--app=`, `--class=`, and `--user-data-dir=` flags.
     - Final fallback: `xdg-open http://127.0.0.1:8000` (with a subtle `notify-send` note that app-window mode was unavailable).
- **Shutdown Behavior:**
  - Closing the Chrome app window leaves `sankalpa.service` running warmly in the background (`~130–180 MiB` RSS) for instant relaunch and scheduled backups.
  - Explicit shutdown via `scripts/sankalpa-desktop.sh --stop` (or GNOME dock right-click **Stop SANKALPA Backend**): stops `sankalpa.service` if active, or terminates the fallback PID recorded in `backend.pid` (never blindly `pkill`ing unrelated processes).

### 3.4 Install & Uninstall Scripts
- **`scripts/install_desktop.sh [--with-backup-timer]`:**
  1. Verifies prerequisites (`uv`, `node`/`npm`, `backend/.env` present, valid `APP_HOST` loopback check).
  2. Runs `npm run build` in `frontend/` to produce `frontend/dist/`.
  3. Renders `packaging/linux/*.in` templates with actual repo path and `uv` binary path (zero hardcoded user paths in repo).
  4. Installs units into `~/.config/systemd/user/`, icon `frontend/public/favicon.svg` → `~/.local/share/icons/hicolor/scalable/apps/sankalpa.svg`, and desktop file → `~/.local/share/applications/sankalpa.desktop`.
  5. Runs `systemctl --user daemon-reload`, enables & starts `sankalpa.service` (and optional `sankalpa-backup.timer` when `--with-backup-timer`), refreshes caches (`gtk-update-icon-cache` / `xdg-desktop-menu` if present), and verifies `http://127.0.0.1:8000/api/v1/health`.
- **`scripts/uninstall_desktop.sh`:**
  1. Stops and disables `sankalpa-backup.timer` and `sankalpa.service` if present.
  2. Removes unit files, `~/.local/share/applications/sankalpa.desktop`, and `~/.local/share/icons/hicolor/scalable/apps/sankalpa.svg`; refreshes caches.
  3. **Explicitly preserves user data:** never deletes `backend/data/sankalpa.db`, `backend/data/backups/`, `backend/.env`, or Chrome profile data (prints exact paths in case the user wants manual cleanup).

### 3.5 Security, Failure Handling & Edge Cases (Section A)
- **Port `8000` already in use by dev server or another process:** Readiness check detects foreign response (non-SANKALPA health payload or unexpected process) and alerts user via `notify-send` instead of launching blindly.
- **No silent LAN exposure:** Installer rejects `APP_HOST` values other than `127.0.0.1` / `localhost` for desktop unit generation.
- **Logs:** Zero secrets dumped to `journald` (existing `SensitiveDataFilter` remains active).
- **Unit & Cookie Check:** Cookies on `http://127.0.0.1:8000` use `SameSite=Lax`, `HttpOnly`, and `COOKIE_SECURE=false` for local HTTP loopback (unchanged from M1). `APP_PUBLIC_BASE_URL` remains `http://127.0.0.1:8000` or user-configured URL when single-origin mode is used.

---

## 4. Section B — Online SQLite Backup & Safe CLI Restore

### 4.1 Backup Mechanism (`backend/app/modules/backups/service.py`)
1. **Strict SQLite Backup API:** Uses Python stdlib `sqlite3.Connection.backup(dst, pages=256, sleep=0.05)` — **never** `cp`, `shutil.copy`, or copying live `-wal`/`-shm` files directly.
2. **Atomic Creation Pipeline:**
   - Acquire process-local `threading.Lock` + advisory OS lock file (`<backup_dir>/.backup.lock` via `fcntl.flock(LOCK_EX | LOCK_NB)`); if locked, raise `409 BACKUP_IN_PROGRESS`.
   - Ensure `<backup_dir>` exists with `0o700` permissions.
   - Stream source SQLite DB to temp file `.<name>.tmp` inside `<backup_dir>` (`0o600`).
   - Run `PRAGMA quick_check;` (must equal `[("ok",)]`) and `PRAGMA foreign_key_check;` (must return `[]`) on the temp copy.
   - Read Alembic revision from `alembic_version` table (`None` if missing).
   - Compute streaming SHA-256 hex digest (`64 KiB` chunks).
   - Atomically promote via `os.replace(tmp_path, final_path)` where `final_path = sankalpa_backup_<YYYYMMDDTHHMMSSZ>.db` (UTC ISO compact; append `_2`.. if same-second collision).
   - Enforce `0o600` on backup file and `manifest.json`.
   - Update `manifest.json` atomically (`tmp` → `os.replace`).
   - Clean up `.tmp` file in `finally` on any failure.
3. **Manifest Schema (`<backup_dir>/manifest.json`, `0o600`):**
   ```json
   {
     "manifest_version": 1,
     "backups": [
       {
         "filename": "sankalpa_backup_20261224T030000Z.db",
         "created_at_utc": "2026-12-24T03:00:00Z",
         "size_bytes": 131072,
         "sha256": "<64-hex-chars>",
         "schema_revision": "0004_gamification_events",
         "quick_check_ok": true,
         "foreign_key_check_ok": true,
         "trigger": "manual",
         "last_verified_at_utc": "2026-12-24T03:00:00Z"
       }
     ]
   }
   ```
4. **Configurable Retention Pruning:**
   - Keeps the newest `backup_retention_daily` backups (default `14`) **plus** the oldest verified backup from each of the most recent `backup_retention_monthly` distinct calendar months (default `6`).
   - Never deletes `pre_restore_*.db` automatically inside normal daily pruning unless explicitly deleted by the user, and **never** deletes the sole newest verified backup.
5. **Non-SQLite Guard:** If `DATABASE_URL` is not a file-backed SQLite URL (e.g., future PostgreSQL or `:memory:`), return `501 BACKUP_UNSUPPORTED_DIALECT` cleanly without crashing.

### 4.2 API Contracts (`/api/v1/backups`)
All endpoints require authenticated Bearer access JWT (`get_current_user`). Mutating routes additionally require `X-Requested-With: sankalpa-web` (`require_csrf_header`). Strict filename validation regex: `^(?:sankalpa_backup|pre_restore)_\d{8}T\d{6}Z(?:_\d+)?\.db$` (zero path separators, zero `..`).

| Endpoint | Method | Status | Contract & Notes |
| :--- | :---: | :---: | :--- |
| `/api/v1/backups` | `GET` | `200` | Returns `{backup_dir_label, retention: {daily, monthly}, latest_healthy_at_utc, total_size_bytes, backups: [...]}` (never leaks sensitive OS paths beyond relative/configured label if not needed; includes `filename`, `size_bytes`, `sha256`, `schema_revision`, `quick_check_ok`, `foreign_key_check_ok`, `trigger`, `created_at_utc`, `last_verified_at_utc`). |
| `/api/v1/backups` | `POST` | `201` | Body: `{prune?: bool}` (default `true`). Creates online backup, updates manifest, prunes if requested, returns `{backup, pruned_count}`. Returns `409 BACKUP_IN_PROGRESS` or `501 BACKUP_UNSUPPORTED_DIALECT`. |
| `/api/v1/backups/{filename}/verify` | `POST` | `200` | Recomputes SHA-256 against manifest and runs `PRAGMA quick_check` + `PRAGMA foreign_key_check` read-only. Updates `last_verified_at_utc` in manifest and returns `{filename, exists, sha256_match, quick_check_ok, foreign_key_check_ok, verified_at_utc, error?}`. Returns `400 INVALID_BACKUP_FILENAME` or `404 BACKUP_NOT_FOUND`. |
| `/api/v1/backups/{filename}` | `DELETE` | `204` | Deletes named backup file and removes manifest entry (`400` invalid filename, `404` missing). Refuses deleting while another backup holds `.backup.lock` (`409`). |

> **Why No HTTP Restore Endpoint:** Replacing a live WAL-mode SQLite file underneath an active SQLAlchemy connection pool risks corrupted `-wal`/`-shm` handles, dangling sessions, partial rollback, and accidental self-lockout from a browser click. Restore is intentionally **CLI-only** while the backend is stopped.

### 4.3 CLI Workflows
- **Backup CLI:** `cd backend && uv run python -m app.cli.backup [--prune] [--trigger scheduled|manual]`
  - Shares `backups/service.py` directly; exit `0` on success, `1` on failure; logs non-sensitive status only.
- **Restore CLI:** `cd backend && uv run python -m app.cli.restore --backup <filename-or-path> --confirm [--allow-unlisted]`
  1. Requires explicit `--confirm` flag (exits non-zero without modifying anything otherwise).
  2. Checks for active backend/lock and verifies server appears stopped (advises `systemctl --user stop sankalpa.service` or `scripts/sankalpa-desktop.sh --stop`; also checks whether port `APP_PORT` is accepting TCP connections on `127.0.0.1` and aborts unless stopped — never silently overwrites a live server's DB!).
  3. Resolves backup file; verifies it exists and passes `PRAGMA quick_check` + `PRAGMA foreign_key_check`.
  4. Verifies SHA-256 against `manifest.json` (fails if missing/mismatched unless user explicitly passes `--allow-unlisted` for an external backup file).
  5. Creates an automatic safety backup `pre_restore_<UTC>.db` of the current live DB via `sqlite3.Connection.backup()` (if live DB exists).
  6. Restores atomically via `sqlite3.Connection.backup()` to a staged temp file next to the live DB, runs `PRAGMA quick_check`, removes stale `-wal`/`-shm` files, atomically replaces the live DB via `os.replace`, reapplies `0o600` permissions, and runs a final `PRAGMA quick_check`.
  7. Prints restored `schema_revision`, `pre_restore` safety filename, and restart instructions (`systemctl --user start sankalpa.service` + `uv run alembic upgrade head` if restoring an older schema revision).

### 4.4 Failure Handling & Security (Section B)
- **Disk full / IO error:** `.tmp` removed in `finally`; existing live DB and `manifest.json` untouched; returns `500` with sanitized message.
- **Corrupt backup or tampered checksum:** `verify` returns structured failure flags (`sha256_match: false` or `quick_check_ok: false`); `restore` aborts **before** touching the live DB.
- **Missing/corrupt `manifest.json`:** `GET /api/v1/backups` surfaces a warning and skips unreadable manifest entries gracefully without crashing Settings.

---

## 5. Section C — Portable Data Export (JSON & CSV)

### 5.1 API Contract (`backend/app/modules/exports/`)
- **`GET /api/v1/export?format=json|csv&include_private=false&confirm_private=false`**
  - Requires authenticated Bearer JWT (`get_current_user`). Strictly scoped to `current_user.id`.
  - `format`: `"json"` | `"csv"` (`422` otherwise).
  - Privacy guard (`ARD-11`): if `include_private=true` and `confirm_private=false`, reject with `422 PRIVATE_EXPORT_CONFIRMATION_REQUIRED`.
  - Response headers:
    - JSON: `Content-Type: application/json; charset=utf-8`, `Content-Disposition: attachment; filename="sankalpa-export-<YYYYMMDDTHHMMSSZ>.json"`, `Cache-Control: no-store`.
    - CSV: `Content-Type: application/zip`, `Content-Disposition: attachment; filename="sankalpa-export-<YYYYMMDDTHHMMSSZ>.zip"`, `Cache-Control: no-store` (contains one UTF-8 CSV file per entity plus `export_metadata.json`).

### 5.2 Complete 20-Table Accounting
| Table (Schema `0004`) | Export Status | Field Filtering / Privacy Rule |
| :--- | :---: | :--- |
| `users` | Included (`profile`) | `id`, `email`, `display_name`, `role`, `is_active`, `last_login_at_utc`, `created_at_utc`, `updated_at_utc` (**never** `password_hash`) |
| `user_settings` | Included (`settings`) | All non-secret preferences (**never** `vault_passcode_hash`, `vault_kdf_salt`) |
| `workspaces` | Included | Scoped `user_id` |
| `tracker_categories` | Included | Scoped `user_id` |
| `trackers` | Included | Excludes `visibility == 'private'` unless `include_private=true&confirm_private=true` |
| `tracker_fields` | Included | Excludes fields of excluded private trackers |
| `tracker_entries` | Included | Excludes entries of excluded private trackers |
| `tracker_daily_summaries` | Included | Excludes summaries of excluded private trackers |
| `tracker_templates` | Included (`user_custom` only) | Excludes global `system_starter` seeds |
| `calendar_status_presets` | Included | Scoped `user_id` |
| `calendar_day_marks` | Included | Excludes `scope_type='tracker'` marks for excluded private trackers; keeps `overall` marks |
| `daily_records` | Included | Scoped `user_id` |
| `dashboard_widgets` | Included | Scoped `user_id` (already excludes private trackers by invariant) |
| `daily_scores` | Included | Scoped `user_id` |
| `tracker_score_snapshots` | Included | Excludes rows where linked tracker is private **or** `inputs_snapshot_json.is_private == true` when `include_private=false` |
| `reflections` | Included | Scoped `user_id` |
| `gamification_events` | Included | Scoped `user_id` (already excludes private metadata) |
| `scoring_formula_versions` | Metadata ref only | Referenced version names/descriptions optional; full table not duplicated |
| `auth_sessions` | **Always Excluded** | Security credential metadata (`token_hash`) |
| `password_reset_tokens` | **Always Excluded** | Security credential metadata (`token_hash`) |
| `private_vault_entries` *(gated, not active)* | **Always Excluded** | Separate gated track (`ARD-07`) |

### 5.3 Exact `Decimal` Preservation & CSV Formula-Injection Protection
- **JSON serializer:** Uses a custom encoder/mapper that serializes every `Decimal` as an exact decimal string (`format(val, "f")` normalized without scientific notation, never `float`), `date` as `YYYY-MM-DD`, `datetime` as UTC ISO-8601 `Z`, and `UUID` as lowercase string. `export_metadata` records `export_version`, `exported_at_utc`, `schema_revision`, `include_private`, and per-entity row counts.
- **CSV serializer & formula-injection guard:**
  - Deterministic column ordering and ascending sort order (`created_at_utc`/`record_date`/`id`) for reproducible exports.
  - Complex JSON columns (`values_json`, `config_json`, etc.) serialized as compact UTF-8 JSON strings preserving exact decimal strings.
  - **Formula-injection neutralization:** Define `sanitize_csv_cell(value, *, is_numeric_column: bool)`:
    - If `value is None`: empty string `""`.
    - If `is_numeric_column` and matches strict regex `^-?\d+(?:\.\d+)?$`: emit exact decimal string unmangled (preserves negative exact decimals without turning `"-0.50"` into text).
    - Otherwise (all text, label, note, JSON, email, and non-matching strings): check `stripped = text.lstrip(" ")`; if `stripped` starts with any of `("=", "+", "-", "@", "\t", "\r")` or `text` starts with `"\t"` or `"\r"`, prefix with `"'"` (e.g., `"=SUM(A1)"` → `"'=SUM(A1)"`, `"+cmd|..."` → `"'+cmd|..."`).
  - Document in `export_metadata.json` (`csv_formula_protection: "leading_quote_neutralization"`).
- **Logging:** Log only `{user_id, format, include_private, row_counts}` — never tracker names, notes, `values_json`, or exported payloads.

---

## 6. Section D — Account Self-Service (Zero DB Migrations)

### 6.1 Auth Dependency Helper (`backend/app/core/deps.py`)
Add lightweight dataclass `AuthenticatedSession(user: User, session_id: uuid.UUID)` and dependency `get_current_auth` reusing the existing `decode_access_token` + `resolve_active_user_for_session` logic. Keep `get_current_user` delegating to `get_current_auth` so zero existing routes break and zero JWT claim changes are needed.

### 6.2 API Contracts (`/api/v1/auth/*` & `/api/v1/account`)
All endpoints require authenticated Bearer JWT (`get_current_auth`). All mutations require `X-Requested-With: sankalpa-web` (`require_csrf_header`).

| Endpoint | Method | Status | Request / Response & Security Rules |
| :--- | :---: | :---: | :--- |
| `/api/v1/auth/change-password` | `POST` | `200` | **Req:** `{current_password, new_password}` (`new_password` `10..128` chars, `new_password != current_password` → `422 SAME_PASSWORD`). Verifies `current_password` via Argon2id (`401 INVALID_CURRENT_PASSWORD` on mismatch). Inside one DB transaction: updates `users.password_hash`, revokes all **other** active `auth_sessions` (`revoked_reason='password_changed'`), revokes all active `password_reset_tokens` (`revoked_reason='password_changed'`), rotates current session (`revoked_reason='rotated'`) issuing a fresh access JWT + HttpOnly refresh cookie. **Resp:** `AuthTokenResponse` + `{revoked_other_sessions}` (wrapped or dedicated `ChangePasswordResponse`). |
| `/api/v1/auth/sessions` | `GET` | `200` | Lists active (non-revoked, non-expired) `auth_sessions` for `current_user.id` ordered by `last_used_at_utc DESC`. **Resp:** `[{id, is_current, user_agent, ip_address, created_at_utc, last_used_at_utc, expires_at_utc}]` (**never** `token_hash`). |
| `/api/v1/auth/sessions/{session_id}` | `DELETE` | `204` | Filters `AuthSession.user_id == current_user.id` (`404` if missing/foreign/already revoked). Sets `revoked_at_utc = now`, `revoked_reason = 'logout'`. If `session_id == current_session_id`, clears refresh cookie. |
| `/api/v1/auth/sessions/revoke-others` | `POST` | `200` | Atomically revokes all active sessions for `current_user.id` where `id != current_session_id` (`revoked_reason = 'logout'`). **Resp:** `{revoked_count}`. |
| `/api/v1/account` | `DELETE` | `204` | **Req:** `{current_password, confirm_email, confirm_phrase}`. Validates `confirm_email.strip().lower() == current_user.email` and `confirm_phrase == "DELETE MY ACCOUNT"` (`422 ACCOUNT_DELETE_CONFIRMATION_MISMATCH` on mismatch). Re-verifies `current_password` via Argon2id (`401 INVALID_CURRENT_PASSWORD`). Deletes `users` row inside transaction (`ON DELETE CASCADE` deletes all owned records; `system_starter` templates and `scoring_formula_versions` remain untouched). After commit on file-backed SQLite, runs `PRAGMA wal_checkpoint(TRUNCATE);` + `VACUUM;` on an isolated autocommit connection (best-effort logged warning if busy, never rolling back the committed deletion). Clears refresh cookie. |

**Client Post-Deletion Behavior:** Frontend clears in-memory access token, purges all runtime API caches / Service Worker caches for SANKALPA, refreshes setup status (`/api/v1/setup/status`), and navigates cleanly to `/setup` (when zero users remain) or `/login`.

### 6.3 Realistic SQLite Data-Erasure Limitations (Required in Docs & UI Modal)
Both this plan, `ARCHITECTURE.md`, and the Delete Account confirmation modal must state plainly:
1. **Active DB removal vs. forensic erasure:** `DELETE` + `PRAGMA wal_checkpoint(TRUNCATE)` + `VACUUM` removes rows from active SQLite pages and compacts the database file, **but does not guarantee cryptographic or forensic erasure** of previously written flash blocks on SSD/NVMe wear-leveling hardware or unencrypted `ext4` filesystem journals (`R-06`).
2. **Existing backups & exports remain on disk:** Local backup snapshots inside `backend/data/backups/` and any previously downloaded JSON/CSV exports are **not** automatically deleted and must be removed manually if complete removal is desired.
3. **Host OS artifacts:** Browser caches are cleared programmatically on account deletion, while OS swap or external backups remain outside application control.

---

## 7. Section E — Installable PWA Shell, Self-Hosted Fonts & Read-Only Offline Support

### 7.1 Self-Hosted Fonts
- Install `@fontsource/inter` (weights `400`, `500`, `600`, `700`) and `@fontsource/jetbrains-mono` (weights `400`, `500`, `600`).
- Import in `frontend/src/main.tsx` (or `styles/theme.css`).
- Remove `https://fonts.googleapis.com` and `https://fonts.gstatic.com` `<link>` tags from `frontend/index.html`.
- **Verification target:** Zero outbound requests to `fonts.googleapis.com` / `fonts.gstatic.com` on cold load; crisp `Inter` + `JetBrains Mono` rendering while completely offline.

### 7.2 Installable PWA (`vite-plugin-pwa`)
- Configure `VitePWA` in `frontend/vite.config.ts`:
  - `registerType: 'autoUpdate'`
  - `strategies: 'generateSW'`
  - `manifest`: `name: "SANKALPA"`, `short_name: "SANKALPA"`, `description: "Personal Discipline & Performance Intelligence Platform"`, `theme_color: "#0b0d10"`, `background_color: "#0b0d10"`, `display: "standalone"`, `start_url: "/"`, `scope: "/"`, icons (`pwa-192.png`, `pwa-512.png`, `favicon.svg` maskable + any).
  - Precache static app shell assets (`js`, `css`, `html`, `svg`, `png`, `woff2`, `woff`).
  - `navigateFallback: 'index.html'`, `navigateFallbackDenylist: [/^\/api\//]`.

### 7.3 Strictly Read-Only Offline Cache (Zero Offline Writes)
- **Allowed Runtime Cache Routes (`NetworkFirst`, short timeout `3s`, max age `7d`, max entries `200`, cache name `sankalpa-readonly-api-v1`):**
  - `GET /api/v1/dashboard/today`
  - `GET /api/v1/workspaces` (exact path, no mutating side effects)
  - `GET /api/v1/trackers` (ONLY when URL query does **NOT** contain `include_private=true` or `visibility=private`!)
  - `GET /api/v1/calendar/month`, `/api/v1/calendar/heatmap`, `/api/v1/calendar/week`, `/api/v1/calendar/day/*`
  - `GET /api/v1/scoring/daily/*`, `/api/v1/scoring/range`, `/api/v1/scoring/formulas`
  - `GET /api/v1/analytics/*`
  - `GET /api/v1/gamification/profile`, `/api/v1/gamification/achievements`
  - `GET /api/v1/settings`
- **Strictly Forbidden from Caching (`NetworkOnly` / excluded):**
  - `/api/v1/auth/*` (including `/auth/sessions`, `/auth/me`, refresh, reset)
  - `/api/v1/setup/*`
  - `/api/v1/export*`
  - `/api/v1/backups*`
  - `/api/v1/vault/*` (gated)
  - Any request containing `include_private=true`, `visibility=private`, or `/trackers/{private_id}`
  - All non-`GET` methods (`POST`, `PATCH`, `PUT`, `DELETE`).
- **Cache Purge Lifecycle:** On **logout**, **session expiry**, **account deletion**, or **password change (other-session revoke not needed for current)**, call `caches.delete('sankalpa-readonly-api-v1')` so sensitive cached responses never survive sign-out.
- **Note on Private Trackers:** Because `GET /api/v1/trackers/{id}` could address a private tracker, do **not** cache individual `/api/v1/trackers/:id*` responses unless an explicit safe standard header/marker is guaranteed; conservative default is to exclude `/trackers/:id*` from SW caching in M6 so private tracker data can never land in browser Cache API.

### 7.4 Clear Online/Offline UI & Strict Read-Only Enforcement
- **Connectivity state (`AuthProvider` / dedicated `useOnlineStatus` hook):** Combines `navigator.onLine`, `online`/`offline` window events, and `/api/v1/health` reachability so both network drop and stopped backend trigger offline status accurately.
- **`SyncStatusBadge.tsx`:** Displays clear pill states: `Online` (green dot), `Checking...` (neutral dot), `Offline (Read-Only)` (amber dot).
- **Obsidian Offline Banner (`AppShell.tsx`):** When offline, renders a compact, dismiss-free top banner: *"Offline — Read-Only Mode. Viewing previously cached data. Creating, editing, or deleting entries requires the local SANKALPA server."*
- **Mutation Guard (`apiClient.ts`):** When offline, non-`GET` requests (excluding `/health`) fail fast with a friendly `OFFLINE_READ_ONLY` `ApiError` (*"You are offline. Reconnect to the local SANKALPA server to save changes."*), never silently queuing or retrying writes.
- **Explicit Deferral Callout:** Offline entry creation/editing, IndexedDB mutation outbox (`client_entry_id` replay), and automatic conflict resolution remain explicitly deferred beyond M6.

---

## 8. Section F — Settings Page Reorganization & UX Compatibility

### 8.1 Layout Structure (`frontend/src/features/settings/SettingsPage.tsx`)
Refactor `SettingsPage.tsx` so the preferences `<form>` wraps **only** settings preferences (`PATCH /api/v1/settings`), keeping Backup/Export and Account/Security as sibling cards below it (**zero invalid nested `<form>` elements**):

1. **Preferences Form (100% backward-compatible `GET/PATCH /api/v1/settings`):**
   - `ProfileSection` (display name, timezone, currency, week start day)
   - `ScoringTargetsSection` (formula version, missing policy, coverage %, gamification toggle, collapsible legacy `targets_json` accordion)
   - `PrivacySection` (`hide_private_mode`, `R-06` notice, gated Vault fields clearly annotated)
   - Existing **Sticky Bottom Save / Discard Bar** (`Unsaved changes` · `Discard Changes` · `Save Changes`) — appears only when preferences are dirty.
2. **Backups & Data Export (`BackupExportSection.tsx` — New in M6):**
   - **Backups card:** Retention summary (`14 daily · 6 monthly`), `Create Backup` primary button, clean tabular list (`tabular-nums`) showing timestamp, size, SHA-256 short prefix, trigger badge, health badge (`OK` / `Issue`), `Verify`, and `Delete` actions (with confirm).
   - **CLI Restore box:** Honest note explaining why restore is CLI-only, with copyable command snippet (`systemctl --user stop sankalpa.service && cd backend && uv run python -m app.cli.restore --backup <filename> --confirm`).
   - **Data Export card:** `Download JSON` and `Download CSV (ZIP)` buttons; unchecked-by-default checkbox `"Include ordinary private trackers (ARD-11)"` requiring explicit confirmation dialog before downloading private data. Disabled while offline with clear tooltip.
3. **Account & Security (`AccountSecuritySection.tsx` — New in M6):**
   - **Change Password card:** Current password, new password (`10..128` chars), confirm password, inline validation, success notice (*"Password updated. Other active sessions were signed out."*).
   - **Active Sessions card:** Table/cards of active sessions (`Current` badge, parsed User-Agent/browser, IP, created, last used), per-row `Revoke` button, and `Sign out all other sessions` button.
   - **Danger Zone card:** `Delete Account` button opening a high-friction confirmation modal requiring: (a) current password, (b) exact account email, (c) exact phrase `DELETE MY ACCOUNT`, plus visible **SQLite erasure & local backups notice** (§6.3).
4. **Upcoming (`UpcomingSections.tsx` — Updated in M6):**
   - Removes the completed **Backups & Data Export (M8)** placeholder card.
   - Retains only **Android Sync & Devices (M8)** placeholder card (updated badge from `M6–M7` → `M8`).

---

## 9. Section G — Implementation Stages, Risks, Acceptance Criteria & Verification

### 9.1 Staged Implementation Order (6 Vertical Slices)
| Stage | Focus | Deliverables | Key Tests |
| :---: | :--- | :--- | :--- |
| **1** | Single-origin SPA & Config | Config flags in `config.py`, safe static SPA mount & `/api` 404 boundary in `main.py` | `test_static_spa_serving.py` (assets, deep links, path traversal, symlink escape, `/api/*` 404 JSON) |
| **2** | Online Backups & CLI Restore | `modules/backups/`, `cli/backup.py`, `cli/restore.py` | `test_backups_and_restore.py` (active WAL write backup, SHA-256 tamper, `quick_check`, retention, `flock` 409, CLI restore + `pre_restore` safety copy) |
| **3** | Portable JSON & CSV Export | `modules/exports/` | `test_exports.py` (Decimal exactness, private default exclusion, `422` without confirm, opt-in private inclusion, CSV formula-injection neutralization, negative decimals intact, cross-user isolation) |
| **4** | Account Self-Service | `deps.py` `get_current_auth`, `auth` endpoints + `/account` delete + `VACUUM` | `test_account_self_service.py` (change password, revoke others, single session revoke, IDOR 404, account delete cascade + `VACUUM`, confirmation mismatch 422) |
| **5** | Fonts, Read-Only PWA & Settings UI | `@fontsource/*`, `vite-plugin-pwa`, SW cache policy + logout purge, offline banner/guard, Settings refactor (`BackupExportSection`, `AccountSecuritySection`, `UpcomingSections`) | `Vitest` (Settings non-nested forms, dirty bar compat, backup/export UI, session revoke, delete modal copy, offline read-only guard) + `vite build` font/manifest inspection |
| **6** | Ubuntu Desktop Packaging & Final Verification | `packaging/linux/*`, `scripts/sankalpa-desktop.sh`, `scripts/install_desktop.sh`, `scripts/uninstall_desktop.sh`, docs sync | Full pytest, Vitest, lint/typecheck/build, isolated temp-DB backup/restore drill, Chrome CDP desktop/mobile + offline read-only + zero external font request check, desktop launcher script dry-run |

### 9.2 Key Risks & Mitigations
| ID | Risk | Likelihood | Impact | Mitigation |
| :--- | :--- | :---: | :---: | :--- |
| **R-19** | Static SPA fallback shadows `/api/*` errors or enables path traversal | Low | High | Explicit `/api` guard returning JSON `404`; strict `resolve().is_relative_to(dist_root)` check; allowlisted root files; dedicated traversal tests |
| **R-20** | Service worker caches sensitive data (auth, backups, exports, private trackers) | Low | High | Explicit allowlist of read-only non-private GET routes only; exclude `include_private=true`, `visibility=private`, `/trackers/:id*`, `/auth/*`, `/backups*`, `/export*`; purge cache on logout/expiry/delete |
| **R-21** | Desktop launcher leaves orphaned uvicorn process or fails on port `8000` conflict | Medium | Medium | Delegate lifecycle to `systemd --user`; fallback PID file only when unit absent; verify health endpoint identity before opening window; clear `notify-send` errors |
| **R-22** | Export leaks private trackers or exposes spreadsheet formula injection | Low | High | Server-side default `include_private=false`; `422` without `confirm_private=true`; CSV formula neutralization on non-numeric cells; zero sensitive fields in logs |
| **R-23** | CLI restore accidentally runs against an active WAL-mode backend | Low | High | Refuse restore while TCP port responds or lock held; auto-create `pre_restore_*.db`; require `--confirm`; verify SHA-256 & `PRAGMA quick_check` before and after |
| **R-24** | Accidental deletion of real `backend/data/sankalpa.db` during verification | Low | High | All automated tests and CDP smoke checks use isolated temp DBs & ephemeral ports; `uninstall_desktop.sh` explicitly preserves `backend/data/` and `.env` |

### 9.3 Acceptance Criteria
1. **Desktop Launch:** `scripts/install_desktop.sh` installs `sankalpa.service`, icon, and `.desktop` entry; launching from the GNOME icon starts the backend (if stopped) and opens SANKALPA in a chromeless Chrome app window on `http://127.0.0.1:8000` with zero terminals required. Fallback chain (`chromium` → `xdg-open`) and `--stop` shutdown work cleanly; `uninstall_desktop.sh` preserves `backend/data/` and `.env`.
2. **Single-Origin Loopback:** FastAPI serves built SPA assets, deep-linked routes, and `/api/v1/*` on `127.0.0.1:8000` with zero CORS needed, rejects path traversal, and returns JSON `404` for unknown `/api/*` paths.
3. **Backups & CLI Restore:** Online backup runs cleanly under active WAL writes via `sqlite3.Connection.backup()`, records SHA-256 & `quick_check`/`foreign_key_check` in `manifest.json`, enforces `0o700`/`0o600` permissions, prunes per retention policy, verifies via API, and restores cleanly via CLI with automatic `pre_restore` safety backup. No HTTP restore endpoint exists.
4. **Data Export:** JSON and CSV ZIP exports preserve exact `Decimal` strings, exclude `password_hash`/tokens/`vault_*` always, exclude `visibility = 'private'` trackers by default (`422` if opt-in unconfirmed), and neutralize CSV formula-injection payloads while keeping pure negative decimals intact.
5. **Account Self-Service:** Change password revokes other sessions + reset tokens and rotates current session; session list/revoke works with strict `user_id` isolation; account deletion requires password + email + `"DELETE MY ACCOUNT"`, cascades cleanly, runs `wal_checkpoint(TRUNCATE)` + `VACUUM`, clears cookies/caches, and clearly displays SQLite erasure limitations.
6. **PWA & Read-Only Offline:** Zero outbound requests to Google Fonts; PWA manifest + service worker install cleanly; previously cached non-private views remain readable offline with amber `Offline (Read-Only)` badge and banner; mutations are blocked with a clear message (zero offline writes/outbox); runtime cache is purged on logout/expiry/account delete.
7. **Settings Compatibility:** All new sections render without nested `<form>` tags, preserve the Obsidian dark theme and sticky bottom Save/Discard bar, and remain 100% backward-compatible with `GET/PATCH /api/v1/settings`.
8. **Zero Regressions / Zero Schema Churn:** Alembic head remains `0004_gamification_events` (`20` tables); all existing `119+` pytest and `43+` Vitest tests remain green; real `backend/data/sankalpa.db` untouched.

### 9.4 Final Verification Checklist (Completed on `milestone/m6-desktop-sovereignty-pwa`)
- [x] `cd backend && uv run pytest` (`133/133` passed, `1` Starlette httpx deprecation warning)
- [x] `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests` (`All checks passed!`, `149` files formatted, `mypy --strict` `143` source files clean)
- [x] `cd frontend && npm test && npm run lint && npm run format:check && npm run typecheck && npm run build` (`47/47` Vitest across `17` files, `eslint` `0` errors/`0` warnings, `prettier` clean, `tsc` clean, `vite build` `456ms`, `PWA v2.0.0` `145` precache entries)
- [x] Verify zero `fonts.googleapis.com` / `fonts.gstatic.com` references in `frontend/dist/` (`0` matches; `40` self-hosted `.woff2` files; `manifest.webmanifest`, `sw.js`, `workbox-38cc13e3.js`, `pwa-192.png`, `pwa-512.png`, `apple-touch-icon.png`)
- [x] Verify single head `0004_gamification_events` (`20` active domain tables + `alembic_version`, zero new migrations, `upgrade -> downgrade -> upgrade` round-trip OK, `quick_check: ok`, `foreign_key_check: []`)
- [x] Isolated temp-DB CLI backup → manifest SHA-256 tamper rejection → SQLite header corruption rejection → valid CLI restore → `pre_restore_*.db` safety copy → `PRAGMA quick_check` (`ok`) drill
- [x] Verify `scripts/sankalpa-desktop.sh`, `install_desktop.sh`, and `uninstall_desktop.sh` syntax (`bash -n`), non-loopback `APP_HOST` rejection, isolated XDG install/render, fallback launch (`google-chrome` & `xdg-open` dry-run), foreign-port rejection, clean `--stop` shutdown (zero orphan uvicorn process), and isolated uninstall preserving DB/backups/`.env`
- [x] Real Chrome `159.0.8154.58` CDP desktop (`1440×900`) & mobile (`390×844`) smoke check against FastAPI `SERVE_FRONTEND_DIST=true` on isolated temp DB/port (`25/25` passed: `0` console/page/HTTP errors, `0` external font requests, `0` nested forms, SW active, `6` non-private read-only cache keys, `0` private/sensitive URLs or body leaks, offline read-only banner + disabled buttons, logout cache purge, `390/390` overflow-free across `/`, `/calendar`, `/analytics`, `/settings`)
- [x] Performance & resource usage: single-worker Uvicorn RSS `85.4 MiB`, `/` `46.6ms`, `/api/v1/health` `2.1ms`, `/api/v1/backups` `3.7ms`, `/api/v1/export?format=json` `15.3ms`, `/api/v1/export?format=csv` `8.7ms`
- [x] Confirm `backend/data/sankalpa.db` untouched (SHA-256 `c08eddebf1333bc1d9fc95f0a956a00b18797fd2cc0a6b862dcd60084d7f60c9`, `98304` bytes)
- [x] Update `M6_PLAN.md`, `PROGRESS.md`, `AGENTS.md`, and `ARCHITECTURE.md` with actual verification results

### 9.5 Known Limitations & Explicit Deferrals
- **SQLite data erasure:** Account deletion executes `DELETE` + `ON DELETE CASCADE` + `PRAGMA wal_checkpoint(TRUNCATE)` + `VACUUM` on active SQLite pages, which does not guarantee forensic/cryptographic erasure on SSD/NVMe wear-leveling blocks or unencrypted `ext4` journals (`R-06`). Local backups and downloaded exports are not auto-deleted.
- **No offline mutations or sync:** M6 PWA is strictly read-only offline; offline entry mutations, IndexedDB outbox, and background sync are deferred to M8 (`v1.1.0`).
- **Private Vault gated:** `000x_private_vault` remains gated on separate `gocryptfs`/encrypted-storage evaluation (`ARD-07` / `Q9`).
- **Live host desktop install not mutated during verification:** `install_desktop.sh` and `sankalpa-desktop.sh` were verified against isolated temp XDG dirs and ephemeral ports; user can install to `~/.config/systemd/user/` and `~/.local/share/` when ready.
- **Single-origin `/trackers/:id*` excluded from SW cache:** Individual tracker detail responses are conservatively kept `NetworkOnly` so private trackers can never land in Cache Storage.
- **Minor upstream warning:** Starlette emits a deprecation warning about `httpx` vs `httpx2` in `TestClient` (pre-existing, harmless).
- **npm audit note:** Frontend dependency audit reports transitive warnings introduced upstream; no unapproved packages added.
