"""Explicit model registry imported by Alembic env.py to populate Base.metadata."""

from app.models.base import Base
from app.models.daily_record import DailyRecord
from app.modules.auth.models import AuthSession, User
from app.modules.scoring.models import ScoringFormulaVersion
from app.modules.settings.models import UserSettings

__all__ = [
    "AuthSession",
    "Base",
    "DailyRecord",
    "ScoringFormulaVersion",
    "User",
    "UserSettings",
]
