"""Domain service for custom trackers, fields, entries, ratings, aggregations & lifecycle."""

import logging
import uuid
from collections import defaultdict
from datetime import UTC, date
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.logging import safe_tracker_log_context
from app.core.timezones import utc_now
from app.modules.calendar import summary_service
from app.modules.dashboard import service as dashboard_service
from app.modules.scoring import service as scoring_service
from app.modules.scoring.validator import validate_scoring_rule
from app.modules.settings import repository as settings_repository
from app.modules.trackers import repository
from app.modules.trackers.aggregation_engine import EntryRecord, compute_tracker_aggregations
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField
from app.modules.trackers.rating_engine import evaluate_rating, validate_rating_config
from app.modules.trackers.schemas import (
    PaginatedEntriesRead,
    RatingPreviewRequest,
    RatingPreviewResponse,
    TrackerCreate,
    TrackerEntryCreate,
    TrackerEntryRead,
    TrackerEntryUpdate,
    TrackerFieldCreate,
    TrackerFieldRead,
    TrackerFieldUpdate,
    TrackerRead,
    TrackerUpdate,
)
from app.modules.trackers.status_resolver import DEFAULT_STATUS_CONFIG
from app.modules.trackers.target_evaluator import (
    build_frozen_target_snapshot,
    evaluate_yes_no_input,
    validate_target_config,
)
from app.modules.trackers.validator import (
    MAX_ACTIVE_FIELDS_PER_TRACKER,
    YES_NO_RESERVED_FIELD_KEYS,
    FieldSpec,
    extract_primary_values,
    validate_entry_values,
    validate_field_definition,
)
from app.modules.workspaces import service as workspaces_service
from app.modules.workspaces.schemas import ReorderRequest

logger = logging.getLogger(__name__)


def _to_field_spec(f: TrackerField) -> FieldSpec:
    return FieldSpec(
        field_key=f.field_key,
        label=f.label,
        field_type=f.field_type,
        unit=f.unit,
        is_required=f.is_required,
        is_primary_metric=f.is_primary_metric,
        aggregation_mode=f.aggregation_mode,
        validation_json=dict(f.validation_json or {}),
        is_archived=f.is_archived,
    )


def _to_field_read(f: TrackerField) -> TrackerFieldRead:
    return TrackerFieldRead(
        id=f.id,
        user_id=f.user_id,
        tracker_id=f.tracker_id,
        field_key=f.field_key,
        label=f.label,
        field_type=f.field_type,  # type: ignore[arg-type]
        unit=f.unit,
        is_required=f.is_required,
        is_primary_metric=f.is_primary_metric,
        aggregation_mode=f.aggregation_mode,  # type: ignore[arg-type]
        default_value_json=f.default_value_json,
        validation_json=dict(f.validation_json or {}),
        sort_order=f.sort_order,
        is_archived=f.is_archived,
        created_at_utc=f.created_at_utc,
        updated_at_utc=f.updated_at_utc,
        version=f.version,
    )


def _to_tracker_read(
    t: Tracker,
    fields: list[TrackerField],
    entry_count: int = 0,
) -> TrackerRead:
    return TrackerRead(
        id=t.id,
        user_id=t.user_id,
        workspace_id=t.workspace_id,
        category_id=t.category_id,
        template_key=t.template_key,
        name=t.name,
        description=t.description,
        icon=t.icon,
        color_token=t.color_token,
        entry_mode=t.entry_mode,  # type: ignore[arg-type]
        tracking_mode=t.tracking_mode,  # type: ignore[arg-type]
        target_config_json=t.target_config_json,
        schedule_json=dict(t.schedule_json or {}),
        status_config_json=dict(t.status_config_json or {}),
        show_in_calendar=t.show_in_calendar,
        visibility=t.visibility,  # type: ignore[arg-type]
        rating_enabled=t.rating_enabled,
        rating_config_json=t.rating_config_json,
        scoring_enabled=t.scoring_enabled,
        scoring_weight=t.scoring_weight,
        scoring_rule_type=t.scoring_rule_type,  # type: ignore[arg-type]
        scoring_config_json=t.scoring_config_json,
        connector_key=t.connector_key,
        sort_order=t.sort_order,
        is_archived=t.is_archived,
        archived_at_utc=t.archived_at_utc,
        entry_count=entry_count,
        created_at_utc=t.created_at_utc,
        updated_at_utc=t.updated_at_utc,
        version=t.version,
        fields=[_to_field_read(f) for f in fields],
    )


def _to_entry_read(e: TrackerEntry) -> TrackerEntryRead:
    return TrackerEntryRead(
        id=e.id,
        user_id=e.user_id,
        tracker_id=e.tracker_id,
        record_date=e.record_date,
        occurred_at_utc=e.occurred_at_utc,
        values_json=dict(e.values_json or {}),
        primary_numeric_value=e.primary_numeric_value,
        primary_boolean_value=e.primary_boolean_value,
        target_snapshot_json=e.target_snapshot_json,
        completion_ratio=e.completion_ratio,
        computed_status_key=e.computed_status_key,
        status_override_key=e.status_override_key,
        notes=e.notes,
        source=e.source,  # type: ignore[arg-type]
        client_entry_id=e.client_entry_id,
        created_at_utc=e.created_at_utc,
        updated_at_utc=e.updated_at_utc,
        version=e.version,
    )


