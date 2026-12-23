"""Domain service for system starter and user custom tracker templates."""

import re
import uuid
from decimal import Decimal
from typing import Any

from fastapi import status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezones import utc_now
from app.modules.templates import repository
from app.modules.templates.models import TrackerTemplate
from app.modules.templates.schemas import (
    InstantiateTemplateRequest,
    SaveAsTemplateRequest,
    TemplateRead,
)
from app.modules.trackers import service as trackers_service
from app.modules.trackers.schemas import TrackerCreate, TrackerFieldCreate, TrackerRead
from app.modules.workspaces import service as workspaces_service
from app.modules.workspaces.constants import RESERVED_CORE_SLUGS
from app.modules.workspaces.models import Workspace


def _to_read(row: TrackerTemplate) -> TemplateRead:
    return TemplateRead(
        id=row.id,
        user_id=row.user_id,
        template_key=row.template_key,
        scope=row.scope,  # type: ignore[arg-type]
        name=row.name,
        description=row.description,
        icon=row.icon,
        suggested_workspace_name=row.suggested_workspace_name,
        definition_json=dict(row.definition_json or {}),
        is_archived=row.is_archived,
        created_at_utc=row.created_at_utc,
        updated_at_utc=row.updated_at_utc,
        version=row.version,
    )


def _slugify(name: str) -> str:
    raw = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    # Preserve reserved core slugs verbatim (including 1-char "w") so validation rejects them.
    if raw in RESERVED_CORE_SLUGS:
        return raw
    if len(raw) < 2:
        return f"workspace-{uuid.uuid4().hex[:6]}"
    return raw[:72]


