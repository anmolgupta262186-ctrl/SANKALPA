import uuid
from datetime import datetime

from sqlalchemy import and_, exists, func, or_, select, update
from sqlalchemy.orm import Session, aliased

from app.modules.auth.models import AuthSession, PasswordResetToken, User


def count_users(db: Session) -> int:
    count = db.scalar(select(func.count()).select_from(User))
    return int(count or 0)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def get_user_by_id(db: Session, user_id: uuid.UUID) -> User | None:
    return db.scalar(select(User).where(User.id == user_id))


def create_user(db: Session, user: User) -> User:
    db.add(user)
    return user


def create_session(db: Session, session_row: AuthSession) -> AuthSession:
    db.add(session_row)
    return session_row


def get_session_by_token_hash(db: Session, token_hash: str) -> AuthSession | None:
    return db.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash))


def get_active_session_and_user(
    db: Session,
    *,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    now_utc: datetime,
) -> tuple[AuthSession, User] | None:
    """Return (session, user) if the access token's session is active or belongs to an active
    rotated lineage within the same family.

    - Active session (unrevoked and unexpired): accepted via direct PK lookup.
    - Rotated session (revoked_reason='rotated', replaced_by_session_id IS NOT NULL):
      accepted only while at least one unrevoked, unexpired session remains in its family,
      preserving normal rotation while ensuring logout or reuse detection immediately
      invalidates every access token in that family.
    """
    active_family = aliased(AuthSession)
    has_active_family_session = exists(
        select(1).where(
            active_family.family_id == AuthSession.family_id,
            active_family.user_id == AuthSession.user_id,
            active_family.revoked_at_utc.is_(None),
            active_family.expires_at_utc > now_utc,
        )
    )
    stmt = (
        select(AuthSession, User)
        .join(User, User.id == AuthSession.user_id)
        .where(
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
            or_(
                and_(
                    AuthSession.revoked_at_utc.is_(None),
                    AuthSession.expires_at_utc > now_utc,
                ),
                and_(
                    AuthSession.revoked_reason == "rotated",
                    AuthSession.replaced_by_session_id.is_not(None),
                    has_active_family_session,
                ),
            ),
        )
    )
    row = db.execute(stmt).first()
    if row is None:
        return None
    return row[0], row[1]


