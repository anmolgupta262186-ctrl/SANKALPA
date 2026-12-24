import logging
import secrets
import sqlite3
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import timedelta
from decimal import Decimal
from urllib.parse import urlencode

from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import ensure_sqlite_permissions, resolve_sqlite_file_path
from app.core.email import EmailDeliveryError, EmailMessage, EmailProvider
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    needs_password_rehash,
    verify_dummy_password,
    verify_password,
)
from app.core.timezones import utc_now
from app.modules.auth import repository
from app.modules.auth.models import AuthSession, PasswordResetToken, User
from app.modules.auth.schemas import (
    AuthTokenResponse,
    ChangePasswordRequest,
    ChangePasswordResponse,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    ResetPasswordRequest,
    ResetPasswordResponse,
    SessionPublic,
    SetupRequest,
    UserPublic,
)
from app.modules.settings import repository as settings_repository
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings

logger = logging.getLogger(__name__)

_UNIFORM_RESET_MESSAGE = (
    "If an active account matches that email, a password reset link has been sent."
)
_CLI_RECOVERY_HINT = (
    "Optional email password recovery is disabled. "
    "Use the local CLI: python -m app.cli.recover_account --email <email>"
)
_MAX_RESET_EMAILS_PER_USER_15M = 3
_RESET_RATE_WINDOW_SECONDS = 900


class SlidingWindowRateLimiter:
    """Lightweight in-process per-key sliding-window rate limiter (zero Redis)."""

    def __init__(self, *, max_requests: int, window_seconds: int) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self._max_requests:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def to_user_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        is_active=user.is_active,
        last_login_at_utc=user.last_login_at_utc,
        created_at_utc=user.created_at_utc,
    )


def _issue_session_tokens(
    db: Session,
    user: User,
    settings: Settings,
    *,
    user_agent: str | None,
    ip_address: str | None,
    family_id: uuid.UUID | None = None,
) -> tuple[AuthTokenResponse, AuthSession, str]:
    now = utc_now()
    raw_refresh = generate_refresh_token()
    session_row = AuthSession(
        id=uuid.uuid4(),
        user_id=user.id,
        family_id=family_id or uuid.uuid4(),
        token_hash=hash_refresh_token(raw_refresh),
        user_agent=user_agent[:255] if user_agent else None,
        ip_address=ip_address[:64] if ip_address else None,
        created_at_utc=now,
        last_used_at_utc=now,
        expires_at_utc=now + timedelta(days=settings.refresh_token_expire_days),
    )
    repository.create_session(db, session_row)
    db.flush()

    access_token, expires_in = create_access_token(user.id, session_row.id, settings)
    response = AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=to_user_public(user),
    )
    return response, session_row, raw_refresh


def is_initialized(db: Session) -> bool:
    return repository.count_users(db) > 0


def get_user_count(db: Session) -> int:
    """Return total user count for instance-wide authorization checks (H-3)."""
    return repository.count_users(db)


def resolve_active_session_and_user(
    db: Session,
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
) -> tuple[AuthSession, User] | None:
    """Resolve (session, user) only if session (or rotated family) is still active."""
    return repository.get_active_session_and_user(
        db,
        user_id=user_id,
        session_id=session_id,
        now_utc=utc_now(),
    )


def resolve_active_user_for_session(
    db: Session,
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
) -> User | None:
    """Resolve user only if the access token's session (or rotated family) is still active."""
    result = resolve_active_session_and_user(
        db,
        user_id=user_id,
        session_id=session_id,
    )
    if result is None:
        return None
    return result[1]


