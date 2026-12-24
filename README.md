# SANKALPA (संकल्प)

**Personal Discipline & Performance Intelligence Platform — Local-First v1.0.0 (Release Candidate)**

SANKALPA is a calm, Obsidian-dark, local-first web and Ubuntu desktop application for tracking habits, study sessions, expenses, nutrition, workouts, sleep, or any custom routine — without rigid hardcoded domain modules or cloud lock-in.

All data lives locally on your machine in SQLite (WAL mode) with owner-only filesystem permissions. Optional future cloud multi-user hosting (PostgreSQL 16+) and Android companion sync (v1.1 / M8) are designed cleanly into the architecture without adding runtime complexity to v1.0.0.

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

## Quick Start — Ubuntu Desktop (Non-Developer)

See the complete step-by-step guide in [docs/UBUNTU_DESKTOP.md](docs/UBUNTU_DESKTOP.md).

**Prerequisites:** Ubuntu Linux with `python3`, [`uv`](https://docs.astral.sh/uv/getting-started/installation/), `node`/`npm` (Node 20+), and `google-chrome` (or `chromium`).

```bash
git clone <repo-url> SANKALPA
cd SANKALPA
./scripts/install_desktop.sh --with-backup-timer
```

The installer automatically:
1. Creates `backend/.env` (`0600`) with a cryptographically random `JWT_SECRET_KEY` on first run (and preserves existing `.env` and database on upgrades).
2. Syncs Python dependencies (`uv sync --frozen`) and builds `frontend/dist/`.
3. Installs and starts the loopback-only `systemd --user` service (`127.0.0.1:8000`) with automatic database migrations and optional daily backups.
4. Adds **SANKALPA** to your GNOME Applications menu.

Open **SANKALPA** from your Applications menu and complete the one-time setup wizard.

### Useful Desktop Commands

```bash
./scripts/sankalpa-desktop.sh --status    # Check health, version & schema revision
./scripts/sankalpa-desktop.sh --restart   # Restart backend cleanly
./scripts/sankalpa-desktop.sh --stop      # Stop backend cleanly
./scripts/install_desktop.sh --backup-before-upgrade   # Safe upgrade
./scripts/uninstall_desktop.sh            # Remove desktop integration (preserves data)
```

---

## Quick Start — Local Development

```bash
cp backend/.env.example backend/.env
# Generate a strong secret and paste into JWT_SECRET_KEY:
python3 -c "import secrets; print(secrets.token_urlsafe(48))"

cd backend && uv sync && uv run alembic upgrade head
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
- **Honest At-Rest Disclosure (`R-06`):** Ordinary private trackers (`visibility = 'private'`) use session auth + `hide_private_mode` + strict backend authorization — they are **not** cryptographically encrypted inside SQLite. Owner-only filesystem permissions (`0700` dir / `0600` files) protect against other OS users, not physical disk access on unencrypted `ext4`. The encrypted **Private Vault** (`AES-256-GCM`) remains gated on a separate `gocryptfs` / encrypted-storage evaluation (`ARD-07`).

---

## Architecture Overview

- **Backend:** Python `3.12`, FastAPI modular monolith, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite 3 (WAL + `PRAGMA foreign_keys = ON`). No microservices, Redis, Celery, or mandatory Docker.
- **Frontend:** React 19, TypeScript (`strict`), Vite, Tailwind CSS v4, Recharts, `vite-plugin-pwa` (strictly read-only offline cache; offline writes deferred to M8).
- **Testing & Quality:** `pytest`, `ruff`, `mypy --strict`, `Vitest`, `ESLint`, `Prettier`, `tsc --noEmit`.

---

## Documentation

- [Ubuntu Desktop Install, Upgrade & Troubleshooting](docs/UBUNTU_DESKTOP.md)
- [Account Recovery Runbook](docs/ACCOUNT_RECOVERY.md)
- [Release Checklist & Versioning](docs/RELEASE_CHECKLIST.md)
- [v1.0.0 Release Notes](docs/RELEASE_NOTES_v1.0.0.md)
- [AGENTS.md](AGENTS.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [DATABASE.md](DATABASE.md) · [SCORING.md](SCORING.md) · [UI_UX.md](UI_UX.md) · [PLANS.md](PLANS.md) · [PROGRESS.md](PROGRESS.md)
