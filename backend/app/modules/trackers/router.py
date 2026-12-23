"""FastAPI router for trackers, fields, entries, rating preview, and aggregations."""

import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.trackers import service
from app.modules.trackers.schemas import (
    PaginatedEntriesRead,
    RatingPreviewRequest,
    RatingPreviewResponse,
    TrackerCreate,
    TrackerEntryCreate,
    TrackerEntryRead,
    TrackerEntryUpdate,
    TrackerFieldCreate,
    TrackerFieldRead,
    TrackerFieldUpdate,
    TrackerRead,
    TrackerUpdate,
)
from app.modules.workspaces.schemas import ReorderRequest

router = APIRouter(tags=["trackers"])


@router.post("/trackers/rating-preview", response_model=RatingPreviewResponse)
def preview_rating(
    payload: RatingPreviewRequest,
    _current_user: Annotated[User, Depends(get_current_user)],
) -> RatingPreviewResponse:
    return service.preview_rating(payload)


@router.get("/trackers", response_model=list[TrackerRead])
def list_trackers(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    workspace_id: Annotated[uuid.UUID | None, Query()] = None,
    include_archived: Annotated[bool, Query()] = False,
    include_private: Annotated[bool, Query()] = False,
    visibility: Annotated[str | None, Query()] = None,
) -> list[TrackerRead]:
    return service.list_trackers(
        db,
        current_user.id,
        workspace_id=workspace_id,
        include_archived=include_archived,
        include_private=include_private,
        visibility=visibility,
    )


@router.post("/trackers", response_model=TrackerRead, status_code=status.HTTP_201_CREATED)
def create_tracker(
    payload: TrackerCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerRead:
    return service.create_tracker(db, current_user.id, payload)


@router.get("/trackers/{tracker_id}", response_model=TrackerRead)
def get_tracker(
    tracker_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerRead:
    return service.get_tracker(db, current_user.id, tracker_id)


@router.patch("/trackers/{tracker_id}", response_model=TrackerRead)
def update_tracker(
    tracker_id: uuid.UUID,
    payload: TrackerUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerRead:
    return service.update_tracker(db, current_user.id, tracker_id, payload)


@router.delete("/trackers/{tracker_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tracker(
    tracker_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    service.delete_tracker_permanently(db, current_user.id, tracker_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/trackers/{tracker_id}/archive", response_model=TrackerRead)
def archive_tracker(
    tracker_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerRead:
    return service.set_tracker_archived(db, current_user.id, tracker_id, archived=True)


@router.post("/trackers/{tracker_id}/restore", response_model=TrackerRead)
def restore_tracker(
    tracker_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerRead:
    return service.set_tracker_archived(db, current_user.id, tracker_id, archived=False)


@router.post(
    "/trackers/{tracker_id}/fields",
    response_model=TrackerFieldRead,
    status_code=status.HTTP_201_CREATED,
)
def add_field(
    tracker_id: uuid.UUID,
    payload: TrackerFieldCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerFieldRead:
    return service.add_field(db, current_user.id, tracker_id, payload)


@router.put("/trackers/{tracker_id}/fields/reorder", response_model=list[TrackerFieldRead])
def reorder_fields(
    tracker_id: uuid.UUID,
    payload: ReorderRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[TrackerFieldRead]:
    return service.reorder_fields(db, current_user.id, tracker_id, payload)


@router.patch("/trackers/{tracker_id}/fields/{field_id}", response_model=TrackerFieldRead)
def update_field(
    tracker_id: uuid.UUID,
    field_id: uuid.UUID,
    payload: TrackerFieldUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerFieldRead:
    return service.update_field(db, current_user.id, tracker_id, field_id, payload)


@router.post("/trackers/{tracker_id}/fields/{field_id}/archive", response_model=TrackerFieldRead)
def archive_field(
    tracker_id: uuid.UUID,
    field_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerFieldRead:
    return service.archive_field(db, current_user.id, tracker_id, field_id)


@router.get("/trackers/{tracker_id}/entries", response_model=PaginatedEntriesRead)
def list_entries(
    tracker_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    from_date: Annotated[date | None, Query(alias="from")] = None,
    to_date: Annotated[date | None, Query(alias="to")] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    cursor: Annotated[str | None, Query()] = None,
) -> PaginatedEntriesRead:
    return service.list_entries(
        db,
        current_user.id,
        tracker_id,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        cursor=cursor,
    )


@router.post("/trackers/{tracker_id}/entries", response_model=TrackerEntryRead)
def create_entry(
    tracker_id: uuid.UUID,
    payload: TrackerEntryCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> JSONResponse:
    entry, created_new = service.create_entry(db, current_user.id, tracker_id, payload)
    code = status.HTTP_201_CREATED if created_new else status.HTTP_200_OK
    return JSONResponse(status_code=code, content=entry.model_dump(mode="json"))


@router.patch("/entries/{entry_id}", response_model=TrackerEntryRead)
def update_entry(
    entry_id: uuid.UUID,
    payload: TrackerEntryUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerEntryRead:
    return service.update_entry(db, current_user.id, entry_id, payload)


@router.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(
    entry_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    service.delete_entry(db, current_user.id, entry_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/trackers/{tracker_id}/aggregations")
def get_aggregations(
    tracker_id: uuid.UUID,
    from_date: Annotated[date, Query(alias="from")],
    to_date: Annotated[date, Query(alias="to")],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    period: Annotated[str, Query()] = "daily",
    fields: Annotated[str | None, Query()] = None,
    aggregation: Annotated[str | None, Query()] = None,
    group_by_field_key: Annotated[str | None, Query()] = None,
) -> dict[str, Any]:
    return service.get_tracker_aggregations(
        db,
        current_user.id,
        tracker_id,
        period=period,
        from_date=from_date,
        to_date=to_date,
        fields_param=fields,
        aggregation=aggregation,
        group_by_field_key=group_by_field_key,
    )