def _verify_workspace_and_category(
    db: Session,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID | None,
    category_id: uuid.UUID | None,
) -> None:
    if workspace_id is not None:
        ws = workspaces_service.get_workspace_model(db, user_id, workspace_id)
        if ws is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="WORKSPACE_NOT_FOUND",
                message="Workspace not found.",
            )
    if category_id is not None:
        cat = workspaces_service.get_category_model(db, user_id, category_id)
        if cat is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="CATEGORY_NOT_FOUND",
                message="Category not found.",
            )
        if workspace_id is None or cat.workspace_id != workspace_id:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="CATEGORY_WORKSPACE_MISMATCH",
                message="Category must belong to the tracker's workspace.",
            )


def _get_tracker_or_404(db: Session, user_id: uuid.UUID, tracker_id: uuid.UUID) -> Tracker:
    tracker = repository.get_tracker_by_id(db, user_id, tracker_id)
    if tracker is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TRACKER_NOT_FOUND",
            message="Tracker not found.",
        )
    return tracker


def _user_timezone(db: Session, user_id: uuid.UUID) -> tuple[str, int]:
    settings_row = settings_repository.get_by_user_id(db, user_id)
    if settings_row is None:
        return "Asia/Kolkata", 1
    return settings_row.timezone, settings_row.week_start_day


def _normalize_status_config(raw: dict[str, Any] | None) -> dict[str, Any]:
    if not raw:
        return dict(DEFAULT_STATUS_CONFIG)
    merged = dict(DEFAULT_STATUS_CONFIG)
    merged.update(raw)
    return merged


def list_trackers(
    db: Session,
    user_id: uuid.UUID,
    *,
    workspace_id: uuid.UUID | None = None,
    include_archived: bool = False,
    include_private: bool = False,
    visibility: str | None = None,
) -> list[TrackerRead]:
    rows = repository.list_trackers(
        db,
        user_id,
        workspace_id=workspace_id,
        include_archived=include_archived,
        include_private=include_private,
        visibility=visibility,
    )
    tracker_ids = [r.id for r in rows]
    counts = repository.count_entries_by_tracker(db, user_id, tracker_ids)
    fields_by_tracker: dict[uuid.UUID, list[TrackerField]] = defaultdict(list)
    if tracker_ids:
        all_fields = db.scalars(
            select(TrackerField)
            .where(TrackerField.user_id == user_id, TrackerField.tracker_id.in_(tracker_ids))
            .order_by(TrackerField.sort_order.asc(), TrackerField.created_at_utc.asc())
        ).all()
        for f in all_fields:
            fields_by_tracker[f.tracker_id].append(f)
    return [_to_tracker_read(r, fields_by_tracker.get(r.id, []), counts.get(r.id, 0)) for r in rows]


def get_tracker(db: Session, user_id: uuid.UUID, tracker_id: uuid.UUID) -> TrackerRead:
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    fields = repository.list_fields_for_tracker(db, user_id, tracker_id, include_archived=True)
    count = repository.count_entries_for_tracker(db, user_id, tracker_id)
    return _to_tracker_read(tracker, fields, count)


def is_system_managed_field(tracking_mode: str, field_key: str) -> bool:
    """Return True for canonical system-managed fields auto-provisioned by the platform."""
    return tracking_mode == "yes_no" and field_key == "achieved"


