"""Pydantic schemas for workspaces and 1-level categories (ARD-03, ARD-14)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.workspaces.constants import (
    SLUG_RE,
    is_valid_color_token,
    is_valid_icon,
    normalize_slug,
)


class WorkspaceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=80)
    slug: str = Field(..., min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=280)
    icon: str = "folder"
    color_token: str = "indigo"
    sort_order: int = Field(default=0, ge=0, le=10000)

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned

    @field_validator("slug")
    @classmethod
    def check_slug(cls, value: str) -> str:
        normalized = normalize_slug(value)
        if not SLUG_RE.match(normalized):
            raise ValueError("slug must contain lowercase letters, digits, and single hyphens only")
        return normalized

    @field_validator("icon")
    @classmethod
    def check_icon(cls, value: str) -> str:
        if not is_valid_icon(value):
            raise ValueError("icon is not in the supported Lucide icon allowlist")
        return value

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str) -> str:
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class WorkspaceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=80)
    slug: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=280)
    icon: str | None = None
    color_token: str | None = None
    sort_order: int | None = Field(default=None, ge=0, le=10000)

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned

    @field_validator("slug")
    @classmethod
    def check_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = normalize_slug(value)
        if not SLUG_RE.match(normalized):
            raise ValueError("slug must contain lowercase letters, digits, and single hyphens only")
        return normalized

    @field_validator("icon")
    @classmethod
    def check_icon(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_icon(value):
            raise ValueError("icon is not in the supported Lucide icon allowlist")
        return value

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class WorkspaceRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    slug: str
    name: str
    description: str | None
    icon: str
    color_token: str
    sort_order: int
    is_archived: bool
    tracker_count: int = 0
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int


class ReorderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ordered_ids: list[uuid.UUID] = Field(..., min_length=1, max_length=200)


class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=80)
    parent_category_id: uuid.UUID | None = None
    icon: str = "tag"
    color_token: str = "slate"
    sort_order: int = Field(default=0, ge=0, le=10000)

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned

    @field_validator("icon")
    @classmethod
    def check_icon(cls, value: str) -> str:
        if not is_valid_icon(value):
            raise ValueError("icon is not in the supported Lucide icon allowlist")
        return value

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str) -> str:
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class CategoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=80)
    parent_category_id: uuid.UUID | None = None
    icon: str | None = None
    color_token: str | None = None
    sort_order: int | None = Field(default=None, ge=0, le=10000)

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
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

    @field_validator("color_token")
    @classmethod
    def check_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not is_valid_color_token(value):
            raise ValueError("color_token must be an allowed token name or #RRGGBB hex")
        return value


class CategoryRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    workspace_id: uuid.UUID
    parent_category_id: uuid.UUID | None
    name: str
    icon: str
    color_token: str
    sort_order: int
    is_archived: bool
    created_at_utc: datetime
    updated_at_utc: datetime
    version: int
