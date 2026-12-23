"""FastAPI router for decoupled Gamification APIs (M5)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.gamification import service
from app.modules.gamification.schemas import (
    AchievementsCatalogRead,
    EventTypeLiteral,
    GamificationHistoryRead,
    GamificationProfileRead,
    GamificationSyncResponse,
)

router = APIRouter(prefix="/gamification", tags=["gamification"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/profile", response_model=GamificationProfileRead)
def get_gamification_profile(
    current_user: CurrentUser,
    db: DbSession,
) -> GamificationProfileRead:
    return service.get_profile(db, current_user.id)


@router.get("/history", response_model=GamificationHistoryRead)
def get_gamification_history(
    current_user: CurrentUser,
    db: DbSession,
    event_type: Annotated[EventTypeLiteral | None, Query()] = None,
    from_date: Annotated[date | None, Query()] = None,
    to_date: Annotated[date | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> GamificationHistoryRead:
    return service.get_history(
        db,
        current_user.id,
        event_type=event_type,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset,
    )


@router.get("/achievements", response_model=AchievementsCatalogRead)
def get_gamification_achievements(
    current_user: CurrentUser,
    db: DbSession,
) -> AchievementsCatalogRead:
    return service.get_achievements_catalog(db, current_user.id)


@router.post("/sync", response_model=GamificationSyncResponse)
def sync_gamification_rewards(
    current_user: CurrentUser,
    db: DbSession,
) -> GamificationSyncResponse:
    return service.sync_rewards(db, current_user.id)