def create_tracker(
    db: Session,
    user_id: uuid.UUID,
    payload: TrackerCreate,
    *,
    commit: bool = True,
) -> TrackerRead:
    _verify_workspace_and_category(db, user_id, payload.workspace_id, payload.category_id)
    target_cfg = validate_target_config(payload.tracking_mode, payload.target_config_json)

    # Validate fields & handle yes_no canonical 'achieved' field auto-provision
    raw_fields = list(payload.fields)
    if payload.tracking_mode == "yes_no":
        has_custom_achieved = any(f.field_key == "achieved" for f in raw_fields)
        for f in raw_fields:
            if f.field_key in YES_NO_RESERVED_FIELD_KEYS:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="RESERVED_FIELD_KEY",
                    message=(
                        f"field_key '{f.field_key}' is reserved on yes_no trackers "
                        "(achieved, observed_value, evaluation_source)."
                    ),
                )
        if not has_custom_achieved:
            raw_fields.insert(
                0,
                TrackerFieldCreate(
                    field_key="achieved",
                    label="Achieved",
                    field_type="boolean",
                    is_required=True,
                    is_primary_metric=True,
                    aggregation_mode="count" if payload.entry_mode == "multi_entry" else "latest",
                    sort_order=0,
                ),
            )

    if len(raw_fields) > MAX_ACTIVE_FIELDS_PER_TRACKER:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"A tracker can have at most {MAX_ACTIVE_FIELDS_PER_TRACKER} active fields.",
        )

    seen_keys: set[str] = set()
    primary_count = 0
    prepared_fields: list[tuple[TrackerFieldCreate, str | None, dict[str, Any]]] = []
    field_specs: list[FieldSpec] = []
    for f in raw_fields:
        if f.field_key in seen_keys:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message=f"Duplicate field_key '{f.field_key}'.",
            )
        seen_keys.add(f.field_key)
        if f.is_primary_metric:
            primary_count += 1
        unit, val_cfg = validate_field_definition(
            field_key=f.field_key,
            field_type=f.field_type,
            unit=f.unit,
            aggregation_mode=f.aggregation_mode,
            validation_json=f.validation_json,
            tracking_mode=payload.tracking_mode,
            is_system_achieved=(payload.tracking_mode == "yes_no" and f.field_key == "achieved"),
        )
        prepared_fields.append((f, unit, val_cfg))
        field_specs.append(
            FieldSpec(
                field_key=f.field_key,
                label=f.label,
                field_type=f.field_type,
                unit=unit,
                is_required=f.is_required,
                is_primary_metric=f.is_primary_metric,
                aggregation_mode=f.aggregation_mode,
                validation_json=val_cfg,
            )
        )
    if primary_count > 1:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="At most one active field may be marked is_primary_metric.",
        )

    rating_cfg: dict[str, Any] | None = None
    if payload.rating_config_json is not None:
        rating_cfg = validate_rating_config(
            payload.rating_config_json,
            tracking_mode=payload.tracking_mode,
            fields=field_specs,
        )
    elif payload.rating_enabled:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="rating_config_json is required when rating_enabled is true.",
        )

    # ARD-11: scoring_enabled forced false on private tracker creation unless explicitly confirmed
    scoring_enabled = payload.scoring_enabled
    if payload.visibility == "private" and not payload.confirm_private_scoring:
        scoring_enabled = False

    scoring_rule_type = payload.scoring_rule_type
    scoring_cfg: dict[str, Any] | None = payload.scoring_config_json
    if scoring_rule_type is not None and scoring_cfg is None:
        if payload.tracking_mode == "yes_no" and scoring_rule_type == "binary":
            scoring_cfg = {"field_key": "achieved", "target_value": True}
        else:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="scoring_config_json is required when scoring_rule_type is set.",
            )
    elif scoring_rule_type is None and scoring_cfg is not None:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="scoring_rule_type is required when scoring_config_json is provided.",
        )
    if scoring_rule_type is not None and scoring_cfg is not None:
        scoring_cfg = validate_scoring_rule(
            scoring_rule_type,
            scoring_cfg,
            tracking_mode=payload.tracking_mode,
            fields=field_specs,
        )
    elif scoring_enabled and scoring_rule_type is None and payload.tracking_mode == "yes_no":
        scoring_rule_type = "binary"
        scoring_cfg = {"field_key": "achieved", "target_value": True}

    now = utc_now()
    tracker = Tracker(
        id=uuid.uuid4(),
        user_id=user_id,
        workspace_id=payload.workspace_id,
        category_id=payload.category_id,
        template_key=payload.template_key,
        name=payload.name,
        description=payload.description,
        icon=payload.icon,
        color_token=payload.color_token,
        entry_mode=payload.entry_mode,
        tracking_mode=payload.tracking_mode,
        target_config_json=target_cfg,
        schedule_json=payload.schedule_json,
        status_config_json=_normalize_status_config(payload.status_config_json),
        show_in_calendar=payload.show_in_calendar,
        visibility=payload.visibility,
        rating_enabled=payload.rating_enabled,
        rating_config_json=rating_cfg,
        scoring_enabled=scoring_enabled,
        scoring_weight=payload.scoring_weight,
        scoring_rule_type=scoring_rule_type,
        scoring_config_json=scoring_cfg,
        connector_key=payload.connector_key,
        sort_order=payload.sort_order,
        is_archived=False,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    db.add(tracker)
    db.flush()

    created_fields: list[TrackerField] = []
    for idx, (f, unit, val_cfg) in enumerate(prepared_fields):
        row = TrackerField(
            id=uuid.uuid4(),
            user_id=user_id,
            tracker_id=tracker.id,
            field_key=f.field_key,
            label=f.label,
            field_type=f.field_type,
            unit=unit,
            is_required=f.is_required,
            is_primary_metric=f.is_primary_metric,
            aggregation_mode=f.aggregation_mode,
            default_value_json=f.default_value_json,
            validation_json=val_cfg,
            sort_order=f.sort_order if f.sort_order else idx,
            is_archived=False,
            created_at_utc=now,
            updated_at_utc=now,
            version=1,
        )
        db.add(row)
        created_fields.append(row)

    logger.info("Tracker created", extra=safe_tracker_log_context(tracker))
    if commit:
        db.commit()
        db.refresh(tracker)
        for cf in created_fields:
            db.refresh(cf)
    else:
        db.flush()
    return _to_tracker_read(tracker, created_fields, 0)


def update_tracker(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    payload: TrackerUpdate,
) -> TrackerRead:
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    if tracker.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Tracker was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": tracker.version},
        )
    entry_count = repository.count_entries_for_tracker(db, user_id, tracker_id)

    new_ws_id = (
        payload.workspace_id if "workspace_id" in payload.model_fields_set else tracker.workspace_id
    )
    new_cat_id = (
        payload.category_id if "category_id" in payload.model_fields_set else tracker.category_id
    )
    if (
        "workspace_id" in payload.model_fields_set
        and "category_id" not in payload.model_fields_set
        and new_ws_id != tracker.workspace_id
    ):
        new_cat_id = None
    _verify_workspace_and_category(db, user_id, new_ws_id, new_cat_id)

    if payload.tracking_mode is not None and payload.tracking_mode != tracker.tracking_mode:
        if entry_count > 0:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="TRACKING_MODE_LOCKED",
                message=(
                    "tracking_mode cannot be changed once entries exist. "
                    "Archive and create a new tracker."
                ),
            )
        tracker.tracking_mode = payload.tracking_mode

    if (
        payload.entry_mode is not None
        and payload.entry_mode != tracker.entry_mode
        and tracker.entry_mode == "multi_entry"
        and payload.entry_mode == "single_daily"
        and repository.has_multi_entry_date(db, user_id, tracker_id)
    ):
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="ENTRY_MODE_CONFLICT",
            message=(
                "Cannot switch from multi_entry to single_daily while any date has "
                "more than one entry. Historical entries are never auto-merged or deleted."
            ),
        )
    if payload.entry_mode is not None:
        tracker.entry_mode = payload.entry_mode

    if "target_config_json" in payload.model_fields_set:
        tracker.target_config_json = validate_target_config(
            tracker.tracking_mode, payload.target_config_json
        )

    fields = repository.list_fields_for_tracker(db, user_id, tracker_id, include_archived=True)
    specs = [_to_field_spec(f) for f in fields]

    if "rating_config_json" in payload.model_fields_set:
        if payload.rating_config_json is not None:
            tracker.rating_config_json = validate_rating_config(
                payload.rating_config_json,
                tracking_mode=tracker.tracking_mode,
                fields=specs,
            )
        else:
            tracker.rating_config_json = None
    if payload.rating_enabled is not None:
        if payload.rating_enabled and tracker.rating_config_json is None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="rating_config_json is required when rating_enabled is true.",
            )
        tracker.rating_enabled = payload.rating_enabled

    # Validate visibility/scoring transition before mutating or removing widgets (ARD-11)
    previous_visibility = tracker.visibility
    next_visibility = payload.visibility if payload.visibility is not None else tracker.visibility
    transitioning_to_private = previous_visibility == "standard" and next_visibility == "private"
    if next_visibility == "private":
        if payload.scoring_enabled is True and not payload.confirm_private_scoring:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="PRIVATE_SCORING_CONFIRMATION_REQUIRED",
                message="Confirm explicitly before enabling scoring on a private tracker.",
            )
        if (
            transitioning_to_private
            and payload.scoring_enabled is None
            and tracker.scoring_enabled
            and not payload.confirm_private_scoring
        ):
            # Auto-disable participation on standard->private flip; preserve user scoring config.
            next_scoring_enabled = False
        elif payload.scoring_enabled is not None:
            next_scoring_enabled = payload.scoring_enabled
        else:
            next_scoring_enabled = tracker.scoring_enabled
    else:
        next_scoring_enabled = (
            payload.scoring_enabled
            if payload.scoring_enabled is not None
            else tracker.scoring_enabled
        )

    tracker.workspace_id = new_ws_id
    tracker.category_id = new_cat_id
    if payload.name is not None:
        tracker.name = payload.name
    if "description" in payload.model_fields_set:
        tracker.description = payload.description
    if payload.icon is not None:
        tracker.icon = payload.icon
    if payload.color_token is not None:
        tracker.color_token = payload.color_token
    if payload.schedule_json is not None:
        tracker.schedule_json = payload.schedule_json
    if payload.status_config_json is not None:
        tracker.status_config_json = _normalize_status_config(payload.status_config_json)
    if payload.show_in_calendar is not None:
        tracker.show_in_calendar = payload.show_in_calendar
    tracker.visibility = next_visibility
    tracker.scoring_enabled = next_scoring_enabled
    if transitioning_to_private:
        # ARD-11: Dashboard widgets must not reference private trackers (no hidden widget flag).
        dashboard_service.remove_widgets_for_tracker(db, user_id, tracker_id)
    if payload.scoring_weight is not None:
        tracker.scoring_weight = payload.scoring_weight
    next_rule = (
        payload.scoring_rule_type
        if "scoring_rule_type" in payload.model_fields_set
        else tracker.scoring_rule_type
    )
    next_cfg = (
        payload.scoring_config_json
        if "scoring_config_json" in payload.model_fields_set
        else tracker.scoring_config_json
    )
    if (
        "scoring_rule_type" in payload.model_fields_set
        or "scoring_config_json" in payload.model_fields_set
    ):
        if next_rule is not None and next_cfg is None:
            if tracker.tracking_mode == "yes_no" and next_rule == "binary":
                next_cfg = {"field_key": "achieved", "target_value": True}
            else:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message="scoring_config_json is required when scoring_rule_type is set.",
                )
        elif next_rule is None and next_cfg is not None:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="scoring_rule_type is required when scoring_config_json is provided.",
            )
        if next_rule is not None and next_cfg is not None:
            next_cfg = validate_scoring_rule(
                next_rule,
                next_cfg,
                tracking_mode=tracker.tracking_mode,
                fields=specs,
            )
        tracker.scoring_rule_type = next_rule
        tracker.scoring_config_json = next_cfg
    if payload.sort_order is not None:
        tracker.sort_order = payload.sort_order

    tracker.version += 1
    tracker.updated_at_utc = utc_now()
    logger.info("Tracker updated", extra=safe_tracker_log_context(tracker))
    db.commit()
    db.refresh(tracker)
    return _to_tracker_read(tracker, fields, entry_count)