def claim_session_for_rotation(
    db: Session,
    *,
    token_hash: str,
    revoked_at_utc: datetime,
) -> bool:
    """Atomically claim an active, unexpired refresh session for single-use rotation.

    Executing this conditional UPDATE before any SELECT ensures SQLite acquires a
    RESERVED write lock immediately (avoiding WAL read-to-write lock upgrade errors)
    and PostgreSQL locks the matching row so only one concurrent refresh can succeed.
    """
    result = db.execute(
        update(AuthSession)
        .where(
            AuthSession.token_hash == token_hash,
            AuthSession.revoked_at_utc.is_(None),
            AuthSession.expires_at_utc > revoked_at_utc,
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason="rotated",
            last_used_at_utc=revoked_at_utc,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0) == 1  # type: ignore[attr-defined]


def mark_session_expired_if_active(
    db: Session,
    *,
    session_id: uuid.UUID,
    revoked_at_utc: datetime,
) -> bool:
    result = db.execute(
        update(AuthSession)
        .where(
            AuthSession.id == session_id,
            AuthSession.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason="expired",
            last_used_at_utc=revoked_at_utc,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0) == 1  # type: ignore[attr-defined]


def revoke_session_by_token_hash(
    db: Session,
    token_hash: str,
    *,
    revoked_at_utc: datetime,
    reason: str,
) -> bool:
    result = db.execute(
        update(AuthSession)
        .where(
            AuthSession.token_hash == token_hash,
            AuthSession.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason=reason,
            last_used_at_utc=revoked_at_utc,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0) == 1  # type: ignore[attr-defined]


def revoke_session(
    db: Session,
    session_row: AuthSession,
    *,
    revoked_at_utc: datetime,
    reason: str,
    replaced_by_session_id: uuid.UUID | None = None,
) -> None:
    session_row.revoked_at_utc = revoked_at_utc
    session_row.revoked_reason = reason
    session_row.last_used_at_utc = revoked_at_utc
    if replaced_by_session_id is not None:
        session_row.replaced_by_session_id = replaced_by_session_id


def revoke_session_family(
    db: Session,
    family_id: uuid.UUID,
    *,
    revoked_at_utc: datetime,
    reason: str,
) -> int:
    """Persistently revoke every active session belonging to family_id."""
    result = db.execute(
        update(AuthSession)
        .where(
            AuthSession.family_id == family_id,
            AuthSession.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason=reason,
            last_used_at_utc=revoked_at_utc,
        )
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


def revoke_all_user_sessions(
    db: Session,
    user_id: uuid.UUID,
    *,
    revoked_at_utc: datetime,
    reason: str,
) -> int:
    result = db.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason=reason,
            last_used_at_utc=revoked_at_utc,
        )
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


def list_active_user_sessions(
    db: Session,
    user_id: uuid.UUID,
    *,
    now_utc: datetime,
) -> list[AuthSession]:
    """Return unrevoked, unexpired sessions for user_id ordered by most recent activity."""
    return list(
        db.scalars(
            select(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at_utc.is_(None),
                AuthSession.expires_at_utc > now_utc,
            )
            .order_by(AuthSession.last_used_at_utc.desc(), AuthSession.created_at_utc.desc())
        )
    )


def get_active_user_session_by_id(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    *,
    now_utc: datetime,
) -> AuthSession | None:
    return db.scalar(
        select(AuthSession).where(
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
            AuthSession.revoked_at_utc.is_(None),
            AuthSession.expires_at_utc > now_utc,
        )
    )


def revoke_other_user_sessions(
    db: Session,
    user_id: uuid.UUID,
    *,
    exclude_family_id: uuid.UUID,
    revoked_at_utc: datetime,
    reason: str,
) -> int:
    """Revoke all active sessions for user_id outside exclude_family_id."""
    result = db.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.family_id != exclude_family_id,
            AuthSession.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason=reason,
            last_used_at_utc=revoked_at_utc,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


def revoke_family_sessions_as_rotated(
    db: Session,
    user_id: uuid.UUID,
    family_id: uuid.UUID,
    *,
    revoked_at_utc: datetime,
    replaced_by_session_id: uuid.UUID,
) -> int:
    """Mark active sessions in an old family as rotated pointing to a new family session.

    Because the new session uses a fresh family_id, old access tokens in the previous
    family immediately lose access while keeping audit lineage intact.
    """
    result = db.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.family_id == family_id,
            AuthSession.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason="rotated",
            replaced_by_session_id=replaced_by_session_id,
            last_used_at_utc=revoked_at_utc,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


def delete_user(db: Session, user: User) -> None:
    """Delete user row (ON DELETE CASCADE removes all owned tenant records)."""
    db.delete(user)


def create_password_reset_token(db: Session, token_row: PasswordResetToken) -> PasswordResetToken:
    db.add(token_row)
    return token_row


def get_reset_token_by_hash(db: Session, token_hash: str) -> PasswordResetToken | None:
    return db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))


def supersede_active_reset_tokens(
    db: Session,
    user_id: uuid.UUID,
    *,
    revoked_at_utc: datetime,
) -> int:
    result = db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at_utc.is_(None),
            PasswordResetToken.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason="superseded",
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


def count_recent_reset_tokens_for_user(
    db: Session,
    user_id: uuid.UUID,
    *,
    since_utc: datetime,
) -> int:
    count = db.scalar(
        select(func.count())
        .select_from(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.created_at_utc >= since_utc,
        )
    )
    return int(count or 0)


def revoke_reset_token_by_id(
    db: Session,
    token_id: uuid.UUID,
    *,
    revoked_at_utc: datetime,
    reason: str,
) -> bool:
    result = db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.id == token_id,
            PasswordResetToken.used_at_utc.is_(None),
            PasswordResetToken.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason=reason,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0) == 1  # type: ignore[attr-defined]


def claim_reset_token_for_use(
    db: Session,
    *,
    token_hash: str,
    used_at_utc: datetime,
) -> bool:
    """Atomically claim a valid, unused, unrevoked, unexpired reset token."""
    result = db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at_utc.is_(None),
            PasswordResetToken.revoked_at_utc.is_(None),
            PasswordResetToken.expires_at_utc > used_at_utc,
        )
        .values(used_at_utc=used_at_utc)
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0) == 1  # type: ignore[attr-defined]


def revoke_all_user_reset_tokens(
    db: Session,
    user_id: uuid.UUID,
    *,
    revoked_at_utc: datetime,
    reason: str,
) -> int:
    result = db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at_utc.is_(None),
            PasswordResetToken.revoked_at_utc.is_(None),
        )
        .values(
            revoked_at_utc=revoked_at_utc,
            revoked_reason=reason,
        )
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)  # type: ignore[attr-defined]
