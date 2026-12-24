# Ubuntu Desktop Guide (v1.0.0)

This guide covers installing, launching, upgrading, backing up, troubleshooting, and uninstalling **SANKALPA** on Ubuntu Linux — no ongoing terminal use required.

---

## 1. Prerequisites

| Tool | Purpose | Check |
| :--- | :--- | :--- |
| `python3` (`3.10+`) | First-run `.env` secret generation & template rendering | `python3 --version` |
| `curl` | Health checks & desktop launcher readiness probes | `curl --version` |
| `uv` | Manages pinned Python `3.12` backend environment automatically | `uv --version` |
| `node` (`20+`) & `npm` | Builds the static frontend production bundle | `node --version && npm --version` |
| `google-chrome` (or `chromium`) | Standalone chromeless app window (`--app=` mode) | `command -v google-chrome \|\| command -v chromium` |
| `systemd --user` | Runs SANKALPA silently in the background & daily backups | `systemctl --user status` |

> If neither Chrome nor Chromium is installed, SANKALPA automatically falls back to `xdg-open` in your default browser.
> **Tip:** To install `python3` and `curl` on Ubuntu: `sudo apt update && sudo apt install -y python3 curl`.

---

## 2. Fresh Installation

### Option A — Download ZIP (No Git Required)

1. Open `<GITHUB_REPO_URL>` in your browser, click **Code**, and select **Download ZIP**.
2. Open **Files**, go to your **Downloads** folder, right-click the downloaded ZIP file, and click **Extract Here**.
3. Move the extracted folder (for example, `SANKALPA-main` or `SANKALPA-1.0.0`) to a permanent location such as `~/Apps/SANKALPA` so the desktop launcher keeps pointing to it.
4. Open the extracted folder in **Files**, right-click an empty area, and choose **Open in Terminal**.
5. Restore executable permissions (ZIP archives often strip Unix execute bits):
   ```bash
   chmod +x scripts/*.sh
   ```
6. Run the installer:
   ```bash
   ./scripts/install_desktop.sh --with-backup-timer
   ```
7. Wait for the health check to succeed, then click **SANKALPA** in your Ubuntu Applications menu to complete the one-time setup wizard.

### Option B — From a Git Clone

```bash
cd /path/to/SANKALPA
./scripts/install_desktop.sh --with-backup-timer
```

What the installer does safely:
- Validates `uv`, `python3` (`3.10+`), `curl`, and `node` (`20+`) / `npm` upfront with actionable error messages.
- **First run only:** Creates `backend/.env` with `chmod 600`, generates a unique cryptographically random `JWT_SECRET_KEY`, sets `APP_ENV=production` and `SERVE_FRONTEND_DIST=true`, and sets `APP_PUBLIC_BASE_URL` using the actual configured `APP_HOST` and `APP_PORT`.
- Syncs Python packages (`uv sync --frozen`) and installs Node packages using a lockfile-aware SHA-256 stamp so upgrades refresh `node_modules` automatically when `package-lock.json` changes.
- Builds `frontend/dist/` (including self-hosted fonts and read-only PWA shell).
- Ensures all scripts in `scripts/*.sh` remain executable.
- Renders and installs:
  - `~/.config/systemd/user/sankalpa.service` (strictly bound to `127.0.0.1` or `localhost`)
  - `~/.config/systemd/user/sankalpa-backup.service` & `sankalpa-backup.timer` (enabled with `--with-backup-timer`)
  - `~/.local/share/applications/sankalpa.desktop`
  - `~/.local/share/icons/hicolor/scalable/apps/sankalpa.svg`
- Enables and restarts `sankalpa.service`, runs `alembic upgrade head` automatically via `ExecStartPre`, and verifies `http://<APP_HOST>:<APP_PORT>/api/v1/health`.

### Installer Options

| Flag | Description |
| :--- | :--- |
| `--with-backup-timer` | Enable the daily automatic online SQLite backup timer |
| `--backup-before-upgrade` | Take an online backup snapshot before restarting the service |
| `--skip-deps` | Skip `uv sync` and `npm ci` (useful for quick local refreshes) |
| `--skip-build` | Skip `npm run build` |
| `--skip-systemd` | Render templates and desktop icon without calling `systemctl` |

---

## 3. Daily Usage (Launch, Status, Restart, Stop)

- **Launch:** Click **SANKALPA** in GNOME Applications (or run `./scripts/sankalpa-desktop.sh`). Closing the app window leaves the local backend running warmly in the background for fast relaunch and scheduled backups.
- **Stop from Dock:** Right-click the SANKALPA icon and select **Stop SANKALPA Backend**.
- **CLI Controls:**

```bash
./scripts/sankalpa-desktop.sh --status    # Show service mode, health, version & schema revision
./scripts/sankalpa-desktop.sh --restart   # Restart backend and wait until healthy
./scripts/sankalpa-desktop.sh --stop      # Stop systemd unit or verified fallback PID
```

---

## 4. Safe Upgrades (Preserves Your Data & `.env`)

### Option A — Upgrading from a Newer ZIP (No Git Required)

1. Back up your data first (either from **Settings → Backups & Data Export** in the app, or by running `./scripts/install_desktop.sh --backup-before-upgrade` before replacing files).
2. Download and extract the newer ZIP archive from `<GITHUB_REPO_URL>`.
3. Stop the running backend:
   ```bash
   ./scripts/sankalpa-desktop.sh --stop
   ```
4. Copy your existing data and configuration from the old folder into the new folder:
   - `backend/.env`
   - `backend/data/` (contains `sankalpa.db` and `backups/`)