def set_tracker_archived(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    *,
    archived: bool,
) -> TrackerRead:
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    now = utc_now()
    tracker.is_archived = archived
    tracker.archived_at_utc = now if archived else None
    tracker.version += 1
    tracker.updated_at_utc = now
    db.commit()
    db.refresh(tracker)
    fields = repository.list_fields_for_tracker(db, user_id, tracker_id, include_archived=True)
    count = repository.count_entries_for_tracker(db, user_id, tracker_id)
    return _to_tracker_read(tracker, fields, count)


def delete_tracker_permanently(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
) -> None:
    """Cascade delete fields/entries/summaries/marks; keep score snapshots (ARD-14)."""
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    dashboard_service.remove_widgets_for_tracker(db, user_id, tracker_id)
    logger.info("Tracker deleted", extra=safe_tracker_log_context(tracker))
    db.delete(tracker)
    db.commit()


def add_field(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    payload: TrackerFieldCreate,
) -> TrackerFieldRead:
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    if repository.count_active_fields(db, user_id, tracker_id) >= MAX_ACTIVE_FIELDS_PER_TRACKER:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"A tracker can have at most {MAX_ACTIVE_FIELDS_PER_TRACKER} active fields.",
        )
    existing_fields = repository.list_fields_for_tracker(
        db, user_id, tracker_id, include_archived=True
    )
    if any(f.field_key == payload.field_key for f in existing_fields):
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="DUPLICATE_FIELD_KEY",
            message=f"Field key '{payload.field_key}' already exists on this tracker.",
        )
    unit, val_cfg = validate_field_definition(
        field_key=payload.field_key,
        field_type=payload.field_type,
        unit=payload.unit,
        aggregation_mode=payload.aggregation_mode,
        validation_json=payload.validation_json,
        tracking_mode=tracker.tracking_mode,
    )
    if payload.is_primary_metric:
        for f in existing_fields:
            if not f.is_archived and f.is_primary_metric:
                f.is_primary_metric = False
                f.version += 1
        db.flush()
    now = utc_now()
    row = TrackerField(
        id=uuid.uuid4(),
        user_id=user_id,
        tracker_id=tracker_id,
        field_key=payload.field_key,
        label=payload.label,
        field_type=payload.field_type,
        unit=unit,
        is_required=payload.is_required,
        is_primary_metric=payload.is_primary_metric,
        aggregation_mode=payload.aggregation_mode,
        default_value_json=payload.default_value_json,
        validation_json=val_cfg,
        sort_order=payload.sort_order,
        is_archived=False,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_field_read(row)


def update_field(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    field_id: uuid.UUID,
    payload: TrackerFieldUpdate,
) -> TrackerFieldRead:
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    field = repository.get_field_by_id(db, user_id, tracker_id, field_id)
    if field is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="FIELD_NOT_FOUND",
            message="Tracker field not found.",
        )
    if field.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Field was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": field.version},
        )
    entry_count = repository.count_entries_for_tracker(db, user_id, tracker_id)
    if payload.field_key is not None and payload.field_key != field.field_key:
        if entry_count > 0:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="FIELD_KEY_LOCKED",
                message="field_key cannot be changed once entries exist.",
            )
        field.field_key = payload.field_key
    if payload.field_type is not None and payload.field_type != field.field_type:
        if entry_count > 0:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="FIELD_TYPE_LOCKED",
                message=(
                    "field_type cannot be changed once entries exist. Archive and add a new field."
                ),
            )
        field.field_type = payload.field_type

    new_unit = payload.unit if "unit" in payload.model_fields_set else field.unit
    new_agg = (
        payload.aggregation_mode if payload.aggregation_mode is not None else field.aggregation_mode
    )
    new_val_cfg = (
        payload.validation_json if payload.validation_json is not None else field.validation_json
    )
    is_sys = tracker.tracking_mode == "yes_no" and field.field_key == "achieved"
    norm_unit, norm_cfg = validate_field_definition(
        field_key=field.field_key,
        field_type=field.field_type,
        unit=new_unit,
        aggregation_mode=new_agg,
        validation_json=new_val_cfg,
        tracking_mode=tracker.tracking_mode,
        is_system_achieved=is_sys,
    )
    field.unit = norm_unit
    field.aggregation_mode = new_agg
    field.validation_json = norm_cfg

    if payload.label is not None:
        field.label = payload.label
    if payload.is_required is not None:
        field.is_required = payload.is_required
    if "default_value_json" in payload.model_fields_set:
        field.default_value_json = payload.default_value_json
    if payload.sort_order is not None:
        field.sort_order = payload.sort_order
    if (
        payload.is_primary_metric is not None
        and payload.is_primary_metric != field.is_primary_metric
    ):
        if payload.is_primary_metric:
            others = repository.list_fields_for_tracker(
                db, user_id, tracker_id, include_archived=False
            )
            for other in others:
                if other.id != field.id and other.is_primary_metric:
                    other.is_primary_metric = False
                    other.version += 1
            db.flush()
        field.is_primary_metric = payload.is_primary_metric

    field.version += 1
    field.updated_at_utc = utc_now()
    db.commit()
    db.refresh(field)
    return _to_field_read(field)