def run_setup(
    db: Session,
    payload: SetupRequest,
    settings: Settings,
    *,
    user_agent: str | None,
    ip_address: str | None,
) -> tuple[AuthTokenResponse, str]:
    """Perform one-time single-user onboarding inside a single transaction."""
    if repository.count_users(db) > 0:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="SETUP_ALREADY_COMPLETED",
            message="Initial setup has already been completed.",
        )

    now = utc_now()
    user = User(
        id=uuid.uuid4(),
        email=payload.email.lower(),
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        is_active=True,
        role="user",
        last_login_at_utc=now,
        created_at_utc=now,
        updated_at_utc=now,
    )
    repository.create_user(db, user)
    db.flush()

    targets = payload.targets_json if payload.targets_json is not None else build_default_targets()
    user_settings = UserSettings(
        user_id=user.id,
        timezone=payload.timezone,
        currency=payload.currency,
        week_start_day=payload.week_start_day,
        targets_json=targets.model_dump(mode="json"),
        active_formula_version="v1.0.0",
        scoring_missing_policy="normalize_active",
        scoring_min_coverage_pct=Decimal("50.00"),
        hide_private_mode=False,
        vault_enabled=False,
        vault_autolock_seconds=300,
        vault_include_restraint_signal=False,
        updated_at_utc=now,
        version=1,
    )
    settings_repository.create(db, user_settings)
    db.flush()

    token_response, _session, raw_refresh = _issue_session_tokens(
        db,
        user,
        settings,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.commit()
    return token_response, raw_refresh


def login(
    db: Session,
    payload: LoginRequest,
    settings: Settings,
    *,
    user_agent: str | None,
    ip_address: str | None,
) -> tuple[AuthTokenResponse, str]:
    """Authenticate email/password with Argon2id and create a persistent session."""
    user = repository.get_user_by_email(db, payload.email)
    if user is None:
        verify_dummy_password(payload.password)
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )
    if not verify_password(user.password_hash, payload.password):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )
    if not user.is_active:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="ACCOUNT_INACTIVE",
            message="Account is disabled.",
        )

    now = utc_now()
    if needs_password_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
    user.last_login_at_utc = now
    user.updated_at_utc = now

    token_response, _session, raw_refresh = _issue_session_tokens(
        db,
        user,
        settings,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.commit()
    return token_response, raw_refresh


def refresh_session(
    db: Session,
    raw_refresh_token: str | None,
    settings: Settings,
    *,
    user_agent: str | None,
    ip_address: str | None,
) -> tuple[AuthTokenResponse, str]:
    """Atomically rotate a persistent opaque refresh token with reuse detection."""
    if not raw_refresh_token:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_REFRESH_TOKEN",
            message="Refresh session not found.",
        )

    token_hash = hash_refresh_token(raw_refresh_token)
    now = utc_now()
    claimed = repository.claim_session_for_rotation(
        db,
        token_hash=token_hash,
        revoked_at_utc=now,
    )

    if claimed:
        session_row = repository.get_session_by_token_hash(db, token_hash)
        if session_row is None:
            db.rollback()
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                code="INVALID_REFRESH_TOKEN",
                message="Refresh session is invalid.",
            )
        user = repository.get_user_by_id(db, session_row.user_id)
        if user is None or not user.is_active:
            session_row.revoked_reason = "admin_revoked"
            db.commit()
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                code="UNAUTHORIZED",
                message="Account is unavailable.",
            )
        token_response, new_session, new_raw_refresh = _issue_session_tokens(
            db,
            user,
            settings,
            user_agent=user_agent,
            ip_address=ip_address,
            family_id=session_row.family_id,
        )
        session_row.replaced_by_session_id = new_session.id
        db.commit()
        return token_response, new_raw_refresh

    session_row = repository.get_session_by_token_hash(db, token_hash)
    if session_row is None:
        db.rollback()
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_REFRESH_TOKEN",
            message="Refresh session is invalid.",
        )

    if session_row.revoked_at_utc is not None:
        if (
            session_row.revoked_reason == "rotated"
            or session_row.replaced_by_session_id is not None
        ):
            revoked_count = repository.revoke_session_family(
                db,
                session_row.family_id,
                revoked_at_utc=now,
                reason="reuse_detected",
            )
            db.commit()
            logger.warning(
                "Refresh token reuse detected family_id=%s user_id=%s revoked_sessions=%d",
                session_row.family_id,
                session_row.user_id,
                revoked_count,
            )
            raise AppError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                code="REFRESH_TOKEN_REUSE_DETECTED",
                message="Refresh token reuse detected; session family revoked. Please sign in.",
            )
        db.rollback()
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_REFRESH_TOKEN",
            message="Refresh session has been revoked.",
        )

    if session_row.expires_at_utc <= now:
        repository.mark_session_expired_if_active(
            db,
            session_id=session_row.id,
            revoked_at_utc=now,
        )
        db.commit()
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="SESSION_EXPIRED",
            message="Session expired. Please sign in again.",
        )

    db.rollback()
    raise AppError(
        status_code=status.HTTP_401_UNAUTHORIZED,
        code="INVALID_REFRESH_TOKEN",
        message="Refresh session is invalid.",
    )