def _keyify(name: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", name.strip().lower()).strip("_")
    if not s:
        s = uuid.uuid4().hex[:8]
    return f"user.{s[:55]}"


def list_templates(
    db: Session,
    user_id: uuid.UUID,
    *,
    scope: str | None = None,
    include_archived: bool = False,
) -> list[TemplateRead]:
    if scope is not None and scope not in ("system_starter", "user_custom"):
        raise AppError(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="scope must be 'system_starter' or 'user_custom'.",
        )
    return [
        _to_read(r)
        for r in repository.list_templates(
            db, user_id, scope=scope, include_archived=include_archived
        )
    ]


def save_tracker_as_template(
    db: Session,
    user_id: uuid.UUID,
    payload: SaveAsTemplateRequest,
) -> TemplateRead:
    """Save tracker schema/config defaults as a reusable template — zero personal entries."""
    tracker = trackers_service.get_tracker(db, user_id, payload.tracker_id)
    template_key = (
        payload.template_key.strip().lower() if payload.template_key else _keyify(payload.name)
    )
    if repository.get_user_template_by_key(db, user_id, template_key) is not None:
        template_key = f"{template_key[:54]}_{uuid.uuid4().hex[:6]}"

    definition_fields: list[dict[str, Any]] = [
        {
            "field_key": f.field_key,
            "label": f.label,
            "field_type": f.field_type,
            "unit": f.unit,
            "is_required": f.is_required,
            "is_primary_metric": f.is_primary_metric,
            "aggregation_mode": f.aggregation_mode,
            "default_value_json": f.default_value_json,
            "validation_json": f.validation_json,
            "sort_order": f.sort_order,
        }
        for f in tracker.fields
        if not f.is_archived
        and not trackers_service.is_system_managed_field(tracker.tracking_mode, f.field_key)
    ]
    definition_json: dict[str, Any] = {
        "entry_mode": tracker.entry_mode,
        "tracking_mode": tracker.tracking_mode,
        "target_config_json": tracker.target_config_json,
        "schedule_json": tracker.schedule_json,
        "status_config_json": tracker.status_config_json,
        "show_in_calendar": tracker.show_in_calendar,
        "visibility": "standard",
        "rating_enabled": False,
        "rating_config_json": tracker.rating_config_json,
        "scoring_enabled": False,
        "scoring_weight": str(tracker.scoring_weight),
        "scoring_rule_type": tracker.scoring_rule_type,
        "scoring_config_json": tracker.scoring_config_json,
        "connector_key": tracker.connector_key,
        "fields": definition_fields,
    }
    now = utc_now()
    row = TrackerTemplate(
        id=uuid.uuid4(),
        user_id=user_id,
        template_key=template_key,
        scope="user_custom",
        name=payload.name,
        description=payload.description,
        icon=payload.icon or tracker.icon,
        suggested_workspace_name=payload.suggested_workspace_name,
        definition_json=definition_json,
        is_archived=False,
        created_at_utc=now,
        updated_at_utc=now,
        version=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_read(row)


def instantiate_template(
    db: Session,
    user_id: uuid.UUID,
    template_id: uuid.UUID,
    payload: InstantiateTemplateRequest,
) -> TrackerRead:
    tmpl = repository.get_template_for_user(db, user_id, template_id)
    if tmpl is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TEMPLATE_NOT_FOUND",
            message="Template not found.",
        )

    workspace_id = payload.workspace_id
    if (
        workspace_id is None
        and payload.create_suggested_workspace
        and tmpl.suggested_workspace_name
    ):
        slug = workspaces_service.validate_workspace_slug(_slugify(tmpl.suggested_workspace_name))
        existing_ws = workspaces_service.get_workspace_by_slug(db, user_id, slug)
        if existing_ws is not None:
            workspace_id = existing_ws.id
        else:
            now = utc_now()
            new_ws = Workspace(
                id=uuid.uuid4(),
                user_id=user_id,
                slug=slug,
                name=tmpl.suggested_workspace_name[:80],
                icon=tmpl.icon,
                color_token="indigo",
                sort_order=0,
                is_archived=False,
                created_at_utc=now,
                updated_at_utc=now,
                version=1,
            )
            db.add(new_ws)
            db.flush()
            workspace_id = new_ws.id

    defn = dict(tmpl.definition_json or {})
    raw_fields = defn.get("fields", [])
    fields_payload = [
        TrackerFieldCreate(
            field_key=str(f["field_key"]),
            label=str(f["label"]),
            field_type=f["field_type"],
            unit=f.get("unit"),
            is_required=bool(f.get("is_required", False)),
            is_primary_metric=bool(f.get("is_primary_metric", False)),
            aggregation_mode=f.get("aggregation_mode", "sum"),
            default_value_json=f.get("default_value_json"),
            validation_json=dict(f.get("validation_json") or {}),
            sort_order=int(f.get("sort_order", idx)),
        )
        for idx, f in enumerate(raw_fields)
    ]

    create_req = TrackerCreate(
        workspace_id=workspace_id,
        category_id=payload.category_id,
        template_key=tmpl.template_key,
        name=(payload.name_override or tmpl.name).strip(),
        description=tmpl.description,
        icon=tmpl.icon,
        color_token="indigo",
        entry_mode=defn.get("entry_mode", "single_daily"),
        tracking_mode=defn.get("tracking_mode", "manual_input"),
        target_config_json=defn.get("target_config_json"),
        schedule_json=dict(defn.get("schedule_json") or {"type": "daily"}),
        status_config_json=defn.get("status_config_json"),
        show_in_calendar=bool(defn.get("show_in_calendar", True)),
        visibility=payload.visibility,
        rating_enabled=False,
        rating_config_json=defn.get("rating_config_json"),
        scoring_enabled=False,
        scoring_weight=Decimal(str(defn.get("scoring_weight", "10.00"))),
        scoring_rule_type=defn.get("scoring_rule_type"),
        scoring_config_json=defn.get("scoring_config_json"),
        connector_key=defn.get("connector_key"),
        fields=fields_payload,
    )
    created = trackers_service.create_tracker(db, user_id, create_req, commit=False)
    db.commit()
    return trackers_service.get_tracker(db, user_id, created.id)


def archive_template(
    db: Session,
    user_id: uuid.UUID,
    template_id: uuid.UUID,
) -> TemplateRead:
    tmpl = repository.get_template_for_user(db, user_id, template_id)
    if tmpl is None:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TEMPLATE_NOT_FOUND",
            message="Template not found.",
        )
    if tmpl.scope == "system_starter":
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="SYSTEM_TEMPLATE_READONLY",
            message="System starter templates cannot be modified or archived.",
        )
    tmpl.is_archived = True
    tmpl.version += 1
    tmpl.updated_at_utc = utc_now()
    db.commit()
    db.refresh(tmpl)
    return _to_read(tmpl)