def archive_field(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    field_id: uuid.UUID,
) -> TrackerFieldRead:
    _get_tracker_or_404(db, user_id, tracker_id)
    field = repository.get_field_by_id(db, user_id, tracker_id, field_id)
    if field is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="FIELD_NOT_FOUND",
            message="Tracker field not found.",
        )
    field.is_archived = True
    field.is_primary_metric = False
    field.version += 1
    field.updated_at_utc = utc_now()
    db.commit()
    db.refresh(field)
    return _to_field_read(field)


def reorder_fields(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    payload: ReorderRequest,
) -> list[TrackerFieldRead]:
    _get_tracker_or_404(db, user_id, tracker_id)
    rows = {
        f.id: f
        for f in repository.list_fields_for_tracker(db, user_id, tracker_id, include_archived=True)
    }
    for fid in payload.ordered_ids:
        if fid not in rows:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="FIELD_NOT_FOUND",
                message="Tracker field not found.",
            )
    now = utc_now()
    for idx, fid in enumerate(payload.ordered_ids):
        row = rows[fid]
        if row.sort_order != idx:
            row.sort_order = idx
            row.version += 1
            row.updated_at_utc = now
    db.commit()
    return [
        _to_field_read(f)
        for f in repository.list_fields_for_tracker(db, user_id, tracker_id, include_archived=True)
    ]


