"""Pure deterministic Decimal analytics & Pearson correlation engine (zero DB/HTTP imports)."""

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import Literal

MIN_CORRELATION_SAMPLES = 14
MAX_DAILY_RANGE_DAYS = 400
MAX_AGGREGATED_RANGE_DAYS = 1826

CAUSATION_DISCLAIMER = "Correlation measures linear association only and does not imply causation."

_TWO_DP = Decimal("0.01")
_FOUR_DP = Decimal("0.0001")
_ZERO = Decimal("0")
_ONE = Decimal("1")
_NEG_ONE = Decimal("-1")
_HUNDRED = Decimal("100")

Granularity = Literal["daily", "weekly", "monthly", "yearly"]
CorrelationStatus = Literal["computed", "insufficient_data", "zero_variance"]
CorrelationStrength = Literal["strong", "moderate", "weak", "negligible", "none", "insufficient"]
CorrelationDirection = Literal["positive", "negative", "none"]
ComparisonDirection = Literal["up", "down", "flat", "unavailable"]


def q2(value: Decimal) -> Decimal:
    return value.quantize(_TWO_DP, rounding=ROUND_HALF_UP)


def q4(value: Decimal) -> Decimal:
    return value.quantize(_FOUR_DP, rounding=ROUND_HALF_UP)


def fmt_dec(value: Decimal | None, places: int = 2) -> str | None:
    if value is None:
        return None
    if places == 4:
        return f"{q4(value):.4f}"
    return f"{q2(value):.2f}"


def pct(numerator: int | Decimal, denominator: int | Decimal) -> Decimal | None:
    num = Decimal(numerator)
    den = Decimal(denominator)
    if den <= _ZERO:
        return None
    return q2((num / den) * _HUNDRED)


def decimal_mean(values: Sequence[Decimal]) -> Decimal | None:
    if not values:
        return None
    with localcontext() as ctx:
        ctx.prec = 28
        return q2(sum(values, _ZERO) / Decimal(len(values)))


def decimal_stddev(values: Sequence[Decimal], *, sample: bool = False) -> Decimal | None:
    """Compute exact Decimal population (or sample) stddev. Requires >=2 values for sample."""
    n = len(values)
    if n < 2:
        return None
    denom = Decimal(n - 1 if sample else n)
    with localcontext() as ctx:
        ctx.prec = 28
        mean = sum(values, _ZERO) / Decimal(n)
        var = sum(((v - mean) * (v - mean) for v in values), _ZERO) / denom
        if var <= _ZERO:
            return q2(_ZERO)
        return q2(var.sqrt())


def week_bucket_start(d: date, week_start_day: int) -> date:
    """Return start date of the week containing d, honoring week_start_day (0=Sun..6=Sat).

    Note: Python date.weekday() uses 0=Mon..6=Sun. UserSettings week_start_day uses
    0=Sun, 1=Mon, ..., 6=Sat.
    """
    py_start = (week_start_day - 1) % 7
    delta = (d.weekday() - py_start) % 7
    return d - timedelta(days=delta)


def bucket_key_and_range(
    d: date,
    granularity: Granularity,
    week_start_day: int,
) -> tuple[str, date, date]:
    if granularity == "daily":
        return d.isoformat(), d, d
    if granularity == "weekly":
        start = week_bucket_start(d, week_start_day)
        return start.isoformat(), start, start + timedelta(days=6)
    if granularity == "monthly":
        start = date(d.year, d.month, 1)
        if d.month == 12:
            end = date(d.year, 12, 31)
        else:
            end = date(d.year, d.month + 1, 1) - timedelta(days=1)
        return f"{d.year:04d}-{d.month:02d}", start, end
    # yearly
    return f"{d.year:04d}", date(d.year, 1, 1), date(d.year, 12, 31)


def iter_dates(from_date: date, to_date: date) -> Iterable[date]:
    cur = from_date
    while cur <= to_date:
        yield cur
        cur += timedelta(days=1)


@dataclass(frozen=True)
class DayStateCounts:
    total_days: int
    logged_days: int
    complete_days: int
    partial_days: int
    missed_days: int
    exempt_days: int
    unlogged_days: int
    not_scheduled_days: int
    valid_score_days: int
    insufficient_coverage_days: int


@dataclass(frozen=True)
class MetricRollup:
    has_data: bool
    is_explicit_zero: bool
    value: Decimal | None
    aggregation_mode: str
    unit: str | None
    count: int