def logout(db: Session, raw_refresh_token: str | None) -> None:
    """Persistently revoke the refresh session on logout."""
    if not raw_refresh_token:
        return
    token_hash = hash_refresh_token(raw_refresh_token)
    if repository.revoke_session_by_token_hash(
        db,
        token_hash,
        revoked_at_utc=utc_now(),
        reason="logout",
    ):
        db.commit()
    else:
        db.rollback()


def request_password_reset(
    db: Session,
    payload: ForgotPasswordRequest,
    settings: Settings,
    email_provider: EmailProvider | None,
    rate_limiter: SlidingWindowRateLimiter,
    *,
    ip_address: str | None,
    user_agent: str | None,
) -> ForgotPasswordResponse:
    """Issue a hashed single-use password reset token and dispatch email (ARD-13).

    - When EMAIL_RECOVERY_ENABLED=false, raises 503 BEFORE any DB lookup (zero enumeration).
    - When enabled, always returns a uniform 202 response for unknown, inactive, rate-limited,
      and transient provider-failure cases.
    """
    if not settings.email_recovery_enabled:
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="EMAIL_RECOVERY_UNAVAILABLE",
            message=_CLI_RECOVERY_HINT,
        )

    rate_key = ip_address or "unknown"
    if not rate_limiter.allow(rate_key):
        raise AppError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMITED",
            message="Too many password reset requests. Please try again later.",
        )

    user = repository.get_user_by_email(db, payload.email)
    if user is None or not user.is_active:
        return ForgotPasswordResponse(message=_UNIFORM_RESET_MESSAGE)

    now = utc_now()
    window_start = now - timedelta(seconds=_RESET_RATE_WINDOW_SECONDS)
    if (
        repository.count_recent_reset_tokens_for_user(db, user.id, since_utc=window_start)
        >= _MAX_RESET_EMAILS_PER_USER_15M
    ):
        logger.warning("Password reset per-account rate limit reached user_id=%s", user.id)
        return ForgotPasswordResponse(message=_UNIFORM_RESET_MESSAGE)

    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_refresh_token(raw_token)
    repository.supersede_active_reset_tokens(db, user.id, revoked_at_utc=now)
    token_row = PasswordResetToken(
        id=uuid.uuid4(),
        user_id=user.id,
        token_hash=token_hash,
        created_at_utc=now,
        expires_at_utc=now + timedelta(minutes=settings.password_reset_token_expire_minutes),
        requested_ip=ip_address[:64] if ip_address else None,
        requested_user_agent=user_agent[:255] if user_agent else None,
    )
    repository.create_password_reset_token(db, token_row)
    db.commit()

    # Build reset URL strictly from APP_PUBLIC_BASE_URL — never request Host/Origin headers.
    reset_url = f"{settings.app_public_base_url}/reset-password?{urlencode({'token': raw_token})}"
    expire_min = settings.password_reset_token_expire_minutes
    email_msg = EmailMessage(
        to=user.email,
        subject="Reset your SANKALPA password",
        text=(
            f"A password reset was requested for your SANKALPA account.\n\n"
            f"Reset link (expires in {expire_min} minutes):\n{reset_url}\n\n"
            "If you did not request this, you can safely ignore this email.\n"
            "Note: This does not reset or unlock any separate Private Vault passcode."
        ),
        html=(
            f"<p>A password reset was requested for your SANKALPA account.</p>"
            f'<p><a href="{reset_url}">Reset your password</a> '
            f"(expires in {expire_min} minutes).</p>"
            "<p>If you did not request this, you can safely ignore this email.</p>"
            "<p><em>Note: This does not reset or unlock any separate Private Vault "
            "passcode.</em></p>"
        ),
    )

    if email_provider is None:
        repository.revoke_reset_token_by_id(
            db,
            token_row.id,
            revoked_at_utc=utc_now(),
            reason="delivery_failed",
        )
        db.commit()
        logger.warning("Password reset provider missing; revoked token user_id=%s", user.id)
        return ForgotPasswordResponse(message=_UNIFORM_RESET_MESSAGE)

    try:
        email_provider.send(email_msg)
    except EmailDeliveryError as exc:
        repository.revoke_reset_token_by_id(
            db,
            token_row.id,
            revoked_at_utc=utc_now(),
            reason="delivery_failed",
        )
        db.commit()
        logger.warning(
            "Password reset email delivery failed user_id=%s reason=%s",
            user.id,
            exc,
        )
    return ForgotPasswordResponse(message=_UNIFORM_RESET_MESSAGE)


