"""FastAPI router for workspaces and categories (ARD-03, ARD-14)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.workspaces import service
from app.modules.workspaces.schemas import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
    ReorderRequest,
    WorkspaceCreate,
    WorkspaceRead,
    WorkspaceUpdate,
)

router = APIRouter(tags=["workspaces"])


@router.get("/workspaces", response_model=list[WorkspaceRead])
def list_workspaces(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    include_archived: Annotated[bool, Query()] = False,
) -> list[WorkspaceRead]:
    return service.list_workspaces(db, current_user.id, include_archived=include_archived)


@router.post("/workspaces", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceRead:
    return service.create_workspace(db, current_user.id, payload)


@router.put("/workspaces/reorder", response_model=list[WorkspaceRead])
def reorder_workspaces(
    payload: ReorderRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WorkspaceRead]:
    return service.reorder_workspaces(db, current_user.id, payload)


@router.get("/workspaces/{workspace_id}", response_model=WorkspaceRead)
def get_workspace(
    workspace_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceRead:
    return service.get_workspace(db, current_user.id, workspace_id)


@router.patch("/workspaces/{workspace_id}", response_model=WorkspaceRead)
def update_workspace(
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceRead:
    return service.update_workspace(db, current_user.id, workspace_id, payload)


@router.delete("/workspaces/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    service.delete_workspace(db, current_user.id, workspace_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/workspaces/{workspace_id}/archive", response_model=WorkspaceRead)
def archive_workspace(
    workspace_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceRead:
    return service.set_workspace_archived(db, current_user.id, workspace_id, archived=True)


@router.post("/workspaces/{workspace_id}/restore", response_model=WorkspaceRead)
def restore_workspace(
    workspace_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceRead:
    return service.set_workspace_archived(db, current_user.id, workspace_id, archived=False)


@router.get("/workspaces/{workspace_id}/categories", response_model=list[CategoryRead])
def list_categories(
    workspace_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    include_archived: Annotated[bool, Query()] = False,
) -> list[CategoryRead]:
    return service.list_categories(
        db,
        current_user.id,
        workspace_id,
        include_archived=include_archived,
    )


@router.post(
    "/workspaces/{workspace_id}/categories",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    workspace_id: uuid.UUID,
    payload: CategoryCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CategoryRead:
    return service.create_category(db, current_user.id, workspace_id, payload)


@router.patch("/categories/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CategoryRead:
    return service.update_category(db, current_user.id, category_id, payload)


@router.post("/categories/{category_id}/archive", response_model=CategoryRead)
def archive_category(
    category_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CategoryRead:
    return service.set_category_archived(db, current_user.id, category_id, archived=True)


@router.post("/categories/{category_id}/restore", response_model=CategoryRead)
def restore_category(
    category_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CategoryRead:
    return service.set_category_archived(db, current_user.id, category_id, archived=False)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    service.delete_category(db, current_user.id, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
