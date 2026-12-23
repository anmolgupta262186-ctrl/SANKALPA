"""Domain service for Scoring v2.0.0, formula versioning, immutability & breakdown APIs."""

import uuid
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.models.daily_record import DailyRecord
from app.modules.scoring import repository
from app.modules.scoring.engine import (
    DailyScoreComputation,
    EntryData,
    TrackerDayInput,
    compute_consistency_index_14d,
    compute_daily_score,
)
from app.modules.scoring.models import (
    DailyScore,
    ScoringFormulaVersion,
    TrackerScoreSnapshot,
)
from app.modules.scoring.schemas import (
    DailyScoreRead,
    FormulaVersionCreate,
    FormulaVersionRead,
    GroupScoreSummaryRead,
    RecalculateRequest,
    RecalculateResponse,
    TrackerScoreSnapshotRead,
    ValidateScoringRuleRequest,
    ValidateScoringRuleResponse,
)
from app.modules.scoring.validator import validate_custom_formula_rubric, validate_scoring_rule
from app.modules.settings import repository as settings_repository
from app.modules.settings.models import UserSettings
from app.modules.trackers.models import Tracker, TrackerEntry, TrackerField
from app.modules.trackers.status_resolver import is_tracker_scheduled
from app.modules.trackers.validator import FieldSpec
from app.modules.workspaces.models import TrackerCategory, Workspace

MAX_RECALC_DAYS = 400
MASKED_PRIVATE_NAME = "Private Tracker (opted in)"


def _is_formula_visible_to_user(row: ScoringFormulaVersion, user_id: uuid.UUID) -> bool:
    owner = (row.rubric_definition_json or {}).get("owner_user_id")
    return owner is None or str(owner) == str(user_id)


def _formula_to_read(row: ScoringFormulaVersion, active_version: str) -> FormulaVersionRead:
    rubric = dict(row.rubric_definition_json or {})
    is_system = "owner_user_id" not in rubric
    # Never expose owner_user_id internally if desired (or fine since filtered)
    rubric.pop("owner_user_id", None)
    return FormulaVersionRead(
        version=row.version,
        name=row.name,
        description=row.description,
        rubric_definition_json=rubric,
        is_system=is_system,
        is_active=(row.version == active_version),
        is_deprecated=row.is_deprecated,
        released_at_utc=row.released_at_utc,
    )


def _get_user_settings(db: Session, user_id: uuid.UUID) -> UserSettings | None:
    return settings_repository.get_by_user_id(db, user_id)


def get_accessible_formula_or_none(
    db: Session, user_id: uuid.UUID, version: str
) -> ScoringFormulaVersion | None:
    row = repository.get_formula_version(db, version)
    if row is None or not _is_formula_visible_to_user(row, user_id):
        return None
    return row