def preview_rating(payload: RatingPreviewRequest) -> RatingPreviewResponse:
    specs: list[FieldSpec] = []
    if payload.field_type is not None:
        fk = str(payload.rating_config_json.get("field_key") or "value")
        specs.append(
            FieldSpec(
                field_key=fk,
                label=fk,
                field_type=payload.field_type,
                unit=payload.unit,
                is_required=False,
                is_primary_metric=True,
                aggregation_mode="latest",
                validation_json={},
            )
        )
    norm = validate_rating_config(
        payload.rating_config_json,
        tracking_mode=payload.tracking_mode,
        fields=specs,
    )
    res = evaluate_rating(
        norm,
        input_value=payload.test_value,
        unit=payload.unit,
        entry_count=payload.entry_count,
        is_exempt=payload.is_exempt,
        achieved_count=payload.achieved_count,
    )
    return RatingPreviewResponse(
        valid=True,
        normalized_config=norm,
        computed_rating=f"{res.computed_rating:.2f}" if res.computed_rating is not None else None,
        rating_scale_max=f"{res.rating_scale_max:.2f}"
        if res.rating_scale_max is not None
        else None,
        explanation=res.explanation,
    )


def _prepare_entry_payload(
    *,
    tracker: Tracker,
    specs: list[FieldSpec],
    raw_values: dict[str, Any],
    snapshot: dict[str, Any],
    existing_values: dict[str, Any] | None = None,
    is_patch: bool = False,
) -> tuple[dict[str, Any], Decimal | None, bool | None, Decimal | None, str]:
    if tracker.tracking_mode == "yes_no":
        # Merge raw_values with existing values carefully on PATCH while respecting XOR rule.
        eval_input = dict(raw_values)
        if (
            is_patch
            and existing_values is not None
            and "achieved" not in eval_input
            and "observed_value" not in eval_input
        ):
            if (
                existing_values.get("evaluation_source") == "observed_value"
                and "observed_value" in existing_values
            ):
                eval_input["observed_value"] = existing_values["observed_value"]
            elif "achieved" in existing_values:
                eval_input["achieved"] = existing_values["achieved"]
        yn = evaluate_yes_no_input(eval_input, snapshot)
        # Validate any additional custom fields (excluding reserved yes_no keys)
        cleaned = validate_entry_values(
            specs,
            raw_values,
            existing_values=existing_values,
            allowed_extra_keys=YES_NO_RESERVED_FIELD_KEYS,
            skip_required_keys=frozenset({"achieved"}),
            is_patch=is_patch,
        )
        cleaned["achieved"] = yn.achieved
        cleaned["evaluation_source"] = yn.evaluation_source
        if yn.observed_value_str is not None:
            cleaned["observed_value"] = yn.observed_value_str
        else:
            cleaned.pop("observed_value", None)
        ratio = Decimal("1.0000") if yn.achieved else Decimal("0.0000")
        status_key = "achieved" if yn.achieved else "not_achieved"
        return cleaned, None, yn.achieved, ratio, status_key

    cleaned = validate_entry_values(
        specs,
        raw_values,
        existing_values=existing_values,
        is_patch=is_patch,
    )
    prim_num, prim_bool, prim_ratio = extract_primary_values(specs, cleaned)
    return cleaned, prim_num, prim_bool, prim_ratio, "complete"


