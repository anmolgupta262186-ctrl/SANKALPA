# Ubuntu Desktop Guide (v1.0.0)

This guide covers installing, launching, upgrading, backing up, troubleshooting, and uninstalling **SANKALPA** on Ubuntu Linux — no ongoing terminal use required.

---

## 1. Prerequisites

| Tool | Purpose | Check |
| :--- | :--- | :--- |
| `python3` | First-run `.env` secret generation & template rendering | `python3 --version` |
| `uv` | Manages pinned Python `3.12` backend environment | `uv --version` |
| `node` & `npm` | Builds the static frontend production bundle | `node --version && npm --version` |
| `google-chrome` (or `chromium`) | Standalone chromeless app window (`--app=` mode) | `command -v google-chrome \|\| command -v chromium` |
| `systemd --user` | Runs SANKALPA silently in the background & daily backups | `systemctl --user status` |

> If neither Chrome nor Chromium is installed, SANKALPA automatically falls back to `xdg-open` in your default browser.

---

## 2. Fresh Installation

```bash
cd /path/to/SANKALPA
./scripts/install_desktop.sh --with-backup-timer
```

What this does safely:
- **First run only:** Creates `backend/.env` with `chmod 600`, generates a unique cryptographically random `JWT_SECRET_KEY`, and sets `APP_ENV=production` and `SERVE_FRONTEND_DIST=true`.
- Syncs Python packages (`uv sync --frozen`) and installs Node packages if `frontend/node_modules/` is missing.
- Builds `frontend/dist/` (including self-hosted fonts and read-only PWA shell).
- Renders and installs:
  - `~/.config/systemd/user/sankalpa.service` (strictly bound to `127.0.0.1`)
  - `~/.config/systemd/user/sankalpa-backup.service` & `sankalpa-backup.timer` (enabled with `--with-backup-timer`)
  - `~/.local/share/applications/sankalpa.desktop`
  - `~/.local/share/icons/hicolor/scalable/apps/sankalpa.svg`
- Enables and restarts `sankalpa.service`, runs `alembic upgrade head` automatically via `ExecStartPre`, and verifies `http://127.0.0.1:8000/api/v1/health`.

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

```bash
cd /path/to/SANKALPA
git pull --ff-only
./scripts/install_desktop.sh --backup-before-upgrade
```

Upgrades **always**:
- Preserve `backend/.env` untouched (never overwrites your `JWT_SECRET_KEY` or custom settings).
- Preserve `backend/data/sankalpa.db` and `backend/data/backups/`.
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
- `backend/.env`
- `~/.local/share/sankalpa/chrome-profile`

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
