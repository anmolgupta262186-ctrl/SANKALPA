import logging
import uuid
from datetime import timedelta

from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import Settings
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
from app.modules.auth.models import AuthSession, User
from app.modules.auth.schemas import AuthTokenResponse, LoginRequest, SetupRequest, UserPublic
from app.modules.settings import repository as settings_repository
from app.modules.settings.defaults import build_default_targets
from app.modules.settings.models import UserSettings

logger = logging.getLogger(__name__)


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


def resolve_active_user_for_session(
    db: Session,
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
) -> User | None:
    """Resolve user only if the access token's session (or rotated family) is still active."""
    result = repository.get_active_session_and_user(
        db,
        user_id=user_id,
        session_id=session_id,
        now_utc=utc_now(),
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
