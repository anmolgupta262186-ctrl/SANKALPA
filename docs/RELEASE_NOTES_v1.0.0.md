# SANKALPA v1.0.0 — Release Notes

> **Status:** M0–M7 completed and merged into `master` @ `a607b3276ee0cc3172b28dc3fabda0c4e3373aad` (**no `v1.0.0` tag yet; not yet pushed or published**).  
> **License:** `AGPL-3.0-only` (see [LICENSE](../LICENSE) and [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md))  
> **Date:** 2026-12-24  
> **Schema Revision:** `0004_gamification_events` (single head, `20` active domain tables; zero new migrations in M6–M7).
> **Post-Merge Baseline:** `166` backend pytest passed, `84` frontend Vitest passed. Existing tags: `m0-complete`, `m2-complete`.

---

## Highlights (M0–M7 Complete)

- **Universal Custom Tracking:** Build any tracker with 10 typed fields, `manual_input` or `yes_no` modes, `single_daily` or `multi_entry` logging, exact `Decimal` aggregations, and 10 optional starter templates inside customizable workspaces and 1-level subcategories.
- **Calendar-First Suite:** Month, leap-year-aware Year Heatmap, and Week Matrix views with custom status presets, zero-tracker manual marks, day flags, and strict `unlogged ≠ missed` distinction.
- **Scoring `v2.0.0` & Reflections:** Pure declarative 8-rule engine (incl. `range_tiers`), preserved `v1.0.0` formula history, coverage transparency, `partial` badges, and daily/weekly/monthly reflections.
- **Analytics & Decoupled Progression:** Trends, breakdowns, period comparisons, Pearson `r` correlations (`n >= 14`), and optional append-only XP/levels/streaks with grace tokens.
- **Data Sovereignty:** WAL-safe online SQLite backups (`sqlite3.Connection.backup()`, `PRAGMA quick_check`, SHA-256 manifest, retention), offline CLI restore with `pre_restore_*.db`, Decimal-exact JSON & formula-safe CSV ZIP exports, password change, session management, and confirmed account deletion with `VACUUM`.
- **Self-Hosted Read-Only PWA:** Local `Inter` & `JetBrains Mono` fonts (zero outbound Google Fonts calls), installable manifest & Workbox shell, strictly read-only offline cache purged on sign-out/expiry/deletion.

---

## M7 Security Hardening