def _resolve_effective_formula(
    db: Session,
    user_id: uuid.UUID,
    settings_row: UserSettings | None,
    requested_version: str | None = None,
) -> tuple[ScoringFormulaVersion, str, Decimal, bool, int, int, dict[str, Decimal]]:
    """Resolve active formula version and declarative evaluation parameters."""
    if requested_version is not None:
        formula = get_accessible_formula_or_none(db, user_id, requested_version)
        if formula is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="FORMULA_VERSION_NOT_FOUND",
                message=f"Scoring formula version '{requested_version}' not found.",
            )
    else:
        active_ver = settings_row.active_formula_version if settings_row else "v2.0.0"
        # Legacy v1.0.0 stays preserved untouched; v2 engine runs v2.0.0 for opted-in trackers.
        effective_ver = "v2.0.0" if active_ver == "v1.0.0" else active_ver
        formula = get_accessible_formula_or_none(db, user_id, effective_ver)
        if formula is None:
            formula = repository.get_formula_version(db, "v2.0.0")
        if formula is None:
            raise AppError(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="MISSING_FORMULA_V2",
                message="System scoring formula v2.0.0 is missing.",
            )

    # If caller explicitly requested v1.0.0, evaluate with v1 equal-policy metadata linked to v1.0.0
    rubric = dict(formula.rubric_definition_json or {})
    if formula.version in ("v1.0.0", "v2.0.0"):
        missing_policy = (
            settings_row.scoring_missing_policy
            if settings_row is not None
            else str(rubric.get("default_missing_policy", "normalize_active"))
        )
        min_coverage = (
            Decimal(str(settings_row.scoring_min_coverage_pct))
            if settings_row is not None
            else Decimal(str(rubric.get("default_min_coverage_pct", "50.00")))
        )
    else:
        missing_policy = str(
            rubric.get(
                "default_missing_policy",
                settings_row.scoring_missing_policy if settings_row else "normalize_active",
            )
        )
        min_coverage = Decimal(
            str(
                rubric.get(
                    "default_min_coverage_pct",
                    settings_row.scoring_min_coverage_pct if settings_row else "50.00",
                )
            )
        )

    include_partial = bool(
        rubric.get("include_partial", rubric.get("include_partial_categories", True))
    )
    window_days = int(rubric.get("consistency_window_days", 14))
    min_valid_days = int(rubric.get("consistency_min_valid_days", 5))
    raw_overrides = rubric.get("tracker_weight_overrides") or {}
    weight_overrides: dict[str, Decimal] = {}
    if isinstance(raw_overrides, dict):
        for k, v in raw_overrides.items():
            try:
                weight_overrides[str(k)] = Decimal(str(v))
            except Exception:
                continue
    return (
        formula,
        missing_policy,
        min_coverage,
        include_partial,
        window_days,
        min_valid_days,
        weight_overrides,
    )


def list_formulas(db: Session, user_id: uuid.UUID) -> list[FormulaVersionRead]:
    settings_row = _get_user_settings(db, user_id)
    active_ver = settings_row.active_formula_version if settings_row else "v1.0.0"
    rows = repository.list_formula_versions(db)
    return [
        _formula_to_read(r, active_ver) for r in rows if _is_formula_visible_to_user(r, user_id)
    ]


def create_formula_version(
    db: Session, user_id: uuid.UUID, payload: FormulaVersionCreate
) -> FormulaVersionRead:
    existing = repository.get_formula_version(db, payload.version)
    if existing is not None:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="FORMULA_VERSION_EXISTS",
            message=(
                f"Formula version '{payload.version}' already exists. "
                "Formula versions are immutable — choose a new version number."
            ),
        )
    rubric = validate_custom_formula_rubric(payload.rubric_definition_json)
    # Verify any tracker_weight_overrides belong to this user
    overrides = rubric.get("tracker_weight_overrides") or {}
    if overrides:
        t_ids: list[uuid.UUID] = []
        for raw_tid in overrides:
            try:
                t_ids.append(uuid.UUID(raw_tid))
            except ValueError as exc:
                raise AppError(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    code="VALIDATION_ERROR",
                    message=f"Invalid tracker UUID in tracker_weight_overrides: {raw_tid}",
                ) from exc
        owned = set(
            db.scalars(
                select(Tracker.id).where(Tracker.user_id == user_id, Tracker.id.in_(t_ids))
            ).all()
        )
        if len(owned) != len(set(t_ids)):
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TRACKER_NOT_FOUND",
                message="One or more trackers in tracker_weight_overrides were not found.",
            )

    rubric["owner_user_id"] = str(user_id)
    row = ScoringFormulaVersion(
        version=payload.version,
        name=payload.name,
        description=payload.description,
        rubric_definition_json=rubric,
        is_deprecated=False,
        released_at_utc=utc_now(),
    )
    db.add(row)

    settings_row = _get_user_settings(db, user_id)
    if payload.activate and settings_row is not None:
        settings_row.active_formula_version = row.version
        settings_row.version += 1
        settings_row.updated_at_utc = utc_now()

    db.commit()
    db.refresh(row)
    active_ver = settings_row.active_formula_version if settings_row else row.version
    return _formula_to_read(row, active_ver)


