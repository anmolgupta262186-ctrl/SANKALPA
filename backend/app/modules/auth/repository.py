import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.modules.auth.models import AuthSession, User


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
