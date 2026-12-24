# Release Checklist & Versioning Strategy

## 1. Versioning Strategy (SemVer)

- **Format:** `MAJOR.MINOR.PATCH` (e.g., `1.0.0`, `1.0.1`, `1.1.0`).
- **Pre-release candidates:** Optional suffix `-rc.N` during controlled testing.
- **Version sources kept in sync:**
  - `backend/pyproject.toml` (`version = "1.0.0"`)
  - `backend/app/core/config.py` (`app_version = "1.0.0"`)
  - `frontend/package.json` (`"version": "1.0.0"`)
  - `frontend/src/app/layout/Sidebar.tsx` (`v1.0.0` badge)
- **Milestone alignment:**
  - `v1.0.0` — Desktop-ready local-first release (M0–M7).
  - `v1.1.0` — Android companion APK, `UsageStatsManager` telemetry & cross-device sync (M8).

---

## 2. Pre-Release Verification Gate

Every release candidate MUST pass all checks below before tagging or merging to `master`:

### Security & Privacy
- [ ] Global OWASP security headers & strict CSP verified on API and SPA responses.
- [ ] HSTS disabled on local HTTP loopback (`cookie_secure=False`) and enabled when `cookie_secure=True`.
- [ ] OpenAPI docs (`/docs`, `/redoc`, `/openapi.json`) disabled automatically when `APP_ENV=production`.
- [ ] Auth, setup, password reset, password change, and account deletion rate limits return `429` + `Retry-After`.
- [ ] Multi-user authorization checks verified (`user_id` isolation, admin guard on instance-wide backups in multi-user mode, and per-user `owner_user_id` scoping on custom scoring formulas).
- [ ] `npm audit --omit=dev` reports **0** production runtime vulnerabilities.
- [ ] No secrets, `.env`, SQLite `.db`, backups, or local host paths committed (`git status`, `git diff`, repo grep).
- [ ] Private trackers excluded from default lists, calendar, dashboard, command palette, analytics, and exports.

### Quality & Automated Tests
- [ ] `cd backend && uv run pytest` — all tests passing.
- [ ] `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests` — clean.
- [ ] `cd frontend && npm test` — all tests passing.
- [ ] `cd frontend && npm run lint && npm run format:check && npm run typecheck && npm run build` — **0 errors, 0 warnings**.
- [ ] Zero `fonts.googleapis.com` / `fonts.gstatic.com` references in `frontend/dist/`.

### Database, Backup & Packaging
- [ ] Isolated temp-DB Alembic `upgrade head → downgrade base → upgrade head` round-trip passes; single head; `PRAGMA quick_check = ok`; `PRAGMA foreign_key_check = []`.
- [ ] PostgreSQL 16+ dialect DDL compile test passes for all tables and indexes.
- [ ] Isolated CLI backup → tamper rejection → valid CLI restore drill passes with `pre_restore_*.db`.
- [ ] Fresh desktop install (bootstraps `.env` `0600`), upgrade (preserves `.env` & DB), `--status`, `--restart`, `--stop`, and safe uninstall drill pass in an isolated temp environment.
- [ ] Real Chrome CDP desktop (`1440×900`) and mobile (`390×844`) smoke checks pass with `0` console/page/CSP errors and `scrollWidth <= innerWidth`.
- [ ] RSS memory `<= 500 MiB` and key endpoint p95 latency `< 150ms`.

### Open-Source & Legal Readiness
- [ ] `LICENSE` contains the exact official `AGPL-3.0-only` text.
- [ ] `backend/pyproject.toml` and `frontend/package.json` declare `"AGPL-3.0-only"`.
- [ ] `THIRD_PARTY_NOTICES.md`, `SECURITY.md`, and `CONTRIBUTING.md` are present and accurate.
- [ ] Zero absolute local paths (`/home/<user>/...`) or machine-specific partition names remain in tracked files.
- [ ] No invented repository URLs or public contact emails remain.

### Release Approval (Manual Only)
- [ ] Release notes reviewed (`docs/RELEASE_NOTES_vX.Y.Z.md`).
- [ ] GitHub noreply email identity confirmed before any public history rewrite (only if explicitly authorized).
- [ ] Explicit user approval granted before merging to `master`, creating release tag (`v1.0.0`), or pushing to GitHub.

---

## 3. Rollback Procedure

1. Stop the service: `./scripts/sankalpa-desktop.sh --stop`.
2. If a database migration ran, restore the pre-upgrade snapshot via `cd backend && uv run python -m app.cli.restore --backup <pre_upgrade_file.db> --confirm`.
3. Check out the previous release commit/tag.
4. Re-run `./scripts/install_desktop.sh` and confirm `./scripts/sankalpa-desktop.sh --status`.
