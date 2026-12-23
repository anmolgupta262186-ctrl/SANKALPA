"""FastAPI router for Scoring v2.0.0, formula versions, recalculation & breakdown APIs."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.scoring import service
from app.modules.scoring.schemas import (
    DailyScoreRead,
    FormulaVersionCreate,
    FormulaVersionRead,
    RecalculateRequest,
    RecalculateResponse,
    ValidateScoringRuleRequest,
    ValidateScoringRuleResponse,
)

router = APIRouter(prefix="/scoring", tags=["scoring"])


@router.get("/formulas", response_model=list[FormulaVersionRead])
def list_formulas(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[FormulaVersionRead]:
    return service.list_formulas(db, current_user.id)


@router.post(
    "/formulas",
    response_model=FormulaVersionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_formula(
    payload: FormulaVersionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FormulaVersionRead:
    return service.create_formula_version(db, current_user.id, payload)


@router.post("/formulas/{version}/activate", response_model=FormulaVersionRead)
def activate_formula(
    version: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FormulaVersionRead:
    return service.activate_formula_version(db, current_user.id, version)


@router.get("/daily/{record_date}", response_model=DailyScoreRead)
def get_daily_score(
    record_date: date,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DailyScoreRead:
    return service.get_daily_score(db, current_user.id, record_date)


@router.get("/daily/{record_date}/history", response_model=list[DailyScoreRead])
def get_daily_score_history(
    record_date: date,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[DailyScoreRead]:
    return service.get_daily_score_history(db, current_user.id, record_date)


@router.get("/range", response_model=list[DailyScoreRead])
def get_scores_in_range(
    from_date: Annotated[date, Query(alias="from")],
    to_date: Annotated[date, Query(alias="to")],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[DailyScoreRead]:
    return service.get_scores_in_range(db, current_user.id, from_date, to_date)


@router.post("/recalculate", response_model=RecalculateResponse)
def recalculate_scores(
    payload: RecalculateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RecalculateResponse:
    return service.recalculate_range(db, current_user.id, payload)


@router.post("/validate-rule", response_model=ValidateScoringRuleResponse)
def validate_rule(
    payload: ValidateScoringRuleRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ValidateScoringRuleResponse:
    return service.validate_rule_preview(db, current_user.id, payload)
