import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.settings.models import UserSettings


def get_by_user_id(db: Session, user_id: uuid.UUID) -> UserSettings | None:
    """Fetch settings strictly scoped to user_id."""
    return db.scalar(select(UserSettings).where(UserSettings.user_id == user_id))


def create(db: Session, settings_obj: UserSettings) -> UserSettings:
    """Add a new UserSettings row to the active transaction."""
    db.add(settings_obj)
    return settings_obj
