"""FastAPI router for Core System daily/weekly/monthly reflections."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.reflections import service
from app.modules.reflections.schemas import (
    PeriodType,
    ReflectionLookupRead,
    ReflectionRead,
    ReflectionUpsert,
)

router = APIRouter(prefix="/reflections", tags=["reflections"])


@router.get("", response_model=list[ReflectionRead])
def list_reflections(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    period_type: Annotated[PeriodType | None, Query()] = None,
    from_key: Annotated[str | None, Query()] = None,
    to_key: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ReflectionRead]:
    return service.list_reflections(
        db,
        current_user.id,
        period_type=period_type,
        from_key=from_key,
        to_key=to_key,
        limit=limit,
        offset=offset,
    )


@router.get("/search", response_model=list[ReflectionRead])
def search_reflections(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str, Query(max_length=200)] = "",
    period_type: Annotated[PeriodType | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> list[ReflectionRead]:
    return service.search_reflections(
        db,
        current_user.id,
        q,
        period_type=period_type,
        limit=limit,
    )


@router.get("/{period_type}/{period_key}", response_model=ReflectionLookupRead)
def get_reflection(
    period_type: PeriodType,
    period_key: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReflectionLookupRead:
    return service.get_reflection_lookup(db, current_user.id, period_type, period_key)


@router.put("/{period_type}/{period_key}", response_model=ReflectionRead)
def upsert_reflection(
    period_type: PeriodType,
    period_key: str,
    payload: ReflectionUpsert,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReflectionRead:
    return service.upsert_reflection(db, current_user.id, period_type, period_key, payload)


@router.delete("/{period_type}/{period_key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reflection(
    period_type: PeriodType,
    period_key: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    service.delete_reflection(db, current_user.id, period_type, period_key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