5. Open a terminal inside the new folder, restore permissions, and run the installer:
   ```bash
   chmod +x scripts/*.sh
   ./scripts/install_desktop.sh --backup-before-upgrade
   ```
6. Verify everything is healthy with `./scripts/sankalpa-desktop.sh --status`. Once confirmed, you can remove the old extracted folder.

### Option B — Upgrading with Git

```bash
cd /path/to/SANKALPA
git pull --ff-only
./scripts/install_desktop.sh --backup-before-upgrade
```

Upgrades **always**:
- Preserve `backend/.env` untouched (never overwrites your `JWT_SECRET_KEY` or custom settings).
- Preserve `backend/data/sankalpa.db` and `backend/data/backups/`.
- Refresh `frontend/node_modules/` automatically if `package-lock.json` changed.
- Run `alembic upgrade head` before starting the updated backend.
- Restart `sankalpa.service` so the updated code and built frontend load immediately.

---

## 5. Backups & Safe Restore

- **In-app:** Go to **Settings → Backups & Data Export** to create, inspect, verify, or delete snapshots, or download JSON / CSV (ZIP) exports.
- **CLI backup:**
  ```bash
  cd backend && uv run python -m app.cli.backup --prune --trigger manual
  ```
- **CLI restore (intentionally offline-only):**
  ```bash
  ./scripts/sankalpa-desktop.sh --stop
  cd backend && uv run python -m app.cli.restore --backup <filename.db> --confirm
  ./scripts/sankalpa-desktop.sh --restart
  ```
  Restore automatically verifies SHA-256 and `PRAGMA quick_check` before touching your database and saves a `pre_restore_*.db` safety copy of the previous database first.

> **Important backup limitation:** Local backups live inside `backend/data/backups/` on the same disk. Periodically copy verified backups or JSON/CSV exports to an external drive or encrypted backup location to protect against hardware failure.

---

## 6. Uninstall

**Standard uninstall (preserves all your data):**
```bash
./scripts/uninstall_desktop.sh
```
This stops and removes the `systemd --user` units, desktop launcher, and icon while explicitly preserving:
- `backend/data/sankalpa.db`
- `backend/data/backups/`
- `backend/.env` (and any explicit `SANKALPA_ENV_FILE` outside the default directory)
- `~/.local/share/sankalpa/chrome-profile`
- `~/.local/state/sankalpa/` (fallback PID/log state)

**Explicit destructive data removal (only if you really want to wipe everything):**
```bash
./scripts/uninstall_desktop.sh --purge-data --confirm-purge-all-user-data
```
Passing `--purge-data` alone safely aborts with exit code `2` without deleting anything.

---

## 7. Packaging Evaluation: Native Installer vs `.deb` / AppImage

For `v1.0.0`, SANKALPA intentionally ships with the native **Ubuntu `systemd --user` + `uv` + GNOME `.desktop`** installer rather than a `.deb` or AppImage bundle:
- **Zero destabilization & small footprint:** Reuses the verified Python `3.12` + `systemd --user` + Chrome app-window architecture (`~100–180 MiB` RSS vs bundling Chromium/Electron or duplicating Python/OpenSSL runtimes).
- **Clean security updates:** Host browser and `uv` security patches apply directly without rebuilding opaque binary blobs.
- **Transparent user-owned data:** Database (`backend/data/sankalpa.db`), backups, and `.env` remain plain, inspectable user-owned files with `0700`/`0600` permissions.
- **Future path:** A `.deb` wrapper (or Flatpak) can be evaluated post-`v1.0.0` once the repo is public and CI release pipelines are in place.

---

## 8. Troubleshooting

| Symptom | Cause / Fix |
| :--- | :--- |
| **"Port 8000 is already in use by another service"** | Inspect what holds the port: `ss -tlnp \| grep :8000`. Stop your dev server (`scripts/dev.sh`) or set a different `APP_PORT` in `backend/.env` and re-run `./scripts/install_desktop.sh`. |
| **Backend fails to become healthy within 10s** | Check logs: `journalctl --user -u sankalpa.service -n 50 --no-pager` (or `~/.local/state/sankalpa/backend.log` in fallback mode). |
| **Installer rejects `APP_HOST`** | Desktop mode enforces loopback (`127.0.0.1` or `localhost`) to prevent accidental LAN exposure. |
| **Installer rejects `JWT_SECRET_KEY`** | Replace placeholder or short value in `backend/.env` with `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| **Forgot login password** | Email recovery is disabled by default. Use the always-available offline CLI: `cd backend && uv run python -m app.cli.recover_account --email <your-email>`. See [ACCOUNT_RECOVERY.md](ACCOUNT_RECOVERY.md). |
| **`/docs` shows the app or returns `404` on desktop mode** | Expected in production (`APP_ENV=production`): Swagger/OpenAPI docs (`/docs`, `/redoc`, `/openapi.json`) are disabled. In single-origin desktop mode (`SERVE_FRONTEND_DIST=true`), `/docs` falls back to the frontend SPA HTML (HTTP `200`) rather than Swagger UI; in API-only production mode it returns HTTP `404`. Run `./scripts/dev.sh` for dev Swagger UI or set `OPENAPI_DOCS_ENABLED=true` temporarily if debugging. |
| **HTTP `429 RATE_LIMITED` during login** | Too many failed sign-in attempts in 15 minutes. Wait for the `Retry-After` window or restart the backend service in an emergency on your local machine. |
| **Need to inspect backups/data permissions** | Ensure `backend/data/` is `0700` and `sankalpa.db` / `backend/.env` are `0600`. |
