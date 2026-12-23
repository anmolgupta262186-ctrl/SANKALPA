"""Authenticated HTTP API for online SQLite backup management (M6).

NOTE: Database restore is intentionally CLI-only (app.cli.restore). No HTTP
restore endpoint is exposed.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.config import Settings
from app.core.deps import get_app_settings, get_current_user, require_csrf_header
from app.modules.auth.models import User
from app.modules.backups import service
from app.modules.backups.schemas import (
    BackupCreateRequest,
    BackupCreateResponse,
    BackupListResponse,
    BackupVerifyResponse,
)

router = APIRouter(prefix="/backups", tags=["backups"])


@router.get("", response_model=BackupListResponse)
def list_backups(
    _current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> BackupListResponse:
    """List recorded SQLite backups and retention policy."""
    return service.list_backups(settings)


@router.post(
    "",
    response_model=BackupCreateResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf_header)],
)
def create_backup(
    _current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_app_settings)],
    payload: BackupCreateRequest | None = None,
) -> BackupCreateResponse:
    """Create a WAL-safe online SQLite backup snapshot."""
    prune = payload.prune if payload is not None else True
    record, pruned_count = service.create_backup(settings, prune=prune, trigger="manual")
    return BackupCreateResponse(backup=record, pruned_count=pruned_count)


@router.post(
    "/{filename}/verify",
    response_model=BackupVerifyResponse,
    dependencies=[Depends(require_csrf_header)],
)
def verify_backup(
    filename: str,
    _current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> BackupVerifyResponse:
    """Recompute SHA-256 and run read-only SQLite integrity checks."""
    return service.verify_backup(settings, filename)


@router.delete(
    "/{filename}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf_header)],
)
def delete_backup(
    filename: str,
    _current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> Response:
    """Delete a backup file and remove its manifest entry."""
    service.delete_backup(settings, filename)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
