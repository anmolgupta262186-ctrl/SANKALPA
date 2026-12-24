"""Pydantic schemas for online SQLite backup management (M6)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

BackupTrigger = Literal["manual", "scheduled", "pre_restore"]


class BackupRetentionPolicy(BaseModel):
    daily: int
    monthly: int


class BackupRecord(BaseModel):
    filename: str
    created_at_utc: str
    size_bytes: int
    sha256: str
    schema_revision: str | None
    sha256_ok: bool = True
    quick_check_ok: bool
    foreign_key_check_ok: bool
    file_exists: bool = True
    trigger: BackupTrigger
    last_verified_at_utc: str | None = None


class BackupListResponse(BaseModel):
    backup_dir_label: str
    retention: BackupRetentionPolicy
    latest_healthy_at_utc: str | None
    total_size_bytes: int
    backups: list[BackupRecord]
    warning: str | None = None


class BackupCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prune: bool = True


class BackupCreateResponse(BaseModel):
    backup: BackupRecord
    pruned_count: int


class BackupVerifyResponse(BaseModel):
    filename: str
    exists: bool
    sha256_match: bool
    quick_check_ok: bool
    foreign_key_check_ok: bool
    verified_at_utc: str
    error: str | None = None
