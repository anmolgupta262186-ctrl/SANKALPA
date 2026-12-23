"""Authenticated HTTP endpoint for portable JSON & CSV ZIP data exports (M6)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.modules.auth.models import User
from app.modules.exports import service
from app.modules.exports.schemas import ExportFormat

router = APIRouter(tags=["exports"])


@router.get("/export")
def export_user_data(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    export_format: Annotated[ExportFormat, Query(alias="format")] = "json",
    include_private: bool = False,
    confirm_private: bool = False,
) -> Response:
    """Download authenticated user's data as Decimal-exact JSON or formula-safe CSV ZIP."""
    payload = service.build_export_payload(
        db,
        current_user,
        include_private=include_private,
        confirm_private=confirm_private,
    )
    service.log_export_summary(
        user_id=current_user.id,
        export_format=export_format,
        include_private=include_private,
        payload=payload,
    )
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")

    if export_format == "json":
        content = service.render_json_bytes(payload)
        return Response(
            content=content,
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="sankalpa-export-{stamp}.json"',
                "Cache-Control": "no-store",
            },
        )

    content = service.render_csv_zip_bytes(payload)
    return Response(
        content=content,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="sankalpa-export-{stamp}.zip"',
            "Cache-Control": "no-store",
        },
    )
