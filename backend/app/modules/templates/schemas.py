"""Pydantic schemas for system starter & user custom tracker templates."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.workspaces.constants import is_valid_icon

TemplateScope = Literal["system_starter", "user_custom"]


class TemplateRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None
    template_key: str
    scope: TemplateScope
    name: str
    description: str | None
    icon: str
    suggested_workspace_name: str | None
    definition_json: dict[str, Any]
    is_archived: bool
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int


class SaveAsTemplateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tracker_id: uuid.UUID
    template_key: str | None = Field(default=None, min_length=2, max_length=64)
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=400)
    icon: str | None = None
    suggested_workspace_name: str | None = Field(default=None, max_length=80)

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned

    @field_validator("icon")
    @classmethod
    def check_icon(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_icon(value):
            raise ValueError("icon is not in the supported Lucide icon allowlist")
        return value


class InstantiateTemplateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workspace_id: uuid.UUID | None = None
    create_suggested_workspace: bool = False
    category_id: uuid.UUID | None = None
    name_override: str | None = Field(default=None, min_length=1, max_length=100)
    visibility: Literal["standard", "private"] = "standard"
