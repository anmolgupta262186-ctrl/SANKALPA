"""Portable Decimal-exact JSON and formula-safe CSV ZIP export service (M6).

Follows complete 20-table accounting (schema 0004_gamification_events):
- Always excludes: auth_sessions, password_reset_tokens, private_vault_entries,
  users.password_hash, user_settings.vault_passcode_hash, user_settings.vault_kdf_salt,
  and global system_starter templates.
- Excludes visibility='private' trackers and all derived rows (fields, entries,
  summaries, tracker-scoped marks, snapshots incl. inputs_snapshot_json.is_private=true)
  unless include_private=True AND confirm_private=True.
- Serializes Decimal values as exact decimal strings (never float).
- Neutralizes CSV formula-injection payloads on non-numeric cells while preserving
  pure negative exact decimals unmangled.
"""

from __future__ import annotations

import csv
import io
import json
import logging
import math
import re
import uuid
import zipfile
from collections.abc import Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from fastapi import status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.daily_record import DailyRecord
from app.modules.auth.models import User
from app.modules.calendar.models import CalendarDayMark, CalendarStatusPreset, TrackerDailySummary
from app.modules.dashboard.models import DashboardWidget
from app.modules.gamification.models import GamificationEvent
from app.modules.reflections.models import Reflection
from app.modules.scoring.models import DailyScore, ScoringFormulaVersion, TrackerScoreSnapshot
from app.modules.settings.models import UserSettings
from app.modules.templates.models import TrackerTemplate
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField
from app.modules.workspaces.models import TrackerCategory, Workspace

logger = logging.getLogger(__name__)

EXPORT_VERSION = "1.0.0"
_PURE_DECIMAL_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


def format_decimal_exact(value: Decimal) -> str:
    """Serialize Decimal as a plain decimal string without scientific notation."""
    return format(value, "f")


