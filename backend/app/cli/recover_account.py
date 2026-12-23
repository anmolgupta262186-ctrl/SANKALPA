"""Local-only emergency account recovery CLI for SANKALPA.

Usage:
    cd backend && uv run python -m app.cli.recover_account --email <account-email>

Security properties:
- Requires local OS shell access and database file permissions (no HTTP route).
- Never accepts passwords via command-line arguments or environment variables.
- Prompts interactively twice via getpass and enforces the 10-128 character policy.
- Preserves users.id, settings, daily records, and all unrelated data.
- Uses existing Argon2id hashing and revokes all active sessions atomically in
  one database transaction.
"""

from __future__ import annotations

import argparse
import getpass
import sys
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import build_engine, build_session_factory
from app.core.logging import configure_logging
from app.core.security import hash_password
from app.core.timezones import utc_now
from app.modules.auth import repository as auth_repository

MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 128


class RecoveryError(Exception):
    """Domain or input error raised during local account recovery."""


@dataclass(frozen=True)
class RecoveryResult:
    user_id: uuid.UUID
    email: str
    revoked_sessions: int


def normalize_email(email: str) -> str:
    """Normalize account email consistently with auth lookups."""
    cleaned = email.strip().lower()
    if not cleaned:
        raise RecoveryError("Account email must not be empty.")
    return cleaned


def validate_new_password(password: str, confirm_password: str) -> None:
    """Enforce the existing SANKALPA password policy without echoing secrets."""
    if not password or not confirm_password:
        raise RecoveryError("Password and confirmation must not be empty.")
    if password != confirm_password:
        raise RecoveryError("Passwords do not match.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise RecoveryError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise RecoveryError(f"Password must be at most {MAX_PASSWORD_LENGTH} characters long.")


def recover_account_password(
    db: Session,
    *,
    email: str,
    new_password: str,
    confirm_password: str,
) -> RecoveryResult:
    """Update password_hash and revoke all active sessions in one transaction."""
    normalized_email = normalize_email(email)
    validate_new_password(new_password, confirm_password)

    user = auth_repository.get_user_by_email(db, normalized_email)
    if user is None:
        raise RecoveryError("No account found for the specified email.")
    if not user.is_active:
        raise RecoveryError("Account is inactive and cannot be recovered.")

    now = utc_now()
    password_hash = hash_password(new_password)

    try:
        user.password_hash = password_hash
        user.updated_at_utc = now
        db.flush()
        revoked_sessions = auth_repository.revoke_all_user_sessions(
            db,
            user.id,
            revoked_at_utc=now,
            reason="password_changed",
        )
        bind = db.get_bind()
        if inspect(bind).has_table("password_reset_tokens"):
            auth_repository.revoke_all_user_reset_tokens(
                db,
                user.id,
                revoked_at_utc=now,
                reason="password_changed",
            )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return RecoveryResult(
        user_id=user.id,
        email=user.email,
        revoked_sessions=revoked_sessions,
    )


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser accepting only --email (never passwords)."""
    parser = argparse.ArgumentParser(
        prog="python -m app.cli.recover_account",
        description=(
            "Local-only emergency account recovery. Prompts interactively for the new "
            "password and revokes all active sessions."
        ),
    )
    parser.add_argument(
        "--email",
        required=True,
        type=str,
        help="Account email address to recover.",
    )
    return parser


def prompt_for_new_password(
    prompt_fn: Callable[[str], str] = getpass.getpass,
) -> tuple[str, str]:
    """Interactively prompt twice for the new password."""
    new_password = prompt_fn(f"New password ({MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_LENGTH} chars): ")
    confirm_password = prompt_fn("Confirm new password: ")
    return new_password, confirm_password


def main(
    argv: Sequence[str] | None = None,
    *,
    settings: Settings | None = None,
    prompt_fn: Callable[[str], str] = getpass.getpass,
) -> int:
    """CLI entrypoint returning process exit code (0 on success, 1 on failure)."""
    args = build_parser().parse_args(argv)

    try:
        normalized_email = normalize_email(args.email)
        cfg = settings if settings is not None else get_settings()
        configure_logging(cfg.log_level)

        engine = build_engine(cfg.database_url)
        session_factory = build_session_factory(engine)
        try:
            with session_factory() as db:
                user = auth_repository.get_user_by_email(db, normalized_email)
                if user is None:
                    raise RecoveryError("No account found for the specified email.")
                if not user.is_active:
                    raise RecoveryError("Account is inactive and cannot be recovered.")

                new_password, confirm_password = prompt_for_new_password(prompt_fn)
                result = recover_account_password(
                    db,
                    email=normalized_email,
                    new_password=new_password,
                    confirm_password=confirm_password,
                )
        finally:
            engine.dispose()
    except RecoveryError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("Recovery cancelled.", file=sys.stderr)
        return 1
    except Exception:
        print("Error: Account recovery failed. No changes were saved.", file=sys.stderr)
        return 1

    print("Account password updated successfully.")
    print(f"Revoked active sessions: {result.revoked_sessions}")
    print("Restart SANKALPA and sign in at /login with your new password.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
