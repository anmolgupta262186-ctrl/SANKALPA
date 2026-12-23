"""FastAPI router for read-only Analytics, Trends, Comparisons & Correlations (M5)."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.analytics import service
from app.modules.analytics.engine import Granularity
from app.modules.analytics.schemas import (
    AnalyticsBreakdownRead,
    AnalyticsCompareRead,
    AnalyticsCorrelationsRead,
    AnalyticsOverviewRead,
    AnalyticsTrendsRead,
)
from app.modules.auth.models import User
from app.modules.gamification import service as gamification_service
from app.modules.gamification.schemas import GamificationProfileRead

router = APIRouter(prefix="/analytics", tags=["analytics"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/overview", response_model=AnalyticsOverviewRead)
def get_analytics_overview(
    current_user: CurrentUser,
    db: DbSession,
    from_date: Annotated[date | None, Query()] = None,
    to_date: Annotated[date | None, Query()] = None,
    preset: Annotated[str | None, Query()] = "30d",
    include_archived: Annotated[bool, Query()] = False,
) -> AnalyticsOverviewRead:
    return service.get_overview(
        db,
        current_user.id,
        from_date=from_date,
        to_date=to_date,
        preset=preset,
        include_archived=include_archived,
    )


@router.get("/trends", response_model=AnalyticsTrendsRead)
def get_analytics_trends(
    current_user: CurrentUser,
    db: DbSession,
    from_date: Annotated[date | None, Query()] = None,
    to_date: Annotated[date | None, Query()] = None,
    granularity: Annotated[Granularity, Query()] = "daily",
    tracker_id: Annotated[uuid.UUID | None, Query()] = None,
    workspace_id: Annotated[uuid.UUID | None, Query()] = None,
    category_id: Annotated[uuid.UUID | None, Query()] = None,
    include_archived: Annotated[bool, Query()] = False,
) -> AnalyticsTrendsRead:
    return service.get_trends(
        db,
        current_user.id,
        from_date=from_date,
        to_date=to_date,
        granularity=granularity,
        tracker_id=tracker_id,
        workspace_id=workspace_id,
        category_id=category_id,
        include_archived=include_archived,
    )


@router.get("/breakdown", response_model=AnalyticsBreakdownRead)
def get_analytics_breakdown(
    current_user: CurrentUser,
    db: DbSession,
    from_date: Annotated[date | None, Query()] = None,
    to_date: Annotated[date | None, Query()] = None,
    include_archived: Annotated[bool, Query()] = False,
) -> AnalyticsBreakdownRead:
    return service.get_breakdown(
        db,
        current_user.id,
        from_date=from_date,
        to_date=to_date,
        include_archived=include_archived,
    )


@router.get("/compare", response_model=AnalyticsCompareRead)
def get_analytics_compare(
    current_user: CurrentUser,
    db: DbSession,
    preset: Annotated[str, Query()] = "wow",
    period_a_from: Annotated[date | None, Query()] = None,
    period_a_to: Annotated[date | None, Query()] = None,
    period_b_from: Annotated[date | None, Query()] = None,
    period_b_to: Annotated[date | None, Query()] = None,
    tracker_id: Annotated[uuid.UUID | None, Query()] = None,
    workspace_id: Annotated[uuid.UUID | None, Query()] = None,
    category_id: Annotated[uuid.UUID | None, Query()] = None,
    include_archived: Annotated[bool, Query()] = False,
) -> AnalyticsCompareRead:
    return service.get_comparison(
        db,
        current_user.id,
        preset=preset,
        period_a_from=period_a_from,
        period_a_to=period_a_to,
        period_b_from=period_b_from,
        period_b_to=period_b_to,
        tracker_id=tracker_id,
        workspace_id=workspace_id,
        category_id=category_id,
        include_archived=include_archived,
    )


@router.get("/correlations", response_model=AnalyticsCorrelationsRead)
def get_analytics_correlations(
    current_user: CurrentUser,
    db: DbSession,
    from_date: Annotated[date | None, Query()] = None,
    to_date: Annotated[date | None, Query()] = None,
    series_x: Annotated[str | None, Query()] = None,
    series_y: Annotated[str | None, Query()] = None,
    include_archived: Annotated[bool, Query()] = False,
) -> AnalyticsCorrelationsRead:
    return service.get_correlations(
        db,
        current_user.id,
        from_date=from_date,
        to_date=to_date,
        series_x=series_x,
        series_y=series_y,
        include_archived=include_archived,
    )


@router.get("/gamification", response_model=GamificationProfileRead)
def get_analytics_gamification(
    current_user: CurrentUser,
    db: DbSession,
) -> GamificationProfileRead:
    return gamification_service.get_profile(db, current_user.id)
