# Account Recovery Runbook (Local CLI & Optional Email Recovery)

> **Scope:** SANKALPA local-first installation (`M1` + `M2` reconciled on `reconcile/m1-m2-integration`)  
> **Primary Mechanism:** Interactive local-only CLI (`backend/app/cli/recover_account.py`) — always available offline  
> **Optional Mechanism (`ARD-13`):** Resend email password recovery — **disabled by default** (`EMAIL_RECOVERY_ENABLED=false`)  
> **Last Updated:** 2026-12-23

This runbook documents both the always-available local-only emergency account recovery CLI and the optional M2 self-service email password recovery flow. Every command, flag, endpoint, and security guarantee is grounded strictly in the implemented backend code.

---

## A. Scope and Security Model

- **Local-only administrative CLI (`app.cli.recover_account`):** Designed for the local owner who has OS shell access to the machine running SANKALPA and filesystem permission to read `backend/.env` and write the SQLite database (`0o700` directory, `0o600` database/WAL/SHM files). Works completely offline and remains available independently of whether optional email recovery is enabled, disabled, or unreachable.
- **No unauthenticated local-override HTTP route:** SANKALPA intentionally exposes **no** `/api/v1/auth/recover` endpoint. Requests to `POST /api/v1/auth/recover` return `404`.
- **Optional M2 email recovery (`ARD-13` / `Q2` / `Q3`):** Disabled by default (`EMAIL_RECOVERY_ENABLED=false`). When explicitly enabled with valid Resend credentials, it sends single-use time-limited reset links over HTTPS via `httpx`.
- **At-rest security disclosure (`R-06` / `OD-02`):** Owner-only POSIX permissions (`0o700` on `backend/data/`, `0o600` on SQLite files and backups) provide **OS user-level access control only**. They are **not** encryption at rest.
- **Private Vault separation (`ARD-07` / `Q9`):** Account password recovery does **not** reset or unlock any separate Private Vault passcode. The Private Vault remains independently gated pending encrypted-storage evaluation.

---

## B. WAL-Aware Backup (Required Before Local CLI Recovery)

SANKALPA runs SQLite in **WAL mode** (`PRAGMA journal_mode = WAL;`). **Never** back up a live WAL-mode database by running `cp` or `shutil.copy` on `sankalpa.db` alone, because recent committed writes may live in `sankalpa.db-wal` and copying files non-atomically can produce an inconsistent or corrupted backup.

Create a verified, consistent online backup using Python's `sqlite3.Connection.backup()` API and the application's configured `DATABASE_URL` **before** running recovery:

```bash
cd ~/Projects/SANKALPA/backend
uv run python -c '
import os, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from app.core.config import get_settings
from app.core.database import resolve_sqlite_file_path

db_path = resolve_sqlite_file_path(get_settings().database_url)
if db_path is None or not db_path.exists():
    raise SystemExit("Configured SQLite database file was not found.")

backup_dir = db_path.parent / "backups"
backup_dir.mkdir(parents=True, exist_ok=True)
os.chmod(backup_dir, 0o700)

timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
backup_path = backup_dir / f"{db_path.stem}-pre-recovery-{timestamp}.db"
if backup_path.exists():
    raise FileExistsError(f"Refusing to overwrite existing backup: {backup_path}")

# Open exclusively via new file check (0o600) so existing files are never overwritten.
fd = os.open(backup_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
os.close(fd)

with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as src:
    with sqlite3.connect(backup_path) as dst:
        src.backup(dst)
        result = dst.execute("PRAGMA quick_check;").fetchall()

os.chmod(backup_path, 0o600)
if result != [("ok",)]:
    raise SystemExit(f"Backup integrity check failed: {result}")
print(f"Verified backup created: {backup_path}")
'
```

Verify that the backup satisfies all of the following:
- Backup directory permissions are `0700` (`drwx------`).
- Backup file permissions are `0600` (`-rw-------`).
- `PRAGMA quick_check;` returns `[("ok",)]`.
- The backup stays **outside Git tracking** (`backend/data/*` is ignored by `.gitignore`; you may also copy or target a directory outside the repository).
- Existing backup files are **never overwritten** (`O_EXCL` + explicit existence check).