def confirm_password_reset(
    db: Session,
    payload: ResetPasswordRequest,
) -> ResetPasswordResponse:
    """Atomically consume a single-use reset token, update password, and revoke all sessions."""
    now = utc_now()
    token_hash = hash_refresh_token(payload.token)
    claimed = repository.claim_reset_token_for_use(
        db,
        token_hash=token_hash,
        used_at_utc=now,
    )
    if not claimed:
        db.rollback()
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_OR_EXPIRED_RESET_TOKEN",
            message="Password reset link is invalid, expired, or has already been used.",
        )

    token_row = repository.get_reset_token_by_hash(db, token_hash)
    if token_row is None:
        db.rollback()
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_OR_EXPIRED_RESET_TOKEN",
            message="Password reset link is invalid, expired, or has already been used.",
        )

    user = repository.get_user_by_id(db, token_row.user_id)
    if user is None or not user.is_active:
        db.rollback()
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_OR_EXPIRED_RESET_TOKEN",
            message="Password reset link is invalid, expired, or has already been used.",
        )

    user.password_hash = hash_password(payload.new_password)
    user.updated_at_utc = now
    repository.revoke_all_user_reset_tokens(
        db,
        user.id,
        revoked_at_utc=now,
        reason="password_changed",
    )
    repository.revoke_all_user_sessions(
        db,
        user.id,
        revoked_at_utc=now,
        reason="password_changed",
    )
    db.commit()
    return ResetPasswordResponse(
        message="Password updated successfully. All prior sessions have been signed out."
    )


ACCOUNT_DELETE_PHRASE = "DELETE MY ACCOUNT"


def change_password(
    db: Session,
    user: User,
    *,
    current_family_id: uuid.UUID,
    payload: ChangePasswordRequest,
    settings: Settings,
    user_agent: str | None,
    ip_address: str | None,
) -> tuple[ChangePasswordResponse, str]:
    """Verify current password, update Argon2id hash, revoke other sessions & rotate current."""
    if not verify_password(user.password_hash, payload.current_password):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CURRENT_PASSWORD",
            message="Current password is incorrect.",
        )
    if payload.new_password == payload.current_password:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="SAME_PASSWORD",
            message="New password must be different from your current password.",
        )

    now = utc_now()
    user.password_hash = hash_password(payload.new_password)
    user.updated_at_utc = now

    revoked_others = repository.revoke_other_user_sessions(
        db,
        user.id,
        exclude_family_id=current_family_id,
        revoked_at_utc=now,
        reason="password_changed",
    )
    repository.revoke_all_user_reset_tokens(
        db,
        user.id,
        revoked_at_utc=now,
        reason="password_changed",
    )

    # Issue fresh session in a NEW family_id so prior access tokens are immediately rejected.
    token_response, new_session, new_raw_refresh = _issue_session_tokens(
        db,
        user,
        settings,
        user_agent=user_agent,
        ip_address=ip_address,
        family_id=uuid.uuid4(),
    )
    repository.revoke_family_sessions_as_rotated(
        db,
        user.id,
        current_family_id,
        revoked_at_utc=now,
        replaced_by_session_id=new_session.id,
    )
    db.commit()

    return (
        ChangePasswordResponse(
            access_token=token_response.access_token,
            token_type=token_response.token_type,
            expires_in=token_response.expires_in,
            user=token_response.user,
            revoked_other_sessions=revoked_others,
        ),
        new_raw_refresh,
    )


