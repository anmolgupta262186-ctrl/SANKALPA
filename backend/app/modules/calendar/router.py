"""FastAPI router for calendar presets, marks, month/day views, flags, and rebuild."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.calendar import marks_service, presets_service, summary_service
from app.modules.calendar.schemas import (
    CalendarHeatmapRead,
    CalendarMonthRead,
    CalendarWeekRead,
    DayFlagsRead,
    DayFlagsUpdate,
    DayInspectorSummariesRead,
    DayMarkRead,
    DayMarkUpsert,
    RebuildRequest,
    RebuildResponse,
    StatusPresetCreate,
    StatusPresetRead,
    StatusPresetUpdate,
)
from app.modules.workspaces.schemas import ReorderRequest

router = APIRouter(tags=["calendar"])


@router.get("/calendar/status-presets", response_model=list[StatusPresetRead])
def list_status_presets(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    include_archived: Annotated[bool, Query()] = False,
) -> list[StatusPresetRead]:
    return presets_service.list_presets(db, current_user.id, include_archived=include_archived)


@router.post(
    "/calendar/status-presets",
    response_model=StatusPresetRead,
    status_code=status.HTTP_201_CREATED,
)
def create_status_preset(
    payload: StatusPresetCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> StatusPresetRead:
    return presets_service.create_preset(db, current_user.id, payload)


@router.put("/calendar/status-presets/reorder", response_model=list[StatusPresetRead])
def reorder_status_presets(
    payload: ReorderRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[StatusPresetRead]:
    return presets_service.reorder_presets(db, current_user.id, payload)


@router.patch("/calendar/status-presets/{preset_id}", response_model=StatusPresetRead)
def update_status_preset(
    preset_id: uuid.UUID,
    payload: StatusPresetUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> StatusPresetRead:
    return presets_service.update_preset(db, current_user.id, preset_id, payload)


@router.post("/calendar/status-presets/{preset_id}/archive", response_model=StatusPresetRead)
def archive_status_preset(
    preset_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> StatusPresetRead:
    return presets_service.archive_preset(db, current_user.id, preset_id)


@router.get("/calendar/marks", response_model=list[DayMarkRead])
def list_marks(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    scope: Annotated[str | None, Query()] = None,
    tracker_id: Annotated[uuid.UUID | None, Query()] = None,
    from_date: Annotated[date | None, Query(alias="from")] = None,
    to_date: Annotated[date | None, Query(alias="to")] = None,
) -> list[DayMarkRead]:
    return marks_service.list_marks(
        db,
        current_user.id,
        scope=scope,
        tracker_id=tracker_id,
        from_date=from_date,
        to_date=to_date,
    )


@router.put("/calendar/marks/{record_date}", response_model=DayMarkRead)
def upsert_overall_mark(
    record_date: date,
    payload: DayMarkUpsert,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DayMarkRead:
    return marks_service.upsert_overall_mark(db, current_user.id, record_date, payload)


@router.delete("/calendar/marks/{record_date}", status_code=status.HTTP_204_NO_CONTENT)
def delete_overall_mark(
    record_date: date,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    marks_service.delete_overall_mark(db, current_user.id, record_date)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/trackers/{tracker_id}/calendar/marks/{record_date}", response_model=DayMarkRead)
def upsert_tracker_mark(
    tracker_id: uuid.UUID,
    record_date: date,
    payload: DayMarkUpsert,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DayMarkRead:
    return marks_service.upsert_tracker_mark(db, current_user.id, tracker_id, record_date, payload)


@router.delete(
    "/trackers/{tracker_id}/calendar/marks/{record_date}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_tracker_mark(
    tracker_id: uuid.UUID,
    record_date: date,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    marks_service.delete_tracker_mark(db, current_user.id, tracker_id, record_date)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/calendar/month", response_model=CalendarMonthRead)
def get_overall_month(
    year: Annotated[int, Query(ge=2000, le=2100)],
    month: Annotated[int, Query(ge=1, le=12)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CalendarMonthRead:
    return summary_service.get_overall_month(db, current_user.id, year, month)


@router.get("/trackers/{tracker_id}/calendar/month", response_model=CalendarMonthRead)
def get_tracker_month(
    tracker_id: uuid.UUID,
    year: Annotated[int, Query(ge=2000, le=2100)],
    month: Annotated[int, Query(ge=1, le=12)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CalendarMonthRead:
    return summary_service.get_tracker_month(db, current_user.id, tracker_id, year, month)


@router.get("/calendar/heatmap", response_model=CalendarHeatmapRead)
def get_overall_heatmap(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    year: Annotated[int | None, Query(ge=2000, le=2100)] = None,
    tracker_id: Annotated[uuid.UUID | None, Query()] = None,
) -> CalendarHeatmapRead:
    return summary_service.get_overall_heatmap(db, current_user.id, year, tracker_id=tracker_id)


@router.get("/trackers/{tracker_id}/calendar/heatmap", response_model=CalendarHeatmapRead)
def get_tracker_heatmap(
    tracker_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    year: Annotated[int | None, Query(ge=2000, le=2100)] = None,
) -> CalendarHeatmapRead:
    return summary_service.get_tracker_heatmap(db, current_user.id, tracker_id, year)


@router.get("/calendar/week", response_model=CalendarWeekRead)
def get_week_matrix(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    anchor_date: Annotated[date | None, Query(alias="date")] = None,
    include_archived: Annotated[bool, Query()] = False,
) -> CalendarWeekRead:
    return summary_service.get_week_matrix(
        db,
        current_user.id,
        anchor_date=anchor_date,
        include_archived=include_archived,
    )


@router.get("/calendar/day/{record_date}/summaries", response_model=DayInspectorSummariesRead)
def get_day_summaries(
    record_date: date,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    include_entries: Annotated[bool, Query()] = False,
) -> DayInspectorSummariesRead:
    return summary_service.get_day_inspector_summaries(
        db,
        current_user.id,
        record_date,
        include_entries=include_entries,
    )


@router.put("/calendar/day/{record_date}/flags", response_model=DayFlagsRead)
def update_day_flags(
    record_date: date,
    payload: DayFlagsUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DayFlagsRead:
    return summary_service.update_day_flags(db, current_user.id, record_date, payload)


@router.post("/calendar/rebuild", response_model=RebuildResponse)
def rebuild_summaries(
    payload: RebuildRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RebuildResponse:
    return summary_service.rebuild_tracker_summaries(db, current_user.id, payload)
