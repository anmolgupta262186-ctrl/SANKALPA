from typing import cast

from fastapi import status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.modules.auth.models import User
from app.modules.settings import repository
from app.modules.settings.models import UserSettings
from app.modules.settings.schemas import (
    MissingPolicy,
    ScoringTargets,
    SettingsRead,
    SettingsUpdate,
)


def _to_read_dto(user: User, row: UserSettings) -> SettingsRead:
    targets = ScoringTargets.model_validate(row.targets_json)
    return SettingsRead(
        user_id=row.user_id,
        display_name=user.display_name,
        email=user.email,
        timezone=row.timezone,
        currency=row.currency,
        week_start_day=row.week_start_day,
        targets_json=targets,
        active_formula_version=row.active_formula_version,
        scoring_missing_policy=cast(MissingPolicy, row.scoring_missing_policy),
        scoring_min_coverage_pct=row.scoring_min_coverage_pct,
        gamification_enabled=row.gamification_enabled,
        hide_private_mode=row.hide_private_mode,
        vault_enabled=row.vault_enabled,
        vault_autolock_seconds=row.vault_autolock_seconds,
        vault_include_restraint_signal=row.vault_include_restraint_signal,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def get_settings(db: Session, user: User) -> SettingsRead:
    row = repository.get_by_user_id(db, user.id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="SETTINGS_NOT_FOUND",
            message="User settings were not initialized.",
        )
    return _to_read_dto(user, row)


def update_settings(db: Session, user: User, payload: SettingsUpdate) -> SettingsRead:
    row = repository.get_by_user_id(db, user.id)
    if row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="SETTINGS_NOT_FOUND",
            message="User settings were not initialized.",
        )
    if row.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Settings were updated elsewhere. Reload and try again.",
            details={"expected_version": row.version, "received_version": payload.version},
        )

    now = utc_now()
    if payload.display_name is not None:
        user.display_name = payload.display_name
        user.updated_at_utc = now
    if payload.timezone is not None:
        row.timezone = payload.timezone
    if payload.currency is not None:
        row.currency = payload.currency
    if payload.week_start_day is not None:
        row.week_start_day = payload.week_start_day
    if payload.targets_json is not None:
        row.targets_json = payload.targets_json.model_dump(mode="json")
    if payload.active_formula_version is not None:
        from app.modules.scoring.service import get_accessible_formula_or_none

        formula = get_accessible_formula_or_none(db, user.id, payload.active_formula_version)
        if formula is None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="INVALID_FORMULA_VERSION",
                message=f"Formula version '{payload.active_formula_version}' not found.",
            )
        row.active_formula_version = formula.version
    if payload.scoring_missing_policy is not None:
        row.scoring_missing_policy = payload.scoring_missing_policy
    if payload.scoring_min_coverage_pct is not None:
        row.scoring_min_coverage_pct = payload.scoring_min_coverage_pct
    if payload.gamification_enabled is not None:
        row.gamification_enabled = payload.gamification_enabled
    if payload.hide_private_mode is not None:
        row.hide_private_mode = payload.hide_private_mode
    if payload.vault_autolock_seconds is not None:
        row.vault_autolock_seconds = payload.vault_autolock_seconds
    if payload.vault_include_restraint_signal is not None:
        row.vault_include_restraint_signal = payload.vault_include_restraint_signal

    row.version += 1
    row.updated_at_utc = now
    db.commit()
    db.refresh(row)
    db.refresh(user)
    return _to_read_dto(user, row)