def activate_formula_version(db: Session, user_id: uuid.UUID, version: str) -> FormulaVersionRead:
    formula = get_accessible_formula_or_none(db, user_id, version)
    if formula is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="FORMULA_VERSION_NOT_FOUND",
            message=f"Scoring formula version '{version}' not found.",
        )
    settings_row = _get_user_settings(db, user_id)
    if settings_row is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="SETTINGS_NOT_FOUND",
            message="User settings not found.",
        )
    # Forward-only activation: NEVER silently rewrites historical daily_scores!
    settings_row.active_formula_version = formula.version
    settings_row.version += 1
    settings_row.updated_at_utc = utc_now()
    db.commit()
    db.refresh(formula)
    return _formula_to_read(formula, settings_row.active_formula_version)


def detect_scoring_overlap_warnings(
    db: Session,
    user_id: uuid.UUID,
    *,
    exclude_tracker_id: uuid.UUID | None = None,
    template_key: str | None = None,
    connector_key: str | None = None,
) -> list[str]:
    warnings: list[str] = []
    if not template_key and not connector_key:
        return warnings
    stmt = select(Tracker).where(
        Tracker.user_id == user_id,
        Tracker.scoring_enabled.is_(True),
        Tracker.is_archived.is_(False),
    )
    if exclude_tracker_id is not None:
        stmt = stmt.where(Tracker.id != exclude_tracker_id)
    others = list(db.scalars(stmt).all())
    for other in others:
        if template_key and other.template_key == template_key:
            label = "Private tracker" if other.visibility == "private" else other.name
            warnings.append(
                f"Another opted-in tracker ('{label}') shares template_key '{template_key}'. "
                "Verify you are not double-counting the same habit."
            )
        if connector_key and other.connector_key == connector_key:
            label = "Private tracker" if other.visibility == "private" else other.name
            warnings.append(
                f"Another opted-in tracker ('{label}') shares connector_key '{connector_key}'. "
                "Verify you are not double-counting telemetry."
            )
    return warnings


