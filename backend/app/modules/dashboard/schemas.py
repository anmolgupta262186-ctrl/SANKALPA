"""Pydantic schemas for customizable dashboard widgets (ARD-06, ARD-11)."""

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.calendar.schemas import CalendarHeatmapDay, DayFlagsRead, DayMarkRead
from app.modules.gamification.schemas import GamificationDashboardSummary
from app.modules.reflections.schemas import ReflectionSummaryRead
from app.modules.scoring.schemas import DailyScoreRead

WidgetType = Literal[
    "score_ring",
    "calendar_heatmap",
    "tracker_kpi",
    "tracker_quick_log",
    "workspace_summary",
    "streak_xp",
    "daily_notes",
    "analytics_trend",
]
WidgetSize = Literal["sm", "md", "lg"]


class WidgetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    widget_type: WidgetType
    title_override: str | None = Field(default=None, max_length=80)
    config_json: dict[str, Any] = Field(default_factory=dict)
    is_pinned: bool = False
    size: WidgetSize = "md"
    sort_order: int = Field(default=0, ge=0, le=1000)


class WidgetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    title_override: str | None = Field(default=None, max_length=80)
    config_json: dict[str, Any] | None = None
    is_pinned: bool | None = None
    size: WidgetSize | None = None
    sort_order: int | None = Field(default=None, ge=0, le=1000)


class WidgetRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    widget_type: WidgetType
    title_override: str | None
    config_json: dict[str, Any]
    is_pinned: bool
    size: WidgetSize
    sort_order: int
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int


class DashboardTodaySummary(BaseModel):
    total_standard_trackers: int = 0
    scheduled_today: int = 0
    logged_today: int = 0
    complete_today: int = 0
    partial_today: int = 0
    missed_today: int = 0
    unlogged_today: int = 0
    total_entries_today: int = 0
    overall_mark: DayMarkRead | None = None
    flags: DayFlagsRead | None = None


class DashboardTrackerSnapshot(BaseModel):
    tracker_id: uuid.UUID
    tracker_name: str
    tracker_icon: str
    tracker_color_token: str
    tracking_mode: str
    entry_mode: str
    primary_unit: str | None = None
    today_status_kind: str
    today_status_label: str
    today_status_source: str
    today_status_color_token: str
    today_entry_count: int = 0
    today_aggregated_value: str | None = None
    today_rating: str | None = None
    today_rating_scale_max: str | None = None
    logged_days_7d: int = 0
    complete_days_7d: int = 0
    logged_days_30d: int = 0
    complete_days_30d: int = 0
    current_streak_days: int = 0


class DashboardWorkspaceSnapshot(BaseModel):
    workspace_id: uuid.UUID
    slug: str
    name: str
    color_token: str
    icon: str
    tracker_count: int = 0
    scheduled_today: int = 0
    logged_today: int = 0
    entries_last_7d: int = 0


class DashboardStreakSummary(BaseModel):
    current_active_streak_days: int = 0
    active_days_last_30d: int = 0
    total_entries_last_30d: int = 0


class DashboardRecentNote(BaseModel):
    record_date: date
    status_label: str
    status_kind: str
    color_token: str
    notes: str


class DashboardTrendPoint(BaseModel):
    record_date: date
    total_score: str | None = None
    coverage_pct: str | None = None
    is_valid_day: bool = False
    logged_count: int = 0
    scheduled_count: int = 0
    is_exempt: bool = False


class DashboardTodayRead(BaseModel):
    today: date
    timezone: str
    week_start_day: int
    widgets: list[WidgetRead]
    today_summary: DashboardTodaySummary
    tracker_snapshots: dict[str, DashboardTrackerSnapshot]
    workspace_snapshots: dict[str, DashboardWorkspaceSnapshot]
    overall_streak: DashboardStreakSummary
    recent_heatmap: list[CalendarHeatmapDay]
    tracker_heatmaps: dict[str, list[CalendarHeatmapDay]]
    recent_notes: list[DashboardRecentNote]
    today_score: DailyScoreRead | None = None
    today_reflection: ReflectionSummaryRead | None = None
    gamification: GamificationDashboardSummary | None = None
    analytics_trend_30d: list[DashboardTrendPoint] = Field(default_factory=list)