def create_entry(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    payload: TrackerEntryCreate,
) -> tuple[TrackerEntryRead, bool]:
    """Create entry (returns (entry, created_new)).

    - `client_entry_id` duplicate -> returns existing entry (created_new=False, 200 OK).
    - `single_daily` duplicate `(user_id, tracker_id, record_date)` -> upsert (200 OK, Q8).
    """
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    if payload.client_entry_id is not None:
        dup = repository.get_entry_by_client_id(db, user_id, payload.client_entry_id)
        if dup is not None:
            if dup.tracker_id != tracker_id:
                raise AppError(
                    status_code=status.HTTP_409_CONFLICT,
                    code="DUPLICATE_CLIENT_ENTRY_ID",
                    message="client_entry_id is already used by another tracker entry.",
                )
            return _to_entry_read(dup), False

    tz_name, _ws = _user_timezone(db, user_id)
    occurred = (
        payload.occurred_at_utc.astimezone(UTC)
        if payload.occurred_at_utc is not None
        else utc_now()
    )
    rec_date = (
        payload.record_date
        if payload.record_date is not None
        else occurred.astimezone(ZoneInfo(tz_name)).date()
    )

    fields = repository.list_fields_for_tracker(db, user_id, tracker_id, include_archived=True)
    specs = [_to_field_spec(f) for f in fields]
    snapshot = build_frozen_target_snapshot(tracker.tracking_mode, tracker.target_config_json)
    values_clean, prim_num, prim_bool, ratio, status_key = _prepare_entry_payload(
        tracker=tracker,
        specs=specs,
        raw_values=payload.values_json,
        snapshot=snapshot,
        is_patch=False,
    )

    now = utc_now()
    existing_daily: TrackerEntry | None = None
    if tracker.entry_mode == "single_daily":
        existing_daily = repository.get_single_daily_entry(db, user_id, tracker_id, rec_date)

    if existing_daily is not None:
        existing_daily.occurred_at_utc = occurred
        existing_daily.values_json = values_clean
        existing_daily.primary_numeric_value = prim_num
        existing_daily.primary_boolean_value = prim_bool
        existing_daily.target_snapshot_json = snapshot
        existing_daily.completion_ratio = ratio
        existing_daily.computed_status_key = status_key
        existing_daily.status_override_key = payload.status_override_key
        existing_daily.notes = payload.notes
        existing_daily.source = payload.source
        if payload.client_entry_id is not None:
            existing_daily.client_entry_id = payload.client_entry_id
        existing_daily.version += 1
        existing_daily.updated_at_utc = now
        entry_row = existing_daily
        created_new = False
    else:
        entry_row = TrackerEntry(
            id=uuid.uuid4(),
            user_id=user_id,
            tracker_id=tracker_id,
            record_date=rec_date,
            occurred_at_utc=occurred,
            values_json=values_clean,
            primary_numeric_value=prim_num,
            primary_boolean_value=prim_bool,
            target_snapshot_json=snapshot,
            completion_ratio=ratio,
            computed_status_key=status_key,
            status_override_key=payload.status_override_key,
            notes=payload.notes,
            source=payload.source,
            client_entry_id=payload.client_entry_id,
            created_at_utc=now,
            updated_at_utc=now,
            version=1,
        )
        db.add(entry_row)
        created_new = True

    db.flush()
    summary_service.recompute_daily_summary(db, user_id, tracker_id, rec_date, commit=False)
    scoring_service.on_tracker_activity_changed(db, user_id, tracker_id, rec_date)
    if tracker.visibility == "standard":
        from app.modules.gamification import service as gamification_service

        gamification_service.on_standard_entry_logged(db, user_id, rec_date)
    logger.info(
        "Tracker entry saved",
        extra=safe_tracker_log_context(
            tracker,
            record_date=rec_date.isoformat(),
            created_new=created_new,
        ),
    )
    db.commit()
    db.refresh(entry_row)
    return _to_entry_read(entry_row), created_new