def list_active_sessions(
    db: Session,
    user_id: uuid.UUID,
    *,
    current_session_id: uuid.UUID,
    current_family_id: uuid.UUID,
) -> list[SessionPublic]:
    """List active sessions scoped to user_id without exposing token hashes."""
    rows = repository.list_active_user_sessions(db, user_id, now_utc=utc_now())
    return [
        SessionPublic(
            id=row.id,
            is_current=(row.id == current_session_id or row.family_id == current_family_id),
            user_agent=row.user_agent,
            ip_address=row.ip_address,
            created_at_utc=row.created_at_utc,
            last_used_at_utc=row.last_used_at_utc,
            expires_at_utc=row.expires_at_utc,
        )
        for row in rows
    ]


def revoke_single_session(
    db: Session,
    user_id: uuid.UUID,
    *,
    target_session_id: uuid.UUID,
    current_session_id: uuid.UUID,
    current_family_id: uuid.UUID,
) -> bool:
    """Revoke one active session owned by user_id. Returns True if it was the current family."""
    now = utc_now()
    row = repository.get_active_user_session_by_id(
        db,
        user_id,
        target_session_id,
        now_utc=now,
    )
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="SESSION_NOT_FOUND",
            message="Active session not found.",
        )
    is_current = row.id == current_session_id or row.family_id == current_family_id
    repository.revoke_session(db, row, revoked_at_utc=now, reason="logout")
    db.commit()
    return is_current


def revoke_other_sessions(
    db: Session,
    user_id: uuid.UUID,
    *,
    current_family_id: uuid.UUID,
) -> int:
    """Revoke all active sessions for user_id outside current_family_id."""
    revoked_count = repository.revoke_other_user_sessions(
        db,
        user_id,
        exclude_family_id=current_family_id,
        revoked_at_utc=utc_now(),
        reason="logout",
    )
    db.commit()
    return revoked_count


def _compact_sqlite_after_delete(settings: Settings) -> None:
    """Best-effort WAL checkpoint + VACUUM after account deletion (never rolls back delete)."""
    db_path = resolve_sqlite_file_path(settings.database_url)
    if db_path is None or not db_path.is_file():
        return
    try:
        conn = sqlite3.connect(str(db_path), timeout=5.0, isolation_level=None)
        try:
            conn.execute("PRAGMA busy_timeout = 5000;")
            pre_ckpt = conn.execute("PRAGMA wal_checkpoint(TRUNCATE);").fetchone()
            if pre_ckpt is not None and int(pre_ckpt[0]) != 0:
                logger.warning(
                    "Pre-VACUUM SQLite wal_checkpoint(TRUNCATE) busy=%s log=%s checkpointed=%s",
                    pre_ckpt[0],
                    pre_ckpt[1],
                    pre_ckpt[2],
                )
            conn.execute("VACUUM;")
            post_ckpt = conn.execute("PRAGMA wal_checkpoint(TRUNCATE);").fetchone()
            if post_ckpt is not None and int(post_ckpt[0]) != 0:
                logger.warning(
                    "Post-VACUUM SQLite wal_checkpoint(TRUNCATE) busy=%s log=%s checkpointed=%s",
                    post_ckpt[0],
                    post_ckpt[1],
                    post_ckpt[2],
                )
        finally:
            conn.close()
        ensure_sqlite_permissions(settings.database_url)
    except sqlite3.Error as exc:
        logger.warning(
            "Post-deletion SQLite checkpoint/VACUUM skipped reason=%s",
            exc.__class__.__name__,
        )


def delete_account(
    db: Session,
    user: User,
    payload: DeleteAccountRequest,
    settings: Settings,
) -> None:
    """Verify email, phrase, and Argon2id password, hard-delete user, and compact SQLite."""
    if (
        payload.confirm_email.strip().lower() != user.email.lower()
        or payload.confirm_phrase != ACCOUNT_DELETE_PHRASE
    ):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="ACCOUNT_DELETE_CONFIRMATION_MISMATCH",
            message=(
                f"Confirmation email must match your account email and confirmation phrase "
                f"must be exactly '{ACCOUNT_DELETE_PHRASE}'."
            ),
        )
    if not verify_password(user.password_hash, payload.current_password):
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CURRENT_PASSWORD",
            message="Current password is incorrect.",
        )

    user_id = user.id
    repository.delete_user(db, user)
    db.commit()
    db.close()
    logger.info("Account hard-deleted user_id=%s", user_id)

    _compact_sqlite_after_delete(settings)