def rollup_numeric_values(
    values: Sequence[Decimal],
    aggregation_mode: str,
    unit: str | None,
) -> MetricRollup:
    """Roll up typed daily metric values respecting unit, mode, and explicit-zero vs missing."""
    if not values:
        return MetricRollup(
            has_data=False,
            is_explicit_zero=False,
            value=None,
            aggregation_mode=aggregation_mode,
            unit=unit,
            count=0,
        )
    with localcontext() as ctx:
        ctx.prec = 28
        mode = aggregation_mode.lower()
        if mode == "sum":
            agg = q2(sum(values, _ZERO))
        elif mode == "avg":
            agg = q2(sum(values, _ZERO) / Decimal(len(values)))
        elif mode == "min":
            agg = q2(min(values))
        elif mode == "max":
            agg = q2(max(values))
        elif mode == "count":
            agg = q2(Decimal(len(values)))
        else:  # latest
            agg = q2(values[-1])
    return MetricRollup(
        has_data=True,
        is_explicit_zero=(agg == _ZERO),
        value=agg,
        aggregation_mode=aggregation_mode,
        unit=unit,
        count=len(values),
    )


def compute_basic_streaks(
    dates_in_scope: Sequence[date],
    active_dates: set[date],
    exempt_dates: set[date],
) -> tuple[int, int]:
    """Return (current_streak_days, longest_streak_days) bridging exempt days cleanly."""
    if not dates_in_scope:
        return 0, 0
    end_date = max(dates_in_scope)
    start_date = min(dates_in_scope)

    # Longest streak within range
    longest = 0
    running = 0
    for d in iter_dates(start_date, end_date):
        if d in active_dates:
            running += 1
            if running > longest:
                longest = running
        elif d in exempt_dates:
            continue
        else:
            running = 0

    # Current streak ending at end_date (allowing today to be unlogged without breaking yesterday)
    current = 0
    cursor = end_date
    if cursor not in active_dates and cursor not in exempt_dates:
        cursor = end_date - timedelta(days=1)
    while cursor >= start_date:
        if cursor in active_dates:
            current += 1
            cursor -= timedelta(days=1)
        elif cursor in exempt_dates:
            cursor -= timedelta(days=1)
        else:
            break
    return current, longest


@dataclass(frozen=True)
class ComparisonMetric:
    metric_key: str
    label: str
    unit: str | None
    period_a: Decimal | None
    period_b: Decimal | None
    delta: Decimal | None
    pct_change: Decimal | None
    direction: ComparisonDirection


def compare_values(
    metric_key: str,
    label: str,
    period_a: Decimal | None,
    period_b: Decimal | None,
    unit: str | None = None,
) -> ComparisonMetric:
    """Compute Period B minus Period A exact Decimal delta and percentage change."""
    if period_a is None or period_b is None:
        return ComparisonMetric(
            metric_key=metric_key,
            label=label,
            unit=unit,
            period_a=q2(period_a) if period_a is not None else None,
            period_b=q2(period_b) if period_b is not None else None,
            delta=None,
            pct_change=None,
            direction="unavailable",
        )
    a_q = q2(period_a)
    b_q = q2(period_b)
    delta = q2(b_q - a_q)
    if a_q == _ZERO:
        pct_chg: Decimal | None = None
    else:
        with localcontext() as ctx:
            ctx.prec = 28
            pct_chg = q2((delta / abs(a_q)) * _HUNDRED)
    if delta > _ZERO:
        direction: ComparisonDirection = "up"
    elif delta < _ZERO:
        direction = "down"
    else:
        direction = "flat"
    return ComparisonMetric(
        metric_key=metric_key,
        label=label,
        unit=unit,
        period_a=a_q,
        period_b=b_q,
        delta=delta,
        pct_change=pct_chg,
        direction=direction,
    )


@dataclass(frozen=True)
class CorrelationResult:
    status: CorrelationStatus
    sample_size: int
    min_required: int
    date_from: date | None
    date_to: date | None
    pearson_r: Decimal | None
    strength: CorrelationStrength
    direction: CorrelationDirection
    paired_points: list[tuple[date, Decimal, Decimal]]
    message: str
    causation_disclaimer: str = CAUSATION_DISCLAIMER


def classify_correlation(r: Decimal) -> tuple[CorrelationStrength, CorrelationDirection]:
    abs_r = abs(r)
    if abs_r >= Decimal("0.70"):
        strength: CorrelationStrength = "strong"
    elif abs_r >= Decimal("0.40"):
        strength = "moderate"
    elif abs_r >= Decimal("0.20"):
        strength = "weak"
    else:
        strength = "negligible"
    if r > _ZERO:
        direction: CorrelationDirection = "positive"
    elif r < _ZERO:
        direction = "negative"
    else:
        direction = "none"
    return strength, direction


