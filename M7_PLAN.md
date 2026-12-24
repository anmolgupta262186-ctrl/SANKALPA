# M7_PLAN.md — Security Audit, UX Polish, Desktop v1.0.0 Readiness & Release Engineering

> **Milestone:** M7 (`milestone/m7-security-polish-v1`, branched from `master` @ `186146ea4337295a4248fb33036f7e1e8807db3a`)  
> **Schema Target:** **Zero new database migrations** (`0004_gamification_events` remains single head; `20` active domain tables)  
> **Version Target:** `1.0.0` (release candidate; NO merge to `master`, NO push, NO release tag)  
> **Real Database:** Untouched (`backend/data/sankalpa.db` SHA-256 `c08eddebf1333bc1d9fc95f0a956a00b18797fd2cc0a6b862dcd60084d7f60c9`)

---

## 1. Baseline Inspection Findings

- `master` HEAD verified at `186146ea4337295a4248fb33036f7e1e8807db3a`; M6 merge commit at `580c5ac2cddf3bc2eadb0726fc249eba10df90d6`; tags `m0-complete` and `m2-complete` present and clean.
- Gaps identified before M7 implementation:
  1. No global OWASP security headers or strict Content-Security-Policy middleware.
  2. OpenAPI `/docs`, `/redoc`, `/openapi.json` remained enabled even when `APP_ENV=production`.
  3. Rate limiting existed only on `POST /auth/forgot-password` (missing on `/setup`, `/auth/login`, `/auth/reset-password`, `/auth/change-password`, `DELETE /account`), lacked `Retry-After`, and had unbounded key memory.
  4. `X-Request-ID` accepted arbitrary ASCII characters (including spaces/CR/LF/control chars).
  5. `scoring_formula_versions` was audited: custom formulas are already scoped per-user via `owner_user_id` inside `rubric_definition_json` and `_is_formula_visible_to_user` (M4 contract preserved; global `version` PK collision returning `409` noted for future multi-user cloud hosting).
  6. `alembic/env.py` used an internal `_use_threadlocal` attribute hack instead of `NullPool`.
  7. `scripts/install_desktop.sh` required manual `.env` creation, used `enable --now` (skipping restart on upgrade), and lacked `--backup-before-upgrade`; `sankalpa-desktop.sh` lacked `--status`/`--restart`; `uninstall_desktop.sh` did not stop fallback PID processes.
  8. Stale labels (`M5`, `0.1.0-m1`, `"Workspaces"` mobile tab pointing to `/trackers`, M4 copy), unused `sampleDashboardData.ts`, 1 ESLint `react-refresh/only-export-components` warning, missing `G D`/`G C`/`G T`/`G S`/`G A` shortcuts, missing skip-to-content link, missing `Escape` in `MoreDrawer`, and missing focus restoration / scroll cap in `Modal`.
  9. Missing `README.md`, `docs/UBUNTU_DESKTOP.md`, `docs/RELEASE_CHECKLIST.md`, and `docs/RELEASE_NOTES_v1.0.0.md`.

---

## 2. Security Audit Matrix

| Finding ID | Severity | Area | Resolution |
| :--- | :---: | :--- | :--- |
| **M7-SEC-01** | High | Global headers & CSP | Added `SecurityHeadersMiddleware` (`nosniff`, `DENY`, `no-referrer`, `Permissions-Policy`, `COOP`, strict `'self'` CSP without `'unsafe-eval'`, conditional HSTS only when `cookie_secure=True`, `Cache-Control: no-store` on sensitive endpoints). |
| **M7-SEC-02** | High | Auth brute-force & abuse | Created bounded `SlidingWindowRateLimiter` (`max_keys=4096`) and applied `429 RATE_LIMITED` + `Retry-After` to `/setup`, `/auth/login` (IP + failed per-account cleared on success), `/auth/forgot-password`, `/auth/reset-password`, `/auth/change-password`, and `DELETE /account`. |
| **M7-SEC-03** | Info | Multi-user formula scoping | Audited `scoring_formula_versions`: custom formulas already enforce per-user `owner_user_id` visibility/activation (`404` for foreign users; M4 contract preserved). Multi-user backup access remains admin-gated (`403 BACKUP_ADMIN_REQUIRED`). Future cloud note: `version` PK is shared globally (`409` on cross-tenant version-string collision). |
| **M7-SEC-04** | Medium | Production API docs exposure | Disabled `/docs`, `/redoc`, `/openapi.json` automatically when `APP_ENV=production` (override via `OPENAPI_DOCS_ENABLED`). |
| **M7-SEC-05** | Low | Header sanitization | Replaced broad `isascii()` check on `X-Request-ID` with strict `^[A-Za-z0-9._-]{1,64}$`. |
| **M7-SEC-06** | Info | Dependencies | `npm audit --omit=dev`: **0** production runtime vulnerabilities. `6` dev-only advisories (`glob`/`minimatch` via `vite-plugin-pwa@2.0.0`, `parse5` via `jsdom@26.0.0`) documented; no breaking downgrade applied. |
| **M7-SEC-07** | Info | Host & Vault (`R-06`) | Unencrypted `ext4` remains documented honestly; Private Vault remains gated on `gocryptfs` evaluation (`ARD-07`). |
| **M7-TECH-01** | Low | Alembic pooling | Added `use_null_pool=True` to `build_engine()` and removed `_use_threadlocal` hack in `alembic/env.py`. |

---

## 3. Verification Scope

1. Backend regression suite (`tests/test_security_hardening_m7.py` + all existing tests), `ruff check`, `ruff format --check`, `mypy --strict`.
2. Frontend regression tests, `eslint` (`0` errors, `0` warnings), `prettier --check`, `tsc --noEmit`, `vite build`, zero external fonts check, `npm audit --omit=dev`.
3. Isolated temp-DB Alembic `upgrade -> downgrade -> upgrade` round-trip and PostgreSQL 16+ dialect DDL compile test (`20` tables).
4. Isolated temp-DB CLI backup, tamper rejection, and CLI restore drill.
5. Isolated temp-env Ubuntu desktop fresh install (`.env` bootstrap), upgrade (`.env`/DB preserved), `--status`, `--restart`, `--stop`, and safe uninstall (plus `--purge-data` refusal without confirmation).
6. Real headless Chrome CDP desktop (`1440×900`) & mobile (`390×844`) end-to-end flow check against production Uvicorn (`APP_ENV=production`, `SERVE_FRONTEND_DIST=true`) with security headers, CSP, keyboard shortcuts, RSS memory, and p95 latency measurements.
