"""Pydantic schemas for Core System reflections (ARD-04, DATABASE.md §3.3 #18)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PeriodType = Literal["daily", "weekly", "monthly"]


class MissedTargetItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tracker_id: uuid.UUID | None = None
    tracker_label: str | None = Field(default=None, min_length=1, max_length=100)
    reason_code: str = Field(..., min_length=1, max_length=40)
    note: str | None = Field(default=None, max_length=500)


class ReflectionUpsert(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int | None = Field(default=None, ge=1)
    mood_rating: int | None = Field(default=None, ge=1, le=5)
    energy_rating: int | None = Field(default=None, ge=1, le=5)
    wins_text: str | None = Field(default=None, max_length=4000)
    friction_text: str | None = Field(default=None, max_length=4000)
    next_focus_text: str | None = Field(default=None, max_length=4000)
    missed_targets_json: list[MissedTargetItem] | None = Field(default=None, max_length=20)
    freeform_markdown: str | None = Field(default=None, max_length=16000)
    honesty_check_completed: bool = False


class ReflectionRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    period_type: PeriodType
    period_key: str
    mood_rating: int | None = None
    energy_rating: int | None = None
    wins_text: str | None = None
    friction_text: str | None = None
    next_focus_text: str | None = None
    missed_targets_json: list[MissedTargetItem] | None = None
    freeform_markdown: str | None = None
    honesty_check_completed: bool
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int


class ReflectionLookupRead(BaseModel):
    exists: bool
    period_type: PeriodType
    period_key: str
    reflection: ReflectionRead | None = None


class ReflectionSummaryRead(BaseModel):
    period_key: str
    exists: bool
    mood_rating: int | None = None
    energy_rating: int | None = None
    honesty_check_completed: bool = False
    has_wins: bool = False
    has_friction: bool = False
    updated_at_utc: datetime | None = None