def list_entries(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = 100,
    cursor: str | None = None,
) -> PaginatedEntriesRead:
    _get_tracker_or_404(db, user_id, tracker_id)
    offset = 0
    if cursor:
        try:
            offset = max(0, int(cursor))
        except ValueError:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                code="VALIDATION_ERROR",
                message="Invalid pagination cursor.",
            ) from None
    rows = repository.list_entries(
        db,
        user_id,
        tracker_id,
        from_date=from_date,
        to_date=to_date,
        limit=limit + 1,
        offset=offset,
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    return PaginatedEntriesRead(
        items=[_to_entry_read(r) for r in page],
        next_cursor=str(offset + limit) if has_more else None,
    )


def update_entry(
    db: Session,
    user_id: uuid.UUID,
    entry_id: uuid.UUID,
    payload: TrackerEntryUpdate,
) -> TrackerEntryRead:
    entry = repository.get_entry_by_id(db, user_id, entry_id)
    if entry is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ENTRY_NOT_FOUND",
            message="Entry not found.",
        )
    if entry.version != payload.version:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="VERSION_CONFLICT",
            message="Entry was updated elsewhere. Reload and try again.",
            details={"expected_version": payload.version, "actual_version": entry.version},
        )
    tracker = _get_tracker_or_404(db, user_id, entry.tracker_id)
    fields = repository.list_fields_for_tracker(db, user_id, tracker.id, include_archived=True)
    specs = [_to_field_spec(f) for f in fields]
    old_date = entry.record_date

    # Re-evaluate observed_value strictly against frozen entry.target_snapshot_json (ARD-15)
    frozen_snapshot = (
        dict(entry.target_snapshot_json)
        if entry.target_snapshot_json is not None
        else build_frozen_target_snapshot(tracker.tracking_mode, tracker.target_config_json)
    )
    if payload.values_json is not None:
        values_clean, prim_num, prim_bool, ratio, status_key = _prepare_entry_payload(
            tracker=tracker,
            specs=specs,
            raw_values=payload.values_json,
            snapshot=frozen_snapshot,
            existing_values=dict(entry.values_json or {}),
            is_patch=True,
        )
        entry.values_json = values_clean
        entry.primary_numeric_value = prim_num
        entry.primary_boolean_value = prim_bool
        entry.completion_ratio = ratio
        entry.computed_status_key = status_key

    if payload.occurred_at_utc is not None:
        entry.occurred_at_utc = payload.occurred_at_utc.astimezone(UTC)
    if payload.record_date is not None:
        entry.record_date = payload.record_date
    if "status_override_key" in payload.model_fields_set:
        entry.status_override_key = payload.status_override_key
    if "notes" in payload.model_fields_set:
        entry.notes = payload.notes

    entry.version += 1
    entry.updated_at_utc = utc_now()
    db.flush()

    # Cross-date edit dual recompute (ARD-15)
    summary_service.recompute_daily_summary(db, user_id, tracker.id, old_date, commit=False)
    scoring_service.on_tracker_activity_changed(db, user_id, tracker.id, old_date)
    if entry.record_date != old_date:
        summary_service.recompute_daily_summary(
            db, user_id, tracker.id, entry.record_date, commit=False
        )
        scoring_service.on_tracker_activity_changed(db, user_id, tracker.id, entry.record_date)
    db.commit()
    db.refresh(entry)
    return _to_entry_read(entry)


def delete_entry(db: Session, user_id: uuid.UUID, entry_id: uuid.UUID) -> None:
    entry = repository.get_entry_by_id(db, user_id, entry_id)
    if entry is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ENTRY_NOT_FOUND",
            message="Entry not found.",
        )
    tracker_id = entry.tracker_id
    rec_date = entry.record_date
    db.delete(entry)
    db.flush()
    # Final-entry delete resets summary while preserving manual marks / exemptions (ARD-15)
    summary_service.recompute_daily_summary(db, user_id, tracker_id, rec_date, commit=False)
    scoring_service.on_tracker_activity_changed(db, user_id, tracker_id, rec_date)
    db.commit()


def get_tracker_aggregations(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    *,
    period: str,
    from_date: date,
    to_date: date,
    fields_param: str | None = None,
    aggregation: str | None = None,
    group_by_field_key: str | None = None,
) -> dict[str, Any]:
    tracker = _get_tracker_or_404(db, user_id, tracker_id)
    _tz, week_start_day = _user_timezone(db, user_id)
    fields = repository.list_fields_for_tracker(db, user_id, tracker_id, include_archived=True)
    specs = [_to_field_spec(f) for f in fields]
    entries = repository.list_entries_in_range_asc(db, user_id, tracker_id, from_date, to_date)
    entry_records = [
        EntryRecord(
            record_date=e.record_date,
            values_json=e.values_json,
            primary_boolean_value=e.primary_boolean_value,
            occurred_at_sort=e.occurred_at_utc.isoformat(),
        )
        for e in entries
    ]
    field_keys = [k.strip() for k in fields_param.split(",") if k.strip()] if fields_param else None
    result = compute_tracker_aggregations(
        entries=entry_records,
        fields=specs,
        tracking_mode=tracker.tracking_mode,
        period=period,
        from_date=from_date,
        to_date=to_date,
        week_start_day=week_start_day,
        field_keys=field_keys,
        aggregation_override=aggregation,
        group_by_field_key=group_by_field_key,
    )
    result["tracker_id"] = str(tracker.id)
    result["tracking_mode"] = tracker.tracking_mode
    return result