def validate_rule_preview(
    db: Session,
    user_id: uuid.UUID,
    payload: ValidateScoringRuleRequest,
) -> ValidateScoringRuleResponse:
    fields: list[FieldSpec] = []
    tracking_mode = payload.tracking_mode
    template_key: str | None = None
    connector_key: str | None = None

    if payload.tracker_id is not None:
        tracker = db.scalar(
            select(Tracker).where(Tracker.user_id == user_id, Tracker.id == payload.tracker_id)
        )
        if tracker is None:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TRACKER_NOT_FOUND",
                message="Tracker not found.",
            )
        tracking_mode = tracker.tracking_mode  # type: ignore[assignment]
        template_key = tracker.template_key
        connector_key = tracker.connector_key
        f_rows = db.scalars(
            select(TrackerField).where(
                TrackerField.user_id == user_id,
                TrackerField.tracker_id == tracker.id,
                TrackerField.is_archived.is_(False),
            )
        ).all()
        fields = [
            FieldSpec(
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
            for f in f_rows
        ]

    normalized = validate_scoring_rule(
        payload.scoring_rule_type,
        payload.scoring_config_json,
        tracking_mode=tracking_mode,
        fields=fields,
    )
    overlaps = detect_scoring_overlap_warnings(
        db,
        user_id,
        exclude_tracker_id=payload.tracker_id,
        template_key=template_key,
        connector_key=connector_key,
    )

    preview_score: str | None = None
    preview_status: str | None = None
    preview_expl: str | None = None
    if payload.test_values is not None:
        from app.modules.scoring.engine import evaluate_tracker_day

        prim_bool: bool | None = (
            bool(payload.test_values["achieved"])
            if tracking_mode == "yes_no" and isinstance(payload.test_values.get("achieved"), bool)
            else None
        )
        res = evaluate_tracker_day(
            TrackerDayInput(
                tracker_id=payload.tracker_id or uuid.uuid4(),
                tracker_name="Preview",
                tracking_mode=tracking_mode,
                visibility="standard",
                workspace_id=None,
                workspace_name=None,
                category_id=None,
                category_name=None,
                weight=Decimal("10.00"),
                rule_type=payload.scoring_rule_type,
                scoring_config_json=normalized,
                fields=fields,
                is_scheduled=True,
                is_exempt=False,
                entries=[
                    EntryData(
                        values_json=payload.test_values,
                        primary_boolean_value=prim_bool,
                        occurred_at_sort="2026-12-23T00:00:00Z",
                    )
                ],
            )
        )
        preview_score = f"{res.score:.2f}" if res.score is not None else None
        preview_status = res.data_status
        preview_expl = str(res.inputs_snapshot_json.get("explanation") or "")

    return ValidateScoringRuleResponse(
        valid=True,
        normalized_config=normalized,
        preview_score=preview_score,
        preview_status=preview_status,
        preview_explanation=preview_expl,
        overlap_warnings=overlaps,
    )


def _mask_snapshot_read(
    snap: TrackerScoreSnapshot,
    *,
    hide_private: bool,
    live_private_ids: set[uuid.UUID] | None = None,
) -> TrackerScoreSnapshotRead:
    inputs = dict(snap.inputs_snapshot_json or {})
    is_priv = bool(inputs.get("is_private", False)) or (
        snap.tracker_id is not None
        and live_private_ids is not None
        and snap.tracker_id in live_private_ids
    )
    name = MASKED_PRIVATE_NAME if (hide_private and is_priv) else snap.tracker_name_snapshot
    if hide_private and is_priv:
        # Redact private field inputs / explanations when hide_private_mode is enabled
        inputs = {
            "is_private": True,
            "explanation": "Private tracker (hidden while Hide Private Mode is on).",
        }
    return TrackerScoreSnapshotRead(
        id=snap.id,
        tracker_id=None if (hide_private and is_priv) else snap.tracker_id,
        tracker_name_snapshot=name,
        weight_snapshot=snap.weight_snapshot,
        rule_type_snapshot=snap.rule_type_snapshot,
        score=snap.score,
        data_status=snap.data_status,  # type: ignore[arg-type]
        inputs_snapshot_json=inputs,
    )


def _persisted_to_read(
    db: Session,
    user_id: uuid.UUID,
    row: DailyScore,
    *,
    hide_private: bool,
) -> DailyScoreRead:
    snaps = repository.list_snapshots_for_daily_score(db, user_id, row.id)
    live_private_ids: set[uuid.UUID] = set()
    if hide_private:
        snap_tids = {s.tracker_id for s in snaps if s.tracker_id is not None}
        if snap_tids:
            live_private_ids = set(
                db.scalars(
                    select(Tracker.id).where(
                        Tracker.user_id == user_id,
                        Tracker.id.in_(snap_tids),
                        Tracker.visibility == "private",
                    )
                ).all()
            )
    cfg_snap = dict(row.config_snapshot_json or {})
    ws_sums = [GroupScoreSummaryRead(**g) for g in cfg_snap.get("workspace_summaries", [])]
    cat_sums = [GroupScoreSummaryRead(**g) for g in cfg_snap.get("category_summaries", [])]
    partial_count = sum(1 for s in snaps if s.data_status == "partial")
    return DailyScoreRead(
        id=row.id,
        persisted=True,
        record_date=row.record_date,
        formula_version=row.formula_version,
        total_score=row.total_score,
        coverage_pct=row.coverage_pct,
        min_coverage_pct_snapshot=row.min_coverage_pct_snapshot,
        active_trackers_count=row.active_trackers_count,
        scheduled_scored_count=row.scheduled_scored_count,
        partial_count=partial_count,
        opted_in_trackers_count=len(snaps),
        is_valid_day=row.is_valid_day,
        output_quality_index=row.output_quality_index,
        consistency_index_14d=row.consistency_index_14d,
        missing_policy_used=row.missing_policy_used,
        config_snapshot_json=cfg_snap,
        workspace_summaries=ws_sums,
        category_summaries=cat_sums,
        tracker_snapshots=[
            _mask_snapshot_read(s, hide_private=hide_private, live_private_ids=live_private_ids)
            for s in snaps
        ],
        is_current=row.is_current,
        computed_at_utc=row.computed_at_utc,
    )


def _computation_to_read(
    comp: DailyScoreComputation,
    consistency_14d: Decimal | None,
    *,
    hide_private: bool,
) -> DailyScoreRead:
    snap_reads: list[TrackerScoreSnapshotRead] = []
    partial_count = 0
    for r in comp.tracker_results:
        if r.data_status == "partial":
            partial_count += 1
        inputs = dict(r.inputs_snapshot_json)
        is_priv = bool(inputs.get("is_private", False))
        name = MASKED_PRIVATE_NAME if (hide_private and is_priv) else r.tracker_name
        if hide_private and is_priv:
            inputs = {
                "is_private": True,
                "explanation": "Private tracker (hidden while Hide Private Mode is on).",
            }
        snap_reads.append(
            TrackerScoreSnapshotRead(
                id=None,
                tracker_id=None if (hide_private and is_priv) else r.tracker_id,
                tracker_name_snapshot=name,
                weight_snapshot=r.weight,
                rule_type_snapshot=r.rule_type,
                score=r.score,
                data_status=r.data_status,  # type: ignore[arg-type]
                inputs_snapshot_json=inputs,
            )
        )
    return DailyScoreRead(
        id=None,
        persisted=False,
        record_date=comp.record_date,
        formula_version=comp.formula_version,
        total_score=comp.total_score,
        coverage_pct=comp.coverage_pct,
        min_coverage_pct_snapshot=comp.min_coverage_pct_snapshot,
        active_trackers_count=comp.active_trackers_count,
        scheduled_scored_count=comp.scheduled_scored_count,
        partial_count=partial_count,
        opted_in_trackers_count=len(comp.tracker_results),
        is_valid_day=comp.is_valid_day,
        output_quality_index=comp.output_quality_index,
        consistency_index_14d=consistency_14d,
        missing_policy_used=comp.missing_policy_used,
        config_snapshot_json=comp.config_snapshot_json,
        workspace_summaries=[
            GroupScoreSummaryRead(
                group_id=g.group_id,
                group_name=g.group_name,
                score=f"{g.score:.2f}" if g.score is not None else None,
                coverage_pct=f"{g.coverage_pct:.2f}",
                active_count=g.active_count,
                scheduled_count=g.scheduled_count,
                is_valid=g.is_valid,
            )
            for g in comp.workspace_summaries
        ],
        category_summaries=[
            GroupScoreSummaryRead(
                group_id=g.group_id,
                group_name=g.group_name,
                score=f"{g.score:.2f}" if g.score is not None else None,
                coverage_pct=f"{g.coverage_pct:.2f}",
                active_count=g.active_count,
                scheduled_count=g.scheduled_count,
                is_valid=g.is_valid,
            )
            for g in comp.category_summaries
        ],
        tracker_snapshots=snap_reads,
        is_current=True,
        computed_at_utc=None,
    )


def _evaluate_date(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    *,
    formula_version: str | None = None,
) -> tuple[DailyScoreComputation, Decimal | None, bool]:
    settings_row = _get_user_settings(db, user_id)
    hide_private = bool(settings_row.hide_private_mode) if settings_row else False
    (
        formula,
        missing_policy,
        min_cov,
        include_partial,
        window_days,
        min_valid_days,
        weight_overrides,
    ) = _resolve_effective_formula(db, user_id, settings_row, requested_version=formula_version)

    opted_trackers = list(
        db.scalars(
            select(Tracker)
            .where(
                Tracker.user_id == user_id,
                Tracker.scoring_enabled.is_(True),
                Tracker.is_archived.is_(False),
            )
            .order_by(Tracker.scoring_weight.desc(), Tracker.name.asc())
        ).all()
    )
    t_ids = [t.id for t in opted_trackers]
    ws_ids = {t.workspace_id for t in opted_trackers if t.workspace_id is not None}
    cat_ids = {t.category_id for t in opted_trackers if t.category_id is not None}

    ws_map: dict[uuid.UUID, str] = {}
    if ws_ids:
        for ws in db.scalars(
            select(Workspace).where(Workspace.user_id == user_id, Workspace.id.in_(ws_ids))
        ).all():
            ws_map[ws.id] = ws.name

    cat_map: dict[uuid.UUID, str] = {}
    if cat_ids:
        for cat in db.scalars(
            select(TrackerCategory).where(
                TrackerCategory.user_id == user_id, TrackerCategory.id.in_(cat_ids)
            )
        ).all():
            cat_map[cat.id] = cat.name

    fields_by_tracker: dict[uuid.UUID, list[FieldSpec]] = defaultdict(list)
    entries_by_tracker: dict[uuid.UUID, list[EntryData]] = defaultdict(list)
    if t_ids:
        for f in db.scalars(
            select(TrackerField).where(
                TrackerField.user_id == user_id,
                TrackerField.tracker_id.in_(t_ids),
            )
        ).all():
            fields_by_tracker[f.tracker_id].append(
                FieldSpec(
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
            )
        for e in db.scalars(
            select(TrackerEntry).where(
                TrackerEntry.user_id == user_id,
                TrackerEntry.tracker_id.in_(t_ids),
                TrackerEntry.record_date == record_date,
            )
        ).all():
            entries_by_tracker[e.tracker_id].append(
                EntryData(
                    values_json=dict(e.values_json or {}),
                    primary_boolean_value=e.primary_boolean_value,
                    occurred_at_sort=e.occurred_at_utc.isoformat(),
                )
            )

    day_flag = db.scalar(
        select(DailyRecord).where(
            DailyRecord.user_id == user_id, DailyRecord.record_date == record_date
        )
    )
    is_exempt = bool(day_flag and (day_flag.is_rest_day or day_flag.is_sick_or_travel_day))

    tracker_inputs = [
        TrackerDayInput(
            tracker_id=t.id,
            tracker_name=t.name,
            tracking_mode=t.tracking_mode,
            visibility=t.visibility,
            workspace_id=t.workspace_id,
            workspace_name=ws_map.get(t.workspace_id) if t.workspace_id else None,
            category_id=t.category_id,
            category_name=cat_map.get(t.category_id) if t.category_id else None,
            weight=t.scoring_weight,
            rule_type=t.scoring_rule_type,
            scoring_config_json=t.scoring_config_json,
            fields=fields_by_tracker.get(t.id, ()),
            is_scheduled=is_tracker_scheduled(t.schedule_json, record_date),
            is_exempt=is_exempt,
            entries=entries_by_tracker.get(t.id, ()),
        )
        for t in opted_trackers
    ]

    comp = compute_daily_score(
        record_date=record_date,
        formula_version=formula.version,
        missing_policy=missing_policy,
        min_coverage_pct=min_cov,
        include_partial=include_partial,
        tracker_inputs=tracker_inputs,
        weight_overrides=weight_overrides,
    )

    # Trailing 14d valid scores (prior window_days - 1 days + today if valid)
    win_start = record_date - timedelta(days=window_days - 1)
    prior_valid = repository.list_trailing_valid_scores(
        db, user_id, win_start, record_date - timedelta(days=1)
    )
    trailing = list(prior_valid)
    if comp.is_valid_day and comp.total_score is not None:
        trailing.append(comp.total_score)
    consistency = compute_consistency_index_14d(
        trailing, window_days=window_days, min_valid_days=min_valid_days
    )
    return comp, consistency, hide_private


def persist_daily_score(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
    *,
    formula_version: str | None = None,
    force_persist: bool = False,
    commit: bool = False,
) -> tuple[DailyScoreRead, bool]:
    """Append an immutable daily_score snapshot, superseding prior is_current row.

    Returns (DailyScoreRead, superseded_prior_row).
    """
    comp, consistency, hide_private = _evaluate_date(
        db, user_id, record_date, formula_version=formula_version
    )
    prior = repository.get_current_daily_score(db, user_id, record_date)

    # Never invent persisted score rows for unlogged days unless explicitly forced or superseding
    if prior is None and comp.active_trackers_count == 0 and not force_persist:
        return _computation_to_read(comp, consistency, hide_private=hide_private), False

    superseded = False
    if prior is not None:
        prior.is_current = False
        superseded = True
        db.flush()

    now = utc_now()
    row = DailyScore(
        id=uuid.uuid4(),
        user_id=user_id,
        record_date=record_date,
        formula_version=comp.formula_version,
        total_score=comp.total_score,
        coverage_pct=comp.coverage_pct,
        min_coverage_pct_snapshot=comp.min_coverage_pct_snapshot,
        active_trackers_count=comp.active_trackers_count,
        scheduled_scored_count=comp.scheduled_scored_count,
        is_valid_day=comp.is_valid_day,
        output_quality_index=comp.output_quality_index,
        consistency_index_14d=consistency,
        missing_policy_used=comp.missing_policy_used,
        config_snapshot_json=comp.config_snapshot_json,
        is_current=True,
        computed_at_utc=now,
    )
    db.add(row)
    db.flush()

    for r in comp.tracker_results:
        db.add(
            TrackerScoreSnapshot(
                id=uuid.uuid4(),
                daily_score_id=row.id,
                user_id=user_id,
                tracker_id=r.tracker_id,
                tracker_name_snapshot=r.tracker_name,
                weight_snapshot=r.weight,
                rule_type_snapshot=r.rule_type,
                score=r.score,
                data_status=r.data_status,
                inputs_snapshot_json=r.inputs_snapshot_json,
            )
        )
    db.flush()
    if row.is_valid_day:
        from app.modules.gamification import service as gamification_service

        gamification_service.on_valid_score_persisted(db, user_id, record_date, row.total_score)
    if commit:
        db.commit()
        db.refresh(row)
    return _persisted_to_read(db, user_id, row, hide_private=hide_private), superseded


def get_daily_score(db: Session, user_id: uuid.UUID, record_date: date) -> DailyScoreRead:
    """Return immutable current snapshot if persisted; otherwise evaluate live (read-only)."""
    settings_row = _get_user_settings(db, user_id)
    hide_private = bool(settings_row.hide_private_mode) if settings_row else False
    existing = repository.get_current_daily_score(db, user_id, record_date)
    if existing is not None:
        return _persisted_to_read(db, user_id, existing, hide_private=hide_private)
    comp, consistency, hide_priv = _evaluate_date(db, user_id, record_date)
    return _computation_to_read(comp, consistency, hide_private=hide_priv)


def get_daily_score_history(
    db: Session, user_id: uuid.UUID, record_date: date
) -> list[DailyScoreRead]:
    settings_row = _get_user_settings(db, user_id)
    hide_private = bool(settings_row.hide_private_mode) if settings_row else False
    rows = repository.list_daily_score_history(db, user_id, record_date)
    return [_persisted_to_read(db, user_id, r, hide_private=hide_private) for r in rows]


def get_scores_in_range(
    db: Session, user_id: uuid.UUID, from_date: date, to_date: date
) -> list[DailyScoreRead]:
    if to_date < from_date:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="to_date must be on or after from_date.",
        )
    if (to_date - from_date).days + 1 > MAX_RECALC_DAYS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Date range cannot exceed {MAX_RECALC_DAYS} days.",
        )
    settings_row = _get_user_settings(db, user_id)
    hide_private = bool(settings_row.hide_private_mode) if settings_row else False
    rows = repository.list_current_scores_in_range(db, user_id, from_date, to_date)
    return [_persisted_to_read(db, user_id, r, hide_private=hide_private) for r in rows]


