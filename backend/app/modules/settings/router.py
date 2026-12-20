from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.settings import service
from app.modules.settings.schemas import SettingsRead, SettingsUpdate

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=SettingsRead)
def read_settings(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SettingsRead:
    """Return authenticated user's settings and editable scoring targets."""
    return service.get_settings(db, current_user)


@router.patch("", response_model=SettingsRead)
def patch_settings(
    payload: SettingsUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SettingsRead:
    """Update authenticated user's settings with optimistic concurrency control."""
    return service.update_settings(db, current_user, payload)