def compute_pearson_correlation(
    series_x: Mapping[date, Decimal | None],
    series_y: Mapping[date, Decimal | None],
    *,
    min_samples: int = MIN_CORRELATION_SAMPLES,
) -> CorrelationResult:
    """Compute exact Decimal Pearson r over valid non-null paired dates."""
    paired: list[tuple[date, Decimal, Decimal]] = []
    common_dates = sorted(set(series_x.keys()) & set(series_y.keys()))
    for d in common_dates:
        vx = series_x.get(d)
        vy = series_y.get(d)
        if vx is None or vy is None:
            continue
        if not vx.is_finite() or not vy.is_finite():
            continue
        paired.append((d, vx, vy))

    n = len(paired)
    d_from = paired[0][0] if n > 0 else None
    d_to = paired[-1][0] if n > 0 else None

    if n < min_samples:
        return CorrelationResult(
            status="insufficient_data",
            sample_size=n,
            min_required=min_samples,
            date_from=d_from,
            date_to=d_to,
            pearson_r=None,
            strength="insufficient",
            direction="none",
            paired_points=paired,
            message=(
                f"Insufficient paired observations ({n}/{min_samples}). "
                "Log both series on more overlapping days before interpreting association."
            ),
        )

    with localcontext() as ctx:
        ctx.prec = 28
        n_dec = Decimal(n)
        mean_x = sum((p[1] for p in paired), _ZERO) / n_dec
        mean_y = sum((p[2] for p in paired), _ZERO) / n_dec
        sxx = sum(((p[1] - mean_x) * (p[1] - mean_x) for p in paired), _ZERO)
        syy = sum(((p[2] - mean_y) * (p[2] - mean_y) for p in paired), _ZERO)

        if sxx == _ZERO or syy == _ZERO:
            return CorrelationResult(
                status="zero_variance",
                sample_size=n,
                min_required=min_samples,
                date_from=d_from,
                date_to=d_to,
                pearson_r=None,
                strength="none",
                direction="none",
                paired_points=paired,
                message=(
                    "One or both series are constant over the paired date range "
                    "(zero variance), so Pearson r is undefined."
                ),
            )

        sxy = sum(((p[1] - mean_x) * (p[2] - mean_y) for p in paired), _ZERO)
        denom = sxx.sqrt() * syy.sqrt()
        raw_r = sxy / denom
        if raw_r > _ONE:
            raw_r = _ONE
        elif raw_r < _NEG_ONE:
            raw_r = _NEG_ONE
        r_val = q4(raw_r)

    strength, direction = classify_correlation(r_val)
    return CorrelationResult(
        status="computed",
        sample_size=n,
        min_required=min_samples,
        date_from=d_from,
        date_to=d_to,
        pearson_r=r_val,
        strength=strength,
        direction=direction,
        paired_points=paired,
        message=(
            f"{strength.capitalize()} {direction} linear association "
            f"(r = {r_val:.4f}) across n = {n} paired days ({d_from} to {d_to})."
        ),
    )


def compute_weekday_consistency(
    dates_in_scope: Sequence[date],
    scheduled_counts_by_date: Mapping[date, int],
    logged_counts_by_date: Mapping[date, int],
    complete_counts_by_date: Mapping[date, int],
    exempt_dates: set[date],
    score_by_date: Mapping[date, Decimal | None],
) -> list[dict[str, object]]:
    """Aggregate Mon..Sun consistency metrics across the selected range."""
    sched_days = [0] * 7
    logged_days = [0] * 7
    complete_days = [0] * 7
    exempt_days = [0] * 7
    scores: dict[int, list[Decimal]] = defaultdict(list)

    for d in dates_in_scope:
        wd = d.weekday()  # 0=Mon..6=Sun
        if d in exempt_dates:
            exempt_days[wd] += 1
            continue
        if scheduled_counts_by_date.get(d, 0) > 0:
            sched_days[wd] += 1
        if logged_counts_by_date.get(d, 0) > 0:
            logged_days[wd] += 1
        if complete_counts_by_date.get(d, 0) > 0:
            complete_days[wd] += 1
        sc = score_by_date.get(d)
        if sc is not None:
            scores[wd].append(sc)

    labels = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    out: list[dict[str, object]] = []
    for wd in range(7):
        out.append(
            {
                "weekday": wd,
                "label": labels[wd],
                "scheduled_days": sched_days[wd],
                "logged_days": logged_days[wd],
                "complete_days": complete_days[wd],
                "exempt_days": exempt_days[wd],
                "coverage_pct": fmt_dec(pct(logged_days[wd], sched_days[wd])),
                "completion_rate_pct": fmt_dec(pct(complete_days[wd], logged_days[wd])),
                "avg_score": fmt_dec(decimal_mean(scores[wd])),
            }
        )
    return out