> [!WARNING]
> Do not delete existing backups or commit `.db`, `-wal`, `-shm`, or backup files to Git.

---

## C. Local CLI Invocation

Run the CLI from `~/Projects/SANKALPA/backend`:

```bash
cd ~/Projects/SANKALPA/backend
uv run python -m app.cli.recover_account --email <account-email>
```

Before prompting for a password, the CLI:
1. Normalizes `--email` using `strip().lower()` (matching auth lookups).
2. Loads `Settings` from `backend/.env` / environment (via `get_settings()`) and configures redacted logging (`configure_logging`).
3. Opens the configured database engine (applying mandatory SQLite pragmas and `0o700`/`0o600` file permissions).
4. Checks that a matching account exists and has `is_active = true`. If not found or inactive, it exits immediately without prompting or modifying the database.

---

## D. Password Entry and Validation Policy

- **Interactive hidden entry:** Prompts twice using Python's `getpass.getpass()`, with terminal echo disabled:
  1. `New password (10-128 chars): `
  2. `Confirm new password: `
- **No CLI flag or environment variable:** There is **no** `--password` flag (passing `--password` is rejected by `argparse` with exit code `2`) and **no** password environment variable.
- **Validation rules** (`validate_new_password`):
  - Both password and confirmation must be non-empty.
  - Both entries must match exactly.
  - Length must be between **10 and 128 characters** inclusive (`MIN_PASSWORD_LENGTH = 10`, `MAX_PASSWORD_LENGTH = 128`).
- **Cancellation and error behavior:**
  - `Ctrl+C` (`KeyboardInterrupt`) or `Ctrl+D` (`EOFError`): prints `Recovery cancelled.` to `stderr`, makes no changes, exits `1`.
  - Input/domain errors (`RecoveryError`, e.g., empty email, unknown account, inactive account, mismatch, empty password, length outside `10–128`): prints `Error: <message>` to `stderr`, makes no changes, exits `1`.
  - Unexpected exceptions: rolls back the transaction, prints `Error: Account recovery failed. No changes were saved.` to `stderr` (never leaking passwords, hashes, or raw exception details), exits `1`.
- **Never share credentials:** Never send passwords, Argon2id hashes, `.env` values, `RESEND_API_KEY`, raw reset tokens, access tokens, or refresh cookies to anyone (including chat or issue trackers).

---

## E. Local CLI Recovery Behavior & M1/M2 Schema Compatibility

When validation passes, `recover_account_password` performs the following in **one atomic database transaction**:

1. Hashes the new password with **Argon2id** (`argon2-cffi`) using the application's OWASP-baseline parameters (`time_cost=2`, `memory_cost=19456` KiB, `parallelism=1`, `hash_len=32`, `salt_len=16`).
2. Updates `users.password_hash` and `users.updated_at_utc` (`db.flush()`).
3. Revokes all active sessions for that user in `auth_sessions` (`revoked_at_utc = now`, `revoked_reason = "password_changed"`).
4. Checks whether the `password_reset_tokens` table exists via `sqlalchemy.inspect(db.get_bind()).has_table("password_reset_tokens")`:
   - **M2+ schemas (`0002a_password_reset_tokens` and newer):** Revokes all active password-reset tokens for that user (`revoked_at_utc = now`, `revoked_reason = "password_changed"`), preventing any pre-recovery reset link from overriding the recovered password.
   - **M1-only schemas (`0001_initial_core_tables`):** Safely skips reset-token revocation because the table does not exist, keeping M1-only databases fully compatible without requiring a migration.
5. Commits all updates atomically via `db.commit()`. If any step raises an exception, `db.rollback()` reverts the entire transaction so neither the password hash nor any revocations are partially applied.

After a successful run:
- All previously issued **access tokens** (pre- and post-rotation, across all session families) and **refresh tokens** are rejected with `401`.
- On M2+ schemas, all previously active **password-reset tokens** are rejected with `400 INVALID_OR_EXPIRED_RESET_TOKEN`.
- The existing `users.id`, `users.email`, `users.display_name`, `user_settings`, `daily_records`, workspaces, trackers, entries, and all unrelated records are **preserved unchanged**.
- The CLI prints:
  ```text
  Account password updated successfully.
  Revoked active sessions: <count>
  Restart SANKALPA and sign in at /login with your new password.
  ```
