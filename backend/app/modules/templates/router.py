"""FastAPI router for tracker templates."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.templates import service
from app.modules.templates.schemas import (
    InstantiateTemplateRequest,
    SaveAsTemplateRequest,
    TemplateRead,
)
from app.modules.trackers.schemas import TrackerRead

router = APIRouter(tags=["templates"])


@router.get("/templates", response_model=list[TemplateRead])
def list_templates(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    scope: Annotated[str | None, Query()] = None,
    include_archived: Annotated[bool, Query()] = False,
) -> list[TemplateRead]:
    return service.list_templates(
        db,
        current_user.id,
        scope=scope,
        include_archived=include_archived,
    )


@router.post("/templates", response_model=TemplateRead, status_code=status.HTTP_201_CREATED)
def save_as_template(
    payload: SaveAsTemplateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TemplateRead:
    return service.save_tracker_as_template(db, current_user.id, payload)


@router.post(
    "/templates/{template_id}/instantiate",
    response_model=TrackerRead,
    status_code=status.HTTP_201_CREATED,
)
def instantiate_template(
    template_id: uuid.UUID,
    payload: InstantiateTemplateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TrackerRead:
    return service.instantiate_template(db, current_user.id, template_id, payload)


@router.post("/templates/{template_id}/archive", response_model=TemplateRead)
def archive_template(
    template_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TemplateRead:
    return service.archive_template(db, current_user.id, template_id)
