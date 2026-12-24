# SANKALPA (संकल्प)

**Personal Discipline & Performance Intelligence Platform — Local-First `v1.0.0`**  
**License:** [`AGPL-3.0-only`](LICENSE) (see also [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md))

SANKALPA is a calm, Obsidian-dark, local-first web and Ubuntu desktop application for tracking habits, study sessions, expenses, nutrition, workouts, sleep, or any custom routine — without rigid hardcoded domain modules or cloud lock-in.

All data lives locally on your machine in SQLite (WAL mode) with owner-only filesystem permissions. Optional future cloud multi-user hosting (PostgreSQL 16+) and Android companion sync (`v1.1.0`) are designed cleanly into the architecture, but **`v1.0.0` is strictly local-first single-machine software** (no hosted cloud service, no encrypted private trackers, and strictly read-only offline PWA caching).

---

## Screenshots

*Captured from a live local instance using synthetic demo data (`Obsidian Dark` theme).*

| Dashboard & Activity Heatmap | Calendar (Month View) |
| :---: | :---: |
| ![SANKALPA Dashboard showing daily score ring, coverage, consistency, and 13-week activity heatmap](docs/screenshots/dashboard.png) | ![SANKALPA Calendar month view with honest unlogged vs on-track day states](docs/screenshots/calendar.png) |

| Analytics & Score Trends | Tracker Studio |
| :---: | :---: |
| ![SANKALPA Analytics showing coverage rate, day state distribution, score trend with honest gap, and weekday consistency](docs/screenshots/analytics.png) | ![SANKALPA Tracker Studio showing active custom trackers instantiated from starter templates](docs/screenshots/trackers.png) |

---

## Core Features

- **Universal Custom Trackers:** Build trackers with all 10 typed field types (`boolean`, `number`, `duration`, `rating`, `checklist`, `text`, `select`, `multi_select`, `currency`, `time_of_day`), `manual_input` or `yes_no` modes, `single_daily` or `multi_entry` logging, exact `Decimal` aggregations (`SUM`/`AVG`/`MIN`/`MAX`/`COUNT`/`latest`), and 10 optional starter templates.
- **Workspaces & Categories:** Organize trackers inside customizable workspaces (`/w/:slug`) with categories and optional 1-level subcategories, or keep standalone trackers. Archive safely by default; permanent deletion preserves immutable score snapshots.
- **Calendar-First Intelligence:** Unified **Month**, **Year Heatmap** (leap-year aware), and **Week Matrix** views with custom status presets, zero-tracker manual day marks, day flags (`Rest`, `Travel`), and honest `unlogged ≠ missed` visual states.
- **Configurable Scoring `v2.0.0` & Reflections:** Pure declarative scoring rules (8 whitelisted rules incl. `range_tiers`, zero `eval()`), immutable formula versioning (`v1.0.0` preserved), coverage transparency, visible `partial` badges, and daily/weekly/monthly reflections.
- **Analytics & Decoupled Progression:** Read-only exact-`Decimal` trends, breakdowns, period comparisons, Pearson `r` correlations (`n >= 14`, non-causation banner), and optional append-only XP/level/streak progression with 1/7d grace tokens.
- **Data Sovereignty:** Online WAL-safe SQLite backups (`sqlite3.Connection.backup()` + `PRAGMA quick_check` + SHA-256 manifest + daily/monthly retention), safe CLI-only restore, Decimal-exact JSON & formula-safe CSV ZIP exports (private trackers excluded by default), password change, active session revocation, and confirmed hard account deletion.
- **Ubuntu Desktop & Read-Only Offline PWA:** Single-origin loopback server (`127.0.0.1:8000`), `systemd --user` service, optional daily backup timer, GNOME desktop icon (Chrome `--app=` mode with `chromium` → `xdg-open` fallback), self-hosted `Inter` & `JetBrains Mono` fonts, and a strictly **read-only** offline cache.
- **Keyboard & Accessibility:** Skip-to-content link, `Ctrl+K` / `Cmd+K` Command Palette, `[` sidebar toggle, `G D` / `G C` / `G T` / `G S` / `G A` navigation chords, `Esc` modal/drawer dismissal with focus restoration, and mobile-first responsive layouts.

---

## Quick Start — Ubuntu Desktop (Download ZIP, No Git Required)

New to Git? You can install SANKALPA directly from a GitHub ZIP archive. See the full step-by-step walkthrough in [docs/UBUNTU_DESKTOP.md](docs/UBUNTU_DESKTOP.md).

> *Note: `<GITHUB_REPO_URL>` is a temporary placeholder that will be replaced once the public GitHub repository is created.*

1. **Download the ZIP** from `<GITHUB_REPO_URL>` (**Code → Download ZIP**).
2. **Extract the archive** (right-click → **Extract Here** in Ubuntu Files), giving a folder like `SANKALPA-main` or `SANKALPA-1.0.0`.
3. **Open a terminal inside the extracted folder** (right-click inside the folder → **Open in Terminal**).
4. **Restore executable permissions** (ZIP files do not always keep Unix execute bits):
   ```bash
   chmod +x scripts/*.sh
   ```
