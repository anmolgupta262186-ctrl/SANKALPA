"""Pure deterministic XP curve, streak/grace rules, milestone & achievement catalog (M5)."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

EventType = Literal["daily_xp", "streak_bonus", "milestone_bonus", "achievement", "manual_adjust"]
CatalogCategory = Literal["streak_bonus", "milestone_bonus", "achievement"]

XP_DAILY_LOG = 10
XP_DAILY_VALID = 15
XP_DAILY_REFLECTION = 15
XP_WEEKLY_REFLECTION = 40
XP_MONTHLY_REFLECTION = 100
XP_PERF_MULTIPLIER = Decimal("0.75")
XP_PERF_CAP = 75


@dataclass(frozen=True)
class RewardDefinition:
    code: str
    event_type: EventType
    category: CatalogCategory
    title: str
    description: str
    xp_delta: int
    metric_key: str
    target_value: int


STREAK_BONUS_TIERS: tuple[RewardDefinition, ...] = (
    RewardDefinition(
        code="streak_bonus:3",
        event_type="streak_bonus",
        category="streak_bonus",
        title="3-Day Spark",
        description="Maintain an active standard-tracker streak for 3 days.",
        xp_delta=25,
        metric_key="streak_days",
        target_value=3,
    ),
    RewardDefinition(
        code="streak_bonus:7",
        event_type="streak_bonus",
        category="streak_bonus",
        title="7-Day Rhythm",
        description="Maintain an active streak for 7 days (exempt days bridge cleanly).",
        xp_delta=60,
        metric_key="streak_days",
        target_value=7,
    ),
    RewardDefinition(
        code="streak_bonus:14",
        event_type="streak_bonus",
        category="streak_bonus",
        title="Fortnight Focus",
        description="Maintain an active streak for 14 days.",
        xp_delta=120,
        metric_key="streak_days",
        target_value=14,
    ),
    RewardDefinition(
        code="streak_bonus:30",
        event_type="streak_bonus",
        category="streak_bonus",
        title="30-Day Habit Engine",
        description="Maintain an active streak for 30 days.",
        xp_delta=250,
        metric_key="streak_days",
        target_value=30,
    ),
    RewardDefinition(
        code="streak_bonus:60",
        event_type="streak_bonus",
        category="streak_bonus",
        title="60-Day Steady",
        description="Maintain an active streak for 60 days.",
        xp_delta=450,
        metric_key="streak_days",
        target_value=60,
    ),
    RewardDefinition(
        code="streak_bonus:100",
        event_type="streak_bonus",
        category="streak_bonus",
        title="Century Discipline",
        description="Maintain an active streak for 100 days.",
        xp_delta=750,
        metric_key="streak_days",
        target_value=100,
    ),
)

MILESTONE_DEFINITIONS: tuple[RewardDefinition, ...] = (
    RewardDefinition(
        code="ms:active_days_10",
        event_type="milestone_bonus",
        category="milestone_bonus",
        title="10 Active Days",
        description="Log standard tracker activity on 10 distinct calendar days.",
        xp_delta=50,
        metric_key="active_days",
        target_value=10,
    ),
    RewardDefinition(
        code="ms:active_days_30",
        event_type="milestone_bonus",
        category="milestone_bonus",
        title="30 Active Days",
        description="Log standard tracker activity on 30 distinct calendar days.",
        xp_delta=120,
        metric_key="active_days",
        target_value=30,
    ),
    RewardDefinition(
        code="ms:active_days_100",
        event_type="milestone_bonus",
        category="milestone_bonus",
        title="100 Active Days",
        description="Log standard tracker activity on 100 distinct calendar days.",
        xp_delta=350,
        metric_key="active_days",
        target_value=100,
    ),
    RewardDefinition(
        code="ms:valid_days_10",
        event_type="milestone_bonus",
        category="milestone_bonus",
        title="10 Valid Score Days",
        description="Reach your configured scoring coverage threshold on 10 days.",
        xp_delta=75,
        metric_key="valid_days",
        target_value=10,
    ),
    RewardDefinition(
        code="ms:valid_days_30",
        event_type="milestone_bonus",
        category="milestone_bonus",
        title="30 Valid Score Days",
        description="Reach your configured scoring coverage threshold on 30 days.",
        xp_delta=200,
        metric_key="valid_days",
        target_value=30,
    ),
    RewardDefinition(
        code="ms:reflections_10",
        event_type="milestone_bonus",
        category="milestone_bonus",
        title="10 Reflections Written",
        description="Record 10 daily, weekly, or monthly reflections.",
        xp_delta=75,
        metric_key="reflections_total",
        target_value=10,
    ),
)

ACHIEVEMENT_DEFINITIONS: tuple[RewardDefinition, ...] = (
    RewardDefinition(
        code="ach:first_step",
        event_type="achievement",
        category="achievement",
        title="First Step",
        description="Log your first standard tracker entry.",
        xp_delta=20,
        metric_key="active_days",
        target_value=1,
    ),
    RewardDefinition(
        code="ach:first_reflection",
        event_type="achievement",
        category="achievement",
        title="Self-Aware",
        description="Save your first core reflection.",
        xp_delta=20,
        metric_key="reflections_total",
        target_value=1,
    ),
    RewardDefinition(
        code="ach:first_valid_day",
        event_type="achievement",
        category="achievement",
        title="On the Board",
        description="Complete your first valid scored day.",
        xp_delta=30,
        metric_key="valid_days",
        target_value=1,
    ),
    RewardDefinition(
        code="ach:week_warrior",
        event_type="achievement",
        category="achievement",
        title="Week Warrior",
        description="Reach a 7-day active streak.",
        xp_delta=75,
        metric_key="streak_days",
        target_value=7,
    ),
    RewardDefinition(
        code="ach:month_anchor",
        event_type="achievement",
        category="achievement",
        title="Month Anchor",
        description="Reach a 30-day active streak.",
        xp_delta=200,
        metric_key="streak_days",
        target_value=30,
    ),
    RewardDefinition(
        code="ach:strong_day",
        event_type="achievement",
        category="achievement",
        title="Strong Day",
        description="Earn a valid Daily Performance Score of 70 or higher.",
        xp_delta=40,
        metric_key="best_score",
        target_value=70,
    ),
    RewardDefinition(
        code="ach:elite_day",
        event_type="achievement",
        category="achievement",
        title="Elite Day",
        description="Earn a valid Daily Performance Score of 85 or higher.",
        xp_delta=75,
        metric_key="best_score",
        target_value=85,
    ),
    RewardDefinition(
        code="ach:reflective_week",
        event_type="achievement",
        category="achievement",
        title="Weekly Reviewer",
        description="Complete your first weekly reflection.",
        xp_delta=50,
        metric_key="weekly_reflections",
        target_value=1,
    ),
    RewardDefinition(
        code="ach:monthly_strategist",
        event_type="achievement",
        category="achievement",
        title="Monthly Strategist",
        description="Complete your first monthly reflection.",
        xp_delta=100,
        metric_key="monthly_reflections",
        target_value=1,
    ),
    RewardDefinition(
        code="ach:honesty_streak_5",
        event_type="achievement",
        category="achievement",
        title="Honest Mirror",
        description="Complete honesty checks on 5 reflections.",
        xp_delta=60,
        metric_key="honesty_checks",
        target_value=5,
    ),
)

ALL_CATALOG_DEFINITIONS: tuple[RewardDefinition, ...] = (
    ACHIEVEMENT_DEFINITIONS + MILESTONE_DEFINITIONS + STREAK_BONUS_TIERS
)
CATALOG_BY_CODE: dict[str, RewardDefinition] = {d.code: d for d in ALL_CATALOG_DEFINITIONS}


def xp_for_level(level: int) -> int:
    """XP required to advance from level L to L + 1: round(100 * L^1.5) (SCORING.md §2.6)."""
    if level < 1:
        level = 1
    raw = Decimal(100) * (Decimal(level) ** Decimal("1.5"))
    return int(raw.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def compute_perf_xp(total_score: Decimal | None) -> int:
    """Return bounded daily performance bonus XP: round(total_score * 0.75), clamped 0..75."""
    if total_score is None or total_score <= Decimal("0"):
        return 0
    raw = int((total_score * XP_PERF_MULTIPLIER).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return max(0, min(XP_PERF_CAP, raw))


@dataclass(frozen=True)
class LevelProgress:
    level: int
    total_xp: int
    current_level_xp: int
    xp_for_next_level: int
    progress_pct: Decimal


def compute_level_progress(total_xp: int) -> LevelProgress:
    xp = max(0, total_xp)
    level = 1
    remaining = xp
    while True:
        needed = xp_for_level(level)
        if remaining < needed:
            pct = (
                (Decimal(remaining) / Decimal(needed)) * Decimal("100")
                if needed > 0
                else Decimal("0")
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return LevelProgress(
                level=level,
                total_xp=xp,
                current_level_xp=remaining,
                xp_for_next_level=needed,
                progress_pct=pct,
            )
        remaining -= needed
        level += 1


@dataclass(frozen=True)
class StreakMetrics:
    current_streak_days: int
    longest_streak_days: int
    grace_tokens_available: int
    grace_days_used_last_7d: int


def compute_streak_metrics(
    today: date,
    active_dates: set[date],
    exempt_dates: set[date],
) -> StreakMetrics:
    """Non-punishing streak calculator.

    - Exempt days (rest/sick/travel) bridge without breaking and do not consume grace tokens.
    - 1 grace token per rolling 7-day window bridges a single unlogged non-exempt day.
    - 2+ unlogged non-exempt days inside a rolling 7-day window break the streak.
    - Today being unlogged does not break an active streak ending yesterday.
    """
    if not active_dates:
        return StreakMetrics(
            current_streak_days=0,
            longest_streak_days=0,
            grace_tokens_available=1,
            grace_days_used_last_7d=0,
        )

    first_day = min(active_dates)
    last_day = max(max(active_dates), today)

    # Longest streak walking forward across active window with rolling 7d grace queue
    longest = 0
    running = 0
    grace_used_dates: list[date] = []
    cur = first_day
    while cur <= last_day:
        if cur in active_dates:
            running += 1
            if running > longest:
                longest = running
        elif cur in exempt_dates:
            # Exempt day preserves streak without consuming a grace token
            pass
        elif cur < today:
            # Prune grace usages older than 6 days relative to cur (rolling 7-day window)
            window_cutoff = cur - timedelta(days=6)
            recent_grace = [g for g in grace_used_dates if g >= window_cutoff]
            if running > 0 and len(recent_grace) == 0:
                grace_used_dates = [*recent_grace, cur]
                # Bridges without incrementing running count
            else:
                running = 0
                grace_used_dates = []
        cur += timedelta(days=1)

    # Current streak ending at today (or yesterday if today is not yet logged)
    cursor = today
    if cursor not in active_dates:
        cursor = today - timedelta(days=1)
    current = 0
    backward_grace_dates: list[date] = []
    while cursor >= first_day:
        if cursor in active_dates:
            current += 1
            cursor -= timedelta(days=1)
        elif cursor in exempt_dates:
            cursor -= timedelta(days=1)
        else:
            # Check if a single unlogged day can be bridged by the rolling 7-day grace token
            next_older = cursor - timedelta(days=1)
            conflict = any(abs((g - cursor).days) <= 6 for g in backward_grace_dates)
            if not conflict and (next_older in active_dates or next_older in exempt_dates):
                backward_grace_dates.append(cursor)
                cursor -= timedelta(days=1)
            else:
                break

    grace_last_7d = sum(1 for g in backward_grace_dates if (today - g).days <= 6)
    return StreakMetrics(
        current_streak_days=current,
        longest_streak_days=max(longest, current),
        grace_tokens_available=1 if grace_last_7d == 0 else 0,
        grace_days_used_last_7d=grace_last_7d,
    )
