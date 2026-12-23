"""Explicit model registry imported by Alembic env.py to populate Base.metadata."""

from app.models.base import Base
from app.models.daily_record import DailyRecord
from app.modules.auth.models import AuthSession, PasswordResetToken, User
from app.modules.calendar.models import (
    CalendarDayMark,
    CalendarStatusPreset,
    TrackerDailySummary,
)
from app.modules.dashboard.models import DashboardWidget
from app.modules.gamification.models import GamificationEvent
from app.modules.reflections.models import Reflection
from app.modules.scoring.models import (
    DailyScore,
    ScoringFormulaVersion,
    TrackerScoreSnapshot,
)
from app.modules.settings.models import UserSettings
from app.modules.templates.models import TrackerTemplate
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField
from app.modules.workspaces.models import TrackerCategory, Workspace

__all__ = [
    "AuthSession",
    "Base",
    "CalendarDayMark",
    "CalendarStatusPreset",
    "DailyRecord",
    "DailyScore",
    "DashboardWidget",
    "GamificationEvent",
    "PasswordResetToken",
    "Reflection",
    "ScoringFormulaVersion",
    "Tracker",
    "TrackerCategory",
    "TrackerDailySummary",
    "TrackerEntry",
    "TrackerField",
    "TrackerScoreSnapshot",
    "TrackerTemplate",
    "User",
    "UserSettings",
    "Workspace",
]
