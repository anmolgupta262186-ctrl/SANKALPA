import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db
from app.core.errors import AppError

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    db: str
    sqlite_journal_mode: str | None
    sqlite_foreign_keys: bool | None
    schema_revision: str | None
    app_version: str


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request, db: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    """Verify API liveness, DB connectivity, SQLite pragmas, and schema revision."""
    settings: Settings = request.app.state.settings
    try:
        db.execute(text("SELECT 1"))
        dialect_name = db.bind.dialect.name if db.bind is not None else ""
        journal_mode: str | None = None
        foreign_keys: bool | None = None
        if dialect_name == "sqlite":
            jm_val = db.execute(text("PRAGMA journal_mode;")).scalar()
            fk_val = db.execute(text("PRAGMA foreign_keys;")).scalar()
            journal_mode = str(jm_val).lower() if jm_val is not None else None
            foreign_keys = bool(fk_val)

        schema_revision: str | None = None
        if dialect_name == "sqlite":
            has_alembic = db.execute(
                text("SELECT 1 FROM sqlite_master WHERE type='table' AND name='alembic_version'")
            ).scalar()
            if has_alembic:
                rev = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar()
                schema_revision = str(rev) if rev is not None else None
        else:
            try:
                rev = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar()
                schema_revision = str(rev) if rev is not None else None
            except Exception:
                schema_revision = None
    except Exception as exc:
        logger.exception("Health check database failure", exc_info=exc)
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="DATABASE_UNAVAILABLE",
            message="Database health check failed.",
        ) from exc

    return HealthResponse(
        status="ok",
        db="ok",
        sqlite_journal_mode=journal_mode,
        sqlite_foreign_keys=foreign_keys,
        schema_revision=schema_revision,
        app_version=settings.app_version,
    )
