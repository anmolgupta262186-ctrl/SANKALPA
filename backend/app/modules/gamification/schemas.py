"""Pydantic schemas for decoupled Gamification APIs (M5)."""

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel

EventTypeLiteral = Literal[
    "daily_xp",
    "streak_bonus",
    "milestone_bonus",
    "achievement",
    "manual_adjust",
]
CatalogCategoryLiteral = Literal["streak_bonus", "milestone_bonus", "achievement"]


class GamificationEventRead(BaseModel):
    id: uuid.UUID
    record_date: date
    event_type: EventTypeLiteral
    code: str
    title: str | None = None
    xp_delta: int
    metadata_json: dict[str, Any] | None = None
    created_at_utc: datetime


class GamificationHistoryRead(BaseModel):
    total_count: int
    limit: int
    offset: int
    items: list[GamificationEventRead]


class AchievementItemRead(BaseModel):
    code: str
    category: CatalogCategoryLiteral
    title: str
    description: str
    xp_reward: int
    unlocked: bool
    unlocked_at_date: date | None = None
    unlocked_at_utc: datetime | None = None
    progress_current: int
    progress_target: int
    progress_pct: str


class AchievementsCatalogRead(BaseModel):
    unlocked_count: int
    total_count: int
    items: list[AchievementItemRead]


class DailyXpPoint(BaseModel):
    record_date: date
    xp: int


class GamificationProfileRead(BaseModel):
    gamification_enabled: bool
    total_xp: int
    level: int
    current_level_xp: int
    xp_for_next_level: int
    progress_pct: str
    current_streak_days: int
    longest_streak_days: int
    grace_tokens_available: int
    grace_days_used_last_7d: int
    active_days_total: int
    valid_score_days_total: int
    reflections_total: int
    unlocked_achievements: int
    total_achievements: int
    daily_xp_30d: list[DailyXpPoint]
    recent_events: list[GamificationEventRead]


class GamificationSyncResponse(BaseModel):
    gamification_enabled: bool
    newly_granted_count: int
    newly_granted_xp: int
    newly_granted_codes: list[str]
    profile: GamificationProfileRead


class GamificationDashboardSummary(BaseModel):
    gamification_enabled: bool
    level: int
    total_xp: int
    current_level_xp: int
    xp_for_next_level: int
    progress_pct: str
    unlocked_achievements: int
    total_achievements: int
    grace_tokens_available: int
    longest_streak_days: int