5. **Ensure prerequisites are installed:**
   - System tools: `sudo apt update && sudo apt install -y python3 curl` (Python `3.10+` for installer scripts; `uv` manages Python `3.12` for the backend automatically)
   - [`uv`](https://docs.astral.sh/uv/getting-started/installation/): `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Node.js `20+` and `npm` (via [nodejs.org](https://nodejs.org/) or `nvm`)
   - Browser: `google-chrome` or `chromium` (falls back to `xdg-open` if absent)
6. **Run the installer:**
   ```bash
   ./scripts/install_desktop.sh --with-backup-timer
   ```
7. **Launch SANKALPA** from your Ubuntu Applications menu and complete the one-time setup wizard.

---

## Quick Start — Ubuntu Desktop (With Git)

```bash
git clone <GITHUB_REPO_URL> SANKALPA
cd SANKALPA
./scripts/install_desktop.sh --with-backup-timer
```

### Useful Desktop Commands

```bash
./scripts/sankalpa-desktop.sh --status                # Check health, version & schema revision
./scripts/sankalpa-desktop.sh --restart               # Restart backend cleanly
./scripts/sankalpa-desktop.sh --stop                  # Stop backend cleanly
./scripts/install_desktop.sh --backup-before-upgrade  # Safe upgrade (preserves .env & DB)
./scripts/uninstall_desktop.sh                        # Remove desktop integration (preserves data)
```

---

## Backup & Restore

- **In-app:** Go to **Settings → Backups & Data Export** to create, verify, or delete online SQLite backups, or download portable JSON / CSV (ZIP) exports.
- **CLI backup:**
  ```bash
  cd backend && uv run python -m app.cli.backup --prune --trigger manual
  ```
- **CLI restore (offline-only for safety):**
  ```bash
  ./scripts/sankalpa-desktop.sh --stop
  cd backend && uv run python -m app.cli.restore --backup <filename.db> --confirm
  ./scripts/sankalpa-desktop.sh --restart
  ```
  Restore verifies SHA-256 and `PRAGMA quick_check` and saves a `pre_restore_*.db` safety copy before replacing the database. Backups are stored locally in `backend/data/backups/` — copy important backups to external storage periodically.

---

## Quick Start — Local Development

```bash
cp backend/.env.example backend/.env
# Generate a strong secret and paste into JWT_SECRET_KEY:
python3 -c "import secrets; print(secrets.token_urlsafe(48))"

cd backend && uv sync --frozen && uv run alembic upgrade head
cd ../frontend && npm ci
cd .. && ./scripts/dev.sh
```

- Frontend dev server: `http://127.0.0.1:5173`
- Backend API & Swagger UI (development only): `http://127.0.0.1:8000/docs`

---

## Security & Privacy Posture

- **Loopback-only by default:** Desktop mode binds strictly to `127.0.0.1`. No telemetry, no cloud calls, no external fonts, and no analytics beacons.
- **Auth & Sessions:** Argon2id password hashing (OWASP baseline), short-lived HS256 JWT kept strictly in JS memory, rotating opaque SHA-256-hashed `HttpOnly` `SameSite=Lax` refresh cookies with reuse detection, CSRF header enforcement, and bounded sliding-window rate limiting on auth/setup/account routes.
- **Headers & Production Defaults:** Global `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `Cross-Origin-Opener-Policy: same-origin`, strict `'self'` `Content-Security-Policy`, `Cache-Control: no-store` on sensitive endpoints, and automatic disabling of `/docs`, `/redoc`, and `/openapi.json` when `APP_ENV=production`.
- **Honest At-Rest & Feature Disclosure (`R-06`):**
  - Ordinary private trackers (`visibility = 'private'`) use session auth + `hide_private_mode` + strict backend authorization — they are **not** cryptographically encrypted inside SQLite.
  - Owner-only filesystem permissions (`0700` dir / `0600` files) protect against other OS users, not physical disk access on an unencrypted `ext4` partition.
  - The encrypted **Private Vault** (`AES-256-GCM`) remains gated on a separate `gocryptfs` / encrypted-storage evaluation (`ARD-07`).
  - Offline PWA support is **strictly read-only** (offline writes and sync are deferred to `v1.1.0`).
- **Reporting Vulnerabilities:** See [SECURITY.md](SECURITY.md).

---

## Technology Stack

- **Backend:** Python `3.12` (managed by `uv`), FastAPI modular monolith, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite 3 (WAL + `PRAGMA foreign_keys = ON`). No microservices, Redis, Celery, or mandatory Docker.
- **Frontend:** React 19, TypeScript (`strict`), Vite, Tailwind CSS v4, Recharts, `vite-plugin-pwa` (read-only offline cache).
- **Testing & Quality:** `pytest`, `ruff`, `mypy --strict`, `Vitest`, `ESLint`, `Prettier`, `tsc --noEmit`.

---

## License & Contributing

- **License:** SANKALPA is free software licensed under the **GNU Affero General Public License v3.0 (`AGPL-3.0-only`)** — see [LICENSE](LICENSE).
- **Third-Party Notices:** Licensing SANKALPA under AGPL-3.0 does not replace third-party notices. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for fonts (`OFL-1.1`), icons (`ISC`), weak-copyleft (`MPL-2.0`), and `CC-BY-4.0` attributions.
- **Contributing:** See [CONTRIBUTING.md](CONTRIBUTING.md) for local setup, tests, linting, and pull request guidelines.

---

## Documentation

- [Ubuntu Desktop Install, ZIP Guide, Upgrade & Troubleshooting](docs/UBUNTU_DESKTOP.md)
- [Account Recovery Runbook](docs/ACCOUNT_RECOVERY.md)
- [Release Checklist & Versioning](docs/RELEASE_CHECKLIST.md)
- [v1.0.0 Release Notes](docs/RELEASE_NOTES_v1.0.0.md)
- [Security Policy](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Third-Party Notices](THIRD_PARTY_NOTICES.md)
- [AGENTS.md](AGENTS.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [DATABASE.md](DATABASE.md) · [SCORING.md](SCORING.md) · [UI_UX.md](UI_UX.md) · [PLANS.md](PLANS.md) · [PROGRESS.md](PROGRESS.md)