- **Global OWASP Headers & Strict CSP:** Added `SecurityHeadersMiddleware` setting `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `Cross-Origin-Opener-Policy: same-origin`, strict `'self'` `Content-Security-Policy` (no `'unsafe-eval'`, no external origins), conditional HSTS only when `COOKIE_SECURE=true`, and `Cache-Control: no-store` on `/auth/*`, `/setup`, `/account`, `/backups`, and `/export`.
- **Production OpenAPI Toggle:** `/docs`, `/redoc`, and `/openapi.json` are automatically disabled when `APP_ENV=production` (configurable via `OPENAPI_DOCS_ENABLED`).
- **Bounded Rate Limiting Across Auth Lifecycle:** Extracted thread-safe `SlidingWindowRateLimiter` (bounded `max_keys`) and enforced `429 RATE_LIMITED` with `Retry-After` on `/setup`, `/auth/login` (per-IP + per-account failed-attempt tracker cleared on success), `/auth/forgot-password`, `/auth/reset-password`, `/auth/change-password`, and `DELETE /account`.
- **Strict `X-Request-ID` Validation:** Replaced broad `isascii()` check with strict `^[A-Za-z0-9._-]{1,64}$` validation to reject whitespace/CR/LF/control characters.
- **Multi-User Authorization Audit:** Verified `user_id` tenant scoping across all domain modules and admin-only gating on instance-wide backups (`403 BACKUP_ADMIN_REQUIRED`). Audited custom scoring formulas (`owner_user_id` scoping preserved per M4 contract; foreign users receive `404` on visibility/activation).
- **Clean Alembic `NullPool`:** Replaced internal `_use_threadlocal` hack with `build_engine(..., use_null_pool=True)`.
- **Version Alignment:** Bumped backend & frontend to `1.0.0`.

---

## M7 Ubuntu Desktop & UX Polish

- **First-Run `.env` Bootstrap:** `scripts/install_desktop.sh` now safely creates `backend/.env` (`0600`) with a generated `JWT_SECRET_KEY` on first install while preserving existing `.env` and database files untouched on upgrade.
- **Reliable Upgrade Restarts:** Installer now restarts `sankalpa.service` (not just `enable --now`), supports `--backup-before-upgrade`, `--skip-deps`, and parameterizes `APP_PORT`. `sankalpa.service.in` enforces `APP_ENV=production`, `TimeoutStopSec=15`, and `KillMode=mixed`.
- **Launcher Controls:** `scripts/sankalpa-desktop.sh` adds `--status` and `--restart`, runs migrations in fallback mode, and improves port-conflict diagnostics.
- **Safe Uninstall:** `scripts/uninstall_desktop.sh` stops fallback processes too, preserves user data by default, and requires both `--purge-data` and `--confirm-purge-all-user-data` for destructive cleanup.
- **UX, Accessibility & Zero Warnings:**
  - Removed unused `sampleDashboardData.ts` and eliminated the final ESLint warning (`DashboardWidgets.tsx` / `widgetUtils.ts`).
  - Added skip-to-content link, `G D` / `G C` / `G T` / `G S` / `G A` keyboard shortcuts, `Escape` support in `MoreDrawer`, focus restoration & vertical scroll bounding in `Modal`.
  - Cleaned stale milestone labels (`M5` → `v1.0.0`, `MobileBottomNav` `/trackers` label `"Trackers"`, `Telemetry` → `v1.1 (M8)`).
- **Documentation:** Added [README.md](../README.md), [docs/UBUNTU_DESKTOP.md](UBUNTU_DESKTOP.md), [docs/RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md), and [M7_PLAN.md](../M7_PLAN.md).

---

## Known Limitations & Risks

- **Unencrypted Host Filesystem (`R-06`):** Owner-only permissions (`0700`/`0600`) protect against other OS users, not physical disk access on unencrypted `ext4`. Ordinary private trackers (`ARD-11`) are access-controlled, not AES-encrypted. The encrypted **Private Vault** (`ARD-07`) remains gated on a separate `gocryptfs` evaluation.
- **Read-Only Offline Mode:** Offline writes, mutation outbox, and automatic background sync are deferred to M8 (`v1.1.0`).
- **SQLite Erasure & Local Backups:** Account deletion runs `wal_checkpoint(TRUNCATE)` + `VACUUM`, which compacts active pages but does not guarantee forensic erasure on SSD wear-leveling blocks. Local backups in `backend/data/backups/` are on the same disk and are not auto-deleted on account removal.
- **Dev-Only npm Advisories:** `npm audit --omit=dev` reports **0** runtime vulnerabilities. `npm audit` reports 6 dev-only advisories (`glob`/`minimatch` via `vite-plugin-pwa@2.0.0`, `parse5` via `jsdom@26.0.0`); downgrading `vite-plugin-pwa` to `1.1.0` would introduce a breaking change and is intentionally avoided.
- **Multi-User Formula Version PK:** Custom scoring formula versions enforce per-user ownership (`owner_user_id` in `rubric_definition_json`), but the `version` primary key is shared globally — in a future cloud multi-user deployment, two tenants choosing the same version string receive `409 FORMULA_VERSION_EXISTS` (recommend namespacing or composite PK before public multi-user launch).
- **PostgreSQL Live Migration:** All 20 ORM tables and indexes compile cleanly for PostgreSQL 16+ via SQLAlchemy's PostgreSQL dialect, and migrations avoid SQLite-only DDL outside `sqlite_where` partial indexes. A live PostgreSQL server instance was not installed on the local host for an end-to-end execution test (defer to cloud staging before multi-user launch).
