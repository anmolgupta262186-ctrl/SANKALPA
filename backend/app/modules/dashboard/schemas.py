"""Pydantic schemas for customizable dashboard widgets (ARD-06, ARD-11)."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

WidgetType = Literal[
    "score_ring",
    "calendar_heatmap",
    "tracker_kpi",
    "tracker_quick_log",
    "workspace_summary",
    "streak_xp",
    "daily_notes",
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