- Neither the old password, the new password, nor any Argon2id hash or reset token is printed to `stdout`, `stderr`, or logs.

---

## F. Optional M2 Email Password Recovery (`ARD-13`, Disabled by Default)

M2 introduces optional self-service email password recovery using Resend over HTTPS (`httpx`). It is **disabled by default** so local offline installations require zero external accounts or API keys.

### Configuration (`backend/app/core/config.py`)

| Variable | Default | Notes |
| :--- | :--- | :--- |
| `EMAIL_RECOVERY_ENABLED` | `false` | Master toggle. When `false`, no email provider is initialized and no DB lookup runs on forgot-password requests. |
| `EMAIL_PROVIDER` | `resend` | Currently supported provider. |
| `RESEND_API_KEY` | `None` | Required (min length 12, non-placeholder) when `EMAIL_RECOVERY_ENABLED=true`. Stored as `SecretStr` and redacted from repr/logs. |
| `RESEND_FROM_EMAIL` | `None` | Required valid sender address when `EMAIL_RECOVERY_ENABLED=true`. |
| `APP_PUBLIC_BASE_URL` | `http://127.0.0.1:5173` | Absolute `http://` or `https://` URL used to construct reset links. Request `Host`/`Origin`/`X-Forwarded-Host` headers are never trusted. |
| `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES` | `30` | Configurable range `10..60`. |

### HTTP Endpoints (`backend/app/modules/auth/router.py`)

| Endpoint | Behavior |
| :--- | :--- |
| `GET /api/v1/auth/recovery-status` | Returns `{"email_recovery_enabled": false}` (or `true`). Exposes zero user data. |
| `POST /api/v1/auth/forgot-password` | Sets `Referrer-Policy: no-referrer`. When disabled, returns `503 EMAIL_RECOVERY_UNAVAILABLE` with CLI recovery guidance **before** any DB lookup. When enabled, enforces IP and per-account 15-minute sliding-window rate limits, supersedes prior active reset tokens, stores only a SHA-256 hash in `password_reset_tokens`, revokes the token if delivery fails, and returns a uniform `202 Accepted` response (anti-enumeration). |
| `POST /api/v1/auth/reset-password` | Sets `Referrer-Policy: no-referrer`. Atomically claims a valid single-use reset token, updates `users.password_hash` with Argon2id, revokes all remaining reset tokens and all active `auth_sessions` (`reason="password_changed"`), and clears the refresh cookie. Invalid, expired, reused, or revoked tokens return `400 INVALID_OR_EXPIRED_RESET_TOKEN`. |

> [!IMPORTANT]
> The local CLI (`python -m app.cli.recover_account --email <account-email>`) remains permanently available independently of email recovery — use it whenever `EMAIL_RECOVERY_ENABLED=false`, offline, or if the external email provider is unavailable.

---

## G. Repository Locations and CLI Exit Codes

| Artifact | Path |
| :--- | :--- |
| CLI package | `backend/app/cli/__init__.py` |
| Recovery CLI module | `backend/app/cli/recover_account.py` |
| CLI automated tests | `backend/tests/test_recover_account_cli.py` |
| Optional Resend email provider | `backend/app/core/email.py` |
| Auth recovery router & service | `backend/app/modules/auth/router.py`, `backend/app/modules/auth/service.py` |
| Email recovery automated tests | `backend/tests/test_password_reset.py` |
| Database/permission helpers | `backend/app/core/database.py` |
| Argon2id hashing & token hashing | `backend/app/core/security.py` |
| Configuration (`DATABASE_URL`, `EMAIL_RECOVERY_*`) | `backend/app/core/config.py` |

| Exit Code | Meaning |
| :---: | :--- |
| `0` | Password updated, all active sessions revoked, and (on M2+ schemas) all active password-reset tokens revoked atomically. |
| `1` | Validation/domain error, unknown or inactive account, user cancellation (`KeyboardInterrupt`/`EOFError`), or unexpected failure (transaction rolled back; no changes saved). |
| `2` | Invalid CLI usage reported by `argparse` (e.g., missing `--email` or passing an unsupported flag such as `--password`). |
