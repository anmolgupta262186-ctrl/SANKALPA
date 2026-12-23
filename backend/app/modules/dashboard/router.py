"""FastAPI router for dashboard widgets and batched today summary."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.dashboard import service
from app.modules.dashboard.schemas import (
    DashboardTodayRead,
    WidgetCreate,
    WidgetRead,
    WidgetUpdate,
)
from app.modules.workspaces.schemas import ReorderRequest

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/today", response_model=DashboardTodayRead)
def get_dashboard_today(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DashboardTodayRead:
    return service.get_dashboard_today(db, current_user.id)


@router.get("/dashboard/widgets", response_model=list[WidgetRead])
def list_widgets(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WidgetRead]:
    return service.list_widgets(db, current_user.id)


@router.post("/dashboard/widgets", response_model=WidgetRead, status_code=status.HTTP_201_CREATED)
def create_widget(
    payload: WidgetCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WidgetRead:
    return service.create_widget(db, current_user.id, payload)


@router.put("/dashboard/widgets/reorder", response_model=list[WidgetRead])
def reorder_widgets(
    payload: ReorderRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WidgetRead]:
    return service.reorder_widgets(db, current_user.id, payload)


@router.post("/dashboard/widgets/reset", response_model=list[WidgetRead])
def reset_widgets(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WidgetRead]:
    return service.reset_widgets(db, current_user.id)


@router.patch("/dashboard/widgets/{widget_id}", response_model=WidgetRead)
def update_widget(
    widget_id: uuid.UUID,
    payload: WidgetUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WidgetRead:
    return service.update_widget(db, current_user.id, widget_id, payload)


@router.delete("/dashboard/widgets/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_widget(
    widget_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    service.delete_widget(db, current_user.id, widget_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