def serialize_value(value: Any) -> Any:
    """Recursively serialize Python/SQLAlchemy values preserving exact Decimals."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, Decimal):
        return format_decimal_exact(value)
    if isinstance(value, datetime):
        dt = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, uuid.UUID):
        return str(value).lower()
    if isinstance(value, dict):
        return {str(k): serialize_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serialize_value(item) for item in value]
    return str(value)


def sanitize_csv_cell(value: Any, *, is_numeric_column: bool = False) -> str:
    """Neutralize spreadsheet formula-injection payloads while preserving exact decimals."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Decimal):
        return format_decimal_exact(value)
    if isinstance(value, (dict, list)):
        text_val = json.dumps(
            serialize_value(value),
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
    elif isinstance(value, datetime):
        text_val = str(serialize_value(value))
    elif isinstance(value, date):
        text_val = value.isoformat()
    elif isinstance(value, uuid.UUID):
        text_val = str(value).lower()
    else:
        text_val = str(value)

    if not text_val:
        return ""
    if is_numeric_column and _PURE_DECIMAL_RE.match(text_val):
        return text_val

    if text_val[0] in ("\t", "\r", "\n"):
        return f"'{text_val}"
    stripped = text_val.lstrip(" ")
    if stripped and stripped[0] in _FORMULA_PREFIXES:
        return f"'{text_val}"
    return text_val


def _get_schema_revision(db: Session) -> str | None:
    bind = db.get_bind()
    try:
        if bind.dialect.name == "sqlite":
            has_alembic = db.execute(
                text("SELECT 1 FROM sqlite_master WHERE type='table' AND name='alembic_version'")
            ).scalar()
            if not has_alembic:
                return None
        rev = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar()
        return str(rev) if rev is not None else None
    except Exception:
        return None


def _row_to_dict(obj: Any, columns: Sequence[str]) -> dict[str, Any]:
    return {col: serialize_value(getattr(obj, col)) for col in columns}


_ENTITY_COLUMNS: dict[str, tuple[str, ...]] = {
    "profile": (
        "id",
        "email",
        "display_name",
        "role",
        "is_active",
        "last_login_at_utc",
        "created_at_utc",
        "updated_at_utc",
    ),
    "settings": (
        "user_id",
        "timezone",
        "currency",
        "week_start_day",
        "targets_json",
        "active_formula_version",
        "scoring_missing_policy",
        "scoring_min_coverage_pct",
        "gamification_enabled",
        "hide_private_mode",
        "vault_enabled",
        "vault_autolock_seconds",
        "vault_include_restraint_signal",
        "updated_at_utc",
        "version",
    ),
    "workspaces": (
        "id",
        "user_id",
        "slug",
        "name",
        "description",
        "icon",
        "color_token",
        "sort_order",
        "is_archived",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "tracker_categories": (
        "id",
        "user_id",
        "workspace_id",
        "parent_category_id",
        "name",
        "icon",
        "color_token",
        "sort_order",
        "is_archived",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "trackers": (
        "id",
        "user_id",
        "workspace_id",
        "category_id",
        "template_key",
        "name",
        "description",
        "icon",
        "color_token",
        "entry_mode",
        "tracking_mode",
        "target_config_json",
        "schedule_json",
        "status_config_json",
        "show_in_calendar",
        "visibility",
        "rating_enabled",
        "rating_config_json",
        "scoring_enabled",
        "scoring_weight",
        "scoring_rule_type",
        "scoring_config_json",
        "connector_key",
        "sort_order",
        "is_archived",
        "archived_at_utc",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "tracker_fields": (
        "id",
        "user_id",
        "tracker_id",
        "field_key",
        "label",
        "field_type",
        "unit",
        "is_required",
        "is_primary_metric",
        "aggregation_mode",
        "default_value_json",
        "validation_json",
        "sort_order",
        "is_archived",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "tracker_entries": (
        "id",
        "user_id",
        "tracker_id",
        "record_date",
        "occurred_at_utc",
        "values_json",
        "primary_numeric_value",
        "primary_boolean_value",
        "target_snapshot_json",
        "completion_ratio",
        "computed_status_key",
        "status_override_key",
        "notes",
        "source",
        "client_entry_id",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "tracker_daily_summaries": (
        "id",
        "user_id",
        "tracker_id",
        "record_date",
        "is_scheduled",
        "is_exempt",
        "entry_count",
        "aggregated_value",
        "field_aggregates_json",
        "target_value",
        "completion_ratio",
        "status_key",
        "status_label_snapshot",
        "status_kind",
        "status_source",
        "status_color_token",
        "computed_rating",
        "rating_scale_max",
        "rating_explanation_json",
        "updated_at_utc",
    ),
    "tracker_templates": (
        "id",
        "user_id",
        "template_key",
        "scope",
        "name",
        "description",
        "icon",
        "suggested_workspace_name",
        "definition_json",
        "is_archived",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "calendar_status_presets": (
        "id",
        "user_id",
        "status_key",
        "label",
        "status_kind",
        "color_token",
        "sort_order",
        "is_default",
        "is_archived",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "calendar_day_marks": (
        "id",
        "user_id",
        "record_date",
        "scope_type",
        "tracker_id",
        "preset_id",
        "status_key",
        "status_kind",
        "status_label_snapshot",
        "color_token_snapshot",
        "notes",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "daily_records": (
        "id",
        "user_id",
        "record_date",
        "day_timezone",
        "is_rest_day",
        "is_sick_or_travel_day",
        "zero_spend_confirmed",
        "day_plan_created_at_utc",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "dashboard_widgets": (
        "id",
        "user_id",
        "widget_type",
        "title_override",
        "config_json",
        "is_pinned",
        "size",
        "sort_order",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "daily_scores": (
        "id",
        "user_id",
        "record_date",
        "formula_version",
        "total_score",
        "coverage_pct",
        "min_coverage_pct_snapshot",
        "active_trackers_count",
        "scheduled_scored_count",
        "is_valid_day",
        "output_quality_index",
        "consistency_index_14d",
        "missing_policy_used",
        "config_snapshot_json",
        "is_current",
        "computed_at_utc",
    ),
    "tracker_score_snapshots": (
        "id",
        "daily_score_id",
        "user_id",
        "tracker_id",
        "tracker_name_snapshot",
        "weight_snapshot",
        "rule_type_snapshot",
        "score",
        "data_status",
        "inputs_snapshot_json",
    ),
    "reflections": (
        "id",
        "user_id",
        "period_type",
        "period_key",
        "mood_rating",
        "energy_rating",
        "wins_text",
        "friction_text",
        "next_focus_text",
        "missed_targets_json",
        "freeform_markdown",
        "honesty_check_completed",
        "created_at_utc",
        "updated_at_utc",
        "version",
    ),
    "gamification_events": (
        "id",
        "user_id",
        "record_date",
        "event_type",
        "code",
        "xp_delta",
        "metadata_json",
        "created_at_utc",
    ),
}

_NUMERIC_COLUMNS: dict[str, frozenset[str]] = {
    "settings": frozenset(
        {"week_start_day", "scoring_min_coverage_pct", "vault_autolock_seconds", "version"}
    ),
    "workspaces": frozenset({"sort_order", "version"}),
    "tracker_categories": frozenset({"sort_order", "version"}),
    "trackers": frozenset({"scoring_weight", "sort_order", "version"}),
    "tracker_fields": frozenset({"sort_order", "version"}),
    "tracker_entries": frozenset({"primary_numeric_value", "completion_ratio", "version"}),
    "tracker_daily_summaries": frozenset(
        {
            "entry_count",
            "aggregated_value",
            "target_value",
            "completion_ratio",
            "computed_rating",
            "rating_scale_max",
        }
    ),
    "tracker_templates": frozenset({"version"}),
    "calendar_status_presets": frozenset({"sort_order", "version"}),
    "calendar_day_marks": frozenset({"version"}),
    "daily_records": frozenset({"version"}),
    "dashboard_widgets": frozenset({"sort_order", "version"}),
    "daily_scores": frozenset(
        {
            "total_score",
            "coverage_pct",
            "min_coverage_pct_snapshot",
            "active_trackers_count",
            "scheduled_scored_count",
            "output_quality_index",
            "consistency_index_14d",
        }
    ),
    "tracker_score_snapshots": frozenset({"weight_snapshot", "score"}),
    "reflections": frozenset({"mood_rating", "energy_rating", "version"}),
    "gamification_events": frozenset({"xp_delta"}),
}


def build_export_payload(
    db: Session,
    current_user: User,
    *,
    include_private: bool = False,
    confirm_private: bool = False,
) -> dict[str, Any]:
    """Gather all user-owned exportable data with strict ARD-11 & credential filtering."""
    if include_private and not confirm_private:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="PRIVATE_EXPORT_CONFIRMATION_REQUIRED",
            message=(
                "Explicit confirmation (confirm_private=true) is required to include "
                "ordinary private trackers in an export."
            ),
        )

    user_id = current_user.id
    exported_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    schema_revision = _get_schema_revision(db)

    settings_row = db.scalar(select(UserSettings).where(UserSettings.user_id == user_id))
    workspaces = list(
        db.scalars(
            select(Workspace)
            .where(Workspace.user_id == user_id)
            .order_by(
                Workspace.sort_order.asc(),
                Workspace.created_at_utc.asc(),
                Workspace.id.asc(),
            )
        )
    )
    categories = list(
        db.scalars(
            select(TrackerCategory)
            .where(TrackerCategory.user_id == user_id)
            .order_by(
                TrackerCategory.sort_order.asc(),
                TrackerCategory.created_at_utc.asc(),
                TrackerCategory.id.asc(),
            )
        )
    )

    all_trackers = list(
        db.scalars(
            select(Tracker)
            .where(Tracker.user_id == user_id)
            .order_by(Tracker.sort_order.asc(), Tracker.created_at_utc.asc(), Tracker.id.asc())
        )
    )
    private_tracker_ids = {t.id for t in all_trackers if t.visibility == "private"}
    if include_private:
        trackers = all_trackers
    else:
        trackers = [t for t in all_trackers if t.visibility != "private"]

    fields_all = list(
        db.scalars(
            select(TrackerField)
            .where(TrackerField.user_id == user_id)
            .order_by(
                TrackerField.tracker_id.asc(),
                TrackerField.sort_order.asc(),
                TrackerField.id.asc(),
            )
        )
    )
    fields = (
        fields_all
        if include_private
        else [f for f in fields_all if f.tracker_id not in private_tracker_ids]
    )

    entries_all = list(
        db.scalars(
            select(TrackerEntry)
            .where(
                TrackerEntry.user_id == user_id,
            )
            .order_by(
                TrackerEntry.record_date.asc(),
                TrackerEntry.occurred_at_utc.asc(),
                TrackerEntry.id.asc(),
            )
        )
    )
    entries = (
        entries_all
        if include_private
        else [e for e in entries_all if e.tracker_id not in private_tracker_ids]
    )

    summaries_all = list(
        db.scalars(
            select(TrackerDailySummary)
            .where(TrackerDailySummary.user_id == user_id)
            .order_by(
                TrackerDailySummary.record_date.asc(),
                TrackerDailySummary.tracker_id.asc(),
                TrackerDailySummary.id.asc(),
            )
        )
    )
    summaries = (
        summaries_all
        if include_private
        else [s for s in summaries_all if s.tracker_id not in private_tracker_ids]
    )

    templates = list(
        db.scalars(
            select(TrackerTemplate)
            .where(
                TrackerTemplate.user_id == user_id,
                TrackerTemplate.scope == "user_custom",
            )
            .order_by(TrackerTemplate.created_at_utc.asc(), TrackerTemplate.id.asc())
        )
    )

    presets = list(
        db.scalars(
            select(CalendarStatusPreset)
            .where(CalendarStatusPreset.user_id == user_id)
            .order_by(
                CalendarStatusPreset.sort_order.asc(),
                CalendarStatusPreset.created_at_utc.asc(),
                CalendarStatusPreset.id.asc(),
            )
        )
    )

    marks_all = list(
        db.scalars(
            select(CalendarDayMark)
            .where(CalendarDayMark.user_id == user_id)
            .order_by(
                CalendarDayMark.record_date.asc(),
                CalendarDayMark.scope_type.asc(),
                CalendarDayMark.id.asc(),
            )
        )
    )
    marks = (
        marks_all
        if include_private
        else [
            m
            for m in marks_all
            if m.scope_type == "overall" or m.tracker_id not in private_tracker_ids
        ]
    )

    daily_records = list(
        db.scalars(
            select(DailyRecord)
            .where(DailyRecord.user_id == user_id)
            .order_by(DailyRecord.record_date.asc(), DailyRecord.id.asc())
        )
    )

    widgets = list(
        db.scalars(
            select(DashboardWidget)
            .where(DashboardWidget.user_id == user_id)
            .order_by(
                DashboardWidget.is_pinned.desc(),
                DashboardWidget.sort_order.asc(),
                DashboardWidget.id.asc(),
            )
        )
    )

    daily_scores = list(
        db.scalars(
            select(DailyScore)
            .where(DailyScore.user_id == user_id)
            .order_by(
                DailyScore.record_date.asc(),
                DailyScore.computed_at_utc.asc(),
                DailyScore.id.asc(),
            )
        )
    )

    snapshots_all = list(
        db.scalars(
            select(TrackerScoreSnapshot)
            .where(TrackerScoreSnapshot.user_id == user_id)
            .order_by(TrackerScoreSnapshot.daily_score_id.asc(), TrackerScoreSnapshot.id.asc())
        )
    )
    if include_private:
        snapshots = snapshots_all
    else:
        snapshots = [
            sn
            for sn in snapshots_all
            if (sn.tracker_id is None or sn.tracker_id not in private_tracker_ids)
            and (sn.inputs_snapshot_json or {}).get("is_private") is not True
        ]

    reflections = list(
        db.scalars(
            select(Reflection)
            .where(Reflection.user_id == user_id)
            .order_by(
                Reflection.period_type.asc(),
                Reflection.period_key.asc(),
                Reflection.id.asc(),
            )
        )
    )

    gamification_events = list(
        db.scalars(
            select(GamificationEvent)
            .where(GamificationEvent.user_id == user_id)
            .order_by(
                GamificationEvent.record_date.asc(),
                GamificationEvent.created_at_utc.asc(),
                GamificationEvent.id.asc(),
            )
        )
    )

    referenced_versions = {ds.formula_version for ds in daily_scores}
    if settings_row is not None:
        referenced_versions.add(settings_row.active_formula_version)
    formula_refs: list[dict[str, Any]] = []
    if referenced_versions:
        versions = list(
            db.scalars(
                select(ScoringFormulaVersion)
                .where(ScoringFormulaVersion.version.in_(sorted(referenced_versions)))
                .order_by(ScoringFormulaVersion.version.asc())
            )
        )
        formula_refs = [
            {
                "version": v.version,
                "name": v.name,
                "description": v.description,
                "is_deprecated": v.is_deprecated,
                "released_at_utc": serialize_value(v.released_at_utc),
            }
            for v in versions
        ]

    data: dict[str, Any] = {
        "profile": _row_to_dict(current_user, _ENTITY_COLUMNS["profile"]),
        "settings": (
            _row_to_dict(settings_row, _ENTITY_COLUMNS["settings"])
            if settings_row is not None
            else None
        ),
        "workspaces": [_row_to_dict(w, _ENTITY_COLUMNS["workspaces"]) for w in workspaces],
        "tracker_categories": [
            _row_to_dict(c, _ENTITY_COLUMNS["tracker_categories"]) for c in categories
        ],
        "trackers": [_row_to_dict(t, _ENTITY_COLUMNS["trackers"]) for t in trackers],
        "tracker_fields": [_row_to_dict(f, _ENTITY_COLUMNS["tracker_fields"]) for f in fields],
        "tracker_entries": [_row_to_dict(e, _ENTITY_COLUMNS["tracker_entries"]) for e in entries],
        "tracker_daily_summaries": [
            _row_to_dict(s, _ENTITY_COLUMNS["tracker_daily_summaries"]) for s in summaries
        ],
        "tracker_templates": [
            _row_to_dict(t, _ENTITY_COLUMNS["tracker_templates"]) for t in templates
        ],
        "calendar_status_presets": [
            _row_to_dict(p, _ENTITY_COLUMNS["calendar_status_presets"]) for p in presets
        ],
        "calendar_day_marks": [
            _row_to_dict(m, _ENTITY_COLUMNS["calendar_day_marks"]) for m in marks
        ],
        "daily_records": [_row_to_dict(d, _ENTITY_COLUMNS["daily_records"]) for d in daily_records],
        "dashboard_widgets": [
            _row_to_dict(w, _ENTITY_COLUMNS["dashboard_widgets"]) for w in widgets
        ],
        "daily_scores": [_row_to_dict(d, _ENTITY_COLUMNS["daily_scores"]) for d in daily_scores],
        "tracker_score_snapshots": [
            _row_to_dict(sn, _ENTITY_COLUMNS["tracker_score_snapshots"]) for sn in snapshots
        ],
        "reflections": [_row_to_dict(r, _ENTITY_COLUMNS["reflections"]) for r in reflections],
        "gamification_events": [
            _row_to_dict(g, _ENTITY_COLUMNS["gamification_events"]) for g in gamification_events
        ],
        "scoring_formula_versions_referenced": formula_refs,
    }

    row_counts: dict[str, int] = {
        "profile": 1,
        "settings": 1 if settings_row is not None else 0,
        "workspaces": len(workspaces),
        "tracker_categories": len(categories),
        "trackers": len(trackers),
        "tracker_fields": len(fields),
        "tracker_entries": len(entries),
        "tracker_daily_summaries": len(summaries),
        "tracker_templates": len(templates),
        "calendar_status_presets": len(presets),
        "calendar_day_marks": len(marks),
        "daily_records": len(daily_records),
        "dashboard_widgets": len(widgets),
        "daily_scores": len(daily_scores),
        "tracker_score_snapshots": len(snapshots),
        "reflections": len(reflections),
        "gamification_events": len(gamification_events),
    }

    metadata = {
        "export_version": EXPORT_VERSION,
        "exported_at_utc": exported_at,
        "schema_revision": schema_revision,
        "include_private": include_private,
        "always_excluded": [
            "auth_sessions",
            "password_reset_tokens",
            "private_vault_entries",
            "users.password_hash",
            "user_settings.vault_passcode_hash",
            "user_settings.vault_kdf_salt",
            "tracker_templates(system_starter)",
        ],
        "decimal_encoding": "exact_string",
        "csv_formula_protection": "leading_quote_neutralization",
        "row_counts": row_counts,
    }

    return {"export_metadata": metadata, **data}


def render_json_bytes(payload: dict[str, Any]) -> bytes:
    """Serialize export payload to UTF-8 JSON bytes preserving exact Decimal strings."""
    return (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def render_csv_zip_bytes(payload: dict[str, Any]) -> bytes:
    """Render export payload into an in-memory UTF-8 ZIP with one CSV per entity."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "export_metadata.json",
            json.dumps(payload["export_metadata"], indent=2, ensure_ascii=False) + "\n",
        )
        for entity_name, columns in _ENTITY_COLUMNS.items():
            raw = payload.get(entity_name)
            if raw is None:
                rows: list[dict[str, Any]] = []
            elif isinstance(raw, dict):
                rows = [raw]
            else:
                rows = list(raw)

            numeric_cols = _NUMERIC_COLUMNS.get(entity_name, frozenset())
            text_buf = io.StringIO()
            writer = csv.writer(text_buf, lineterminator="\n")
            writer.writerow(columns)
            for row in rows:
                writer.writerow(
                    [
                        sanitize_csv_cell(row.get(col), is_numeric_column=(col in numeric_cols))
                        for col in columns
                    ]
                )
            zf.writestr(f"{entity_name}.csv", text_buf.getvalue().encode("utf-8"))
    return buf.getvalue()


def log_export_summary(
    *,
    user_id: uuid.UUID,
    export_format: str,
    include_private: bool,
    payload: dict[str, Any],
) -> None:
    """Log strictly non-sensitive export telemetry (never names, notes, or payloads)."""
    logger.info(
        "Export generated user_id=%s format=%s include_private=%s row_counts=%s",
        user_id,
        export_format,
        include_private,
        payload["export_metadata"]["row_counts"],
    )