def recalculate_range(
    db: Session, user_id: uuid.UUID, payload: RecalculateRequest
) -> RecalculateResponse:
    if payload.to_date < payload.from_date:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="to_date must be on or after from_date.",
        )
    span = (payload.to_date - payload.from_date).days + 1
    if span > MAX_RECALC_DAYS:
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message=f"Recalculation range cannot exceed {MAX_RECALC_DAYS} days.",
        )

    settings_row = _get_user_settings(db, user_id)
    formula, *_ = _resolve_effective_formula(
        db, user_id, settings_row, requested_version=payload.formula_version
    )

    # Identify dates with existing snapshots OR entries on opted-in trackers OR exemptions
    existing_dates = {
        r.record_date
        for r in repository.list_current_scores_in_range(
            db, user_id, payload.from_date, payload.to_date
        )
    }
    opted_ids = list(
        db.scalars(
            select(Tracker.id).where(
                Tracker.user_id == user_id,
                Tracker.scoring_enabled.is_(True),
                Tracker.is_archived.is_(False),
            )
        ).all()
    )
    entry_dates: set[date] = set()
    if opted_ids:
        entry_dates = set(
            db.scalars(
                select(TrackerEntry.record_date).where(
                    TrackerEntry.user_id == user_id,
                    TrackerEntry.tracker_id.in_(opted_ids),
                    TrackerEntry.record_date >= payload.from_date,
                    TrackerEntry.record_date <= payload.to_date,
                )
            ).all()
        )
    target_dates = sorted(existing_dates | entry_dates)
    if not target_dates and span == 1:
        # Single-date explicit recalculation still runs read-only check without inventing empty row
        single = get_daily_score(db, user_id, payload.from_date)
        return RecalculateResponse(
            from_date=payload.from_date,
            to_date=payload.to_date,
            formula_version=formula.version,
            recalculated_dates=0,
            superseded_count=0,
            created_count=0,
            scores=[single],
        )

    superseded_count = 0
    created_count = 0
    out_scores: list[DailyScoreRead] = []
    for d in target_dates:
        s_read, superseded = persist_daily_score(
            db,
            user_id,
            d,
            formula_version=formula.version,
            force_persist=(d in existing_dates),
            commit=False,
        )
        if s_read.persisted:
            created_count += 1
        if superseded:
            superseded_count += 1
        out_scores.append(s_read)

    db.commit()
    return RecalculateResponse(
        from_date=payload.from_date,
        to_date=payload.to_date,
        formula_version=formula.version,
        recalculated_dates=len(target_dates),
        superseded_count=superseded_count,
        created_count=created_count,
        scores=out_scores,
    )


def on_tracker_activity_changed(
    db: Session,
    user_id: uuid.UUID,
    tracker_id: uuid.UUID,
    record_date: date,
) -> None:
    """Transactional hook called after entry create/update/delete (caller owns commit)."""
    tracker = db.scalar(select(Tracker).where(Tracker.user_id == user_id, Tracker.id == tracker_id))
    existing = repository.get_current_daily_score(db, user_id, record_date)
    if (tracker is None or not tracker.scoring_enabled) and existing is None:
        return
    persist_daily_score(db, user_id, record_date, force_persist=False, commit=False)


def on_day_flags_changed(
    db: Session,
    user_id: uuid.UUID,
    record_date: date,
) -> None:
    """Transactional hook called after rest/sick/travel flag updates (caller owns commit)."""
    existing = repository.get_current_daily_score(db, user_id, record_date)
    if existing is None:
        return
    persist_daily_score(db, user_id, record_date, force_persist=True, commit=False)
