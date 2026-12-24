"""Online WAL-safe SQLite backup service, manifest tracking, and retention pruning (M6)."""

from __future__ import annotations

import fcntl
import hashlib
import json
import logging
import os
import re
import sqlite3
import threading
import uuid
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import status

from app.core.config import Settings
from app.core.database import resolve_sqlite_file_path
from app.core.errors import AppError
from app.modules.backups.schemas import (
    BackupListResponse,
    BackupRecord,
    BackupRetentionPolicy,
    BackupTrigger,
    BackupVerifyResponse,
)

logger = logging.getLogger(__name__)

BACKUP_FILENAME_RE = re.compile(r"^(?:sankalpa_backup|pre_restore)_\d{8}T\d{6}Z(?:_\d+)?\.db$")
_MANIFEST_NAME = "manifest.json"
_LOCK_NAME = ".backup.lock"
_DIR_MODE = 0o700
_FILE_MODE = 0o600
_MANIFEST_VERSION = 1
_CHUNK_SIZE = 65536
_SQLITE_SIDECAR_SUFFIXES: tuple[str, ...] = ("-wal", "-shm", "-journal")


def build_sqlite_uri(path: Path, *, mode: str | None = None, immutable: bool = False) -> str:
    """Build a properly percent-encoded SQLite file URI."""
    encoded = quote(str(path.resolve()), safe="/")
    if immutable:
        return f"file:{encoded}?immutable=1"
    if mode is not None:
        return f"file:{encoded}?mode={mode}"
    return f"file:{encoded}"


def find_backup_sidecars(path: Path) -> list[Path]:
    """Return any unexpected SQLite sidecar files (-wal, -shm, -journal) beside path."""
    found: list[Path] = []
    for suffix in _SQLITE_SIDECAR_SUFFIXES:
        candidate = Path(f"{path}{suffix}")
        if candidate.exists() or candidate.is_symlink():
            found.append(candidate)
    return found


def _remove_sidecars_best_effort(path: Path) -> None:
    """Remove non-symlink SQLite sidecars belonging to a temp or deleted backup file."""
    for suffix in _SQLITE_SIDECAR_SUFFIXES:
        candidate = Path(f"{path}{suffix}")
        if candidate.exists() and not candidate.is_symlink():
            with suppress(OSError):
                candidate.unlink()


_LOCKS_GUARD = threading.Lock()
_DIR_LOCKS: dict[Path, threading.Lock] = {}


def _get_dir_lock(backup_dir: Path) -> threading.Lock:
    key = backup_dir.resolve()
    with _LOCKS_GUARD:
        lock = _DIR_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _DIR_LOCKS[key] = lock
        return lock


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _compact_utc(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def resolve_backup_dir(settings: Settings) -> Path:
    """Return resolved absolute backup directory path (creating it with 0o700)."""
    backup_dir = Path(settings.backup_dir).expanduser().resolve()
    backup_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(backup_dir, _DIR_MODE)
    return backup_dir


def format_backup_dir_label(settings: Settings) -> str:
    """Return a concise non-sensitive display label for the backup directory."""
    raw = settings.backup_dir.strip()
    if raw.startswith("./") or raw.startswith("../"):
        return raw
    p = Path(raw)
    return p.name if p.name else "backups"


def require_sqlite_file_path(settings: Settings) -> Path:
    """Return file-backed SQLite path or raise 501 for unsupported dialects / :memory:."""
    db_path = resolve_sqlite_file_path(settings.database_url)
    if db_path is None:
        raise AppError(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            code="BACKUP_UNSUPPORTED_DIALECT",
            message="Online SQLite backups require a file-backed SQLite database.",
        )
    return db_path


def validate_backup_filename(filename: str) -> str:
    """Validate strict backup filename (no separators, no traversal, canonical pattern)."""
    if (
        not filename
        or "/" in filename
        or "\\" in filename
        or ".." in filename
        or "\x00" in filename
    ):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_BACKUP_FILENAME",
            message="Invalid backup filename.",
        )
    if not BACKUP_FILENAME_RE.match(filename):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_BACKUP_FILENAME",
            message="Invalid backup filename format.",
        )
    return filename


def _safe_backup_path(backup_dir: Path, filename: str) -> Path:
    valid_name = validate_backup_filename(filename)
    candidate = backup_dir / valid_name
    if candidate.is_symlink():
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_BACKUP_FILENAME",
            message="Backup path must not be a symbolic link.",
        )
    resolved_dir = backup_dir.resolve()
    resolved_candidate = candidate.resolve(strict=False)
    if not resolved_candidate.is_relative_to(resolved_dir):
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_BACKUP_FILENAME",
            message="Backup path escapes backup directory.",
        )
    return resolved_candidate


@contextmanager
def acquire_backup_lock(backup_dir: Path) -> Iterator[None]:
    """Acquire non-blocking process-local + OS advisory flock for backup operations."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(backup_dir, _DIR_MODE)
    dir_lock = _get_dir_lock(backup_dir)
    if not dir_lock.acquire(blocking=False):
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="BACKUP_IN_PROGRESS",
            message="Another backup or restore operation is already in progress.",
        )

    lock_path = backup_dir / _LOCK_NAME
    fd: int | None = None
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, _FILE_MODE)
        os.chmod(lock_path, _FILE_MODE)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="BACKUP_IN_PROGRESS",
                message="Another backup or restore operation is already in progress.",
            ) from exc
        yield
    finally:
        if fd is not None:
            with suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
            with suppress(OSError):
                os.close(fd)
        dir_lock.release()


def compute_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest using streaming 64 KiB reads."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(_CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def inspect_sqlite_file(
    path: Path, *, immutable: bool = True
) -> tuple[bool, bool, str | None, str | None]:
    """Run read-only PRAGMA quick_check, foreign_key_check, and read alembic_version.

    Opens backups with immutable=1 by default so SQLite never reads or creates
    -wal/-shm sidecars and never mutates the backup file.

    Returns (quick_check_ok, foreign_key_check_ok, schema_revision, error_message).
    """
    try:
        uri = build_sqlite_uri(path, immutable=immutable, mode=None if immutable else "ro")
        with sqlite3.connect(uri, uri=True, timeout=5.0) as conn:
            qc_rows = conn.execute("PRAGMA quick_check;").fetchall()
            qc_ok = qc_rows == [("ok",)]
            fk_rows = conn.execute("PRAGMA foreign_key_check;").fetchall()
            fk_ok = len(fk_rows) == 0
            has_alembic = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='alembic_version'"
            ).fetchone()
            revision: str | None = None
            if has_alembic is not None:
                rev_row = conn.execute("SELECT version_num FROM alembic_version LIMIT 1").fetchone()
                revision = str(rev_row[0]) if rev_row and rev_row[0] is not None else None
            err = None if (qc_ok and fk_ok) else "SQLite integrity check reported issues."
            return qc_ok, fk_ok, revision, err
    except sqlite3.Error as exc:
        return False, False, None, f"SQLite read error: {exc.__class__.__name__}"


def _read_manifest_raw(backup_dir: Path) -> tuple[list[dict[str, Any]], str | None]:
    manifest_path = backup_dir / _MANIFEST_NAME
    if not manifest_path.exists():
        return [], None
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [], "Backup manifest could not be read or is corrupted."
    if not isinstance(data, dict) or not isinstance(data.get("backups"), list):
        return [], "Backup manifest has an unexpected structure."
    valid_entries: list[dict[str, Any]] = []
    skipped = 0
    for item in data["backups"]:
        if isinstance(item, dict) and isinstance(item.get("filename"), str):
            if BACKUP_FILENAME_RE.match(item["filename"]):
                valid_entries.append(item)
            else:
                skipped += 1
        else:
            skipped += 1
    warning = (
        f"Skipped {skipped} unreadable backup manifest entr{'y' if skipped == 1 else 'ies'}."
        if skipped
        else None
    )
    return valid_entries, warning


def read_manifest(backup_dir: Path) -> tuple[list[BackupRecord], str | None]:
    entries, warning = _read_manifest_raw(backup_dir)
    records: list[BackupRecord] = []
    skipped = 0
    for entry in entries:
        try:
            records.append(BackupRecord.model_validate(entry))
        except Exception:
            skipped += 1
    if skipped:
        extra = f"Skipped {skipped} invalid backup manifest entr{'y' if skipped == 1 else 'ies'}."
        warning = f"{warning} {extra}".strip() if warning else extra
    records.sort(key=lambda r: (r.created_at_utc, r.filename), reverse=True)
    return records, warning


def _is_record_healthy(record: BackupRecord) -> bool:
    return (
        record.file_exists
        and record.sha256_ok
        and record.quick_check_ok
        and record.foreign_key_check_ok
    )


def write_manifest(backup_dir: Path, records: list[BackupRecord]) -> None:
    manifest_path = backup_dir / _MANIFEST_NAME
    tmp_path = backup_dir / f".manifest.{uuid.uuid4().hex}.tmp"
    ordered = sorted(records, key=lambda r: (r.created_at_utc, r.filename), reverse=True)
    payload = {
        "manifest_version": _MANIFEST_VERSION,
        "backups": [r.model_dump(mode="json", exclude={"file_exists"}) for r in ordered],
    }
    encoded = json.dumps(payload, indent=2, sort_keys=False) + "\n"
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, _FILE_MODE)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, _FILE_MODE)
        os.replace(tmp_path, manifest_path)
        os.chmod(manifest_path, _FILE_MODE)
    except Exception:
        if tmp_path.exists():
            with suppress(OSError):
                tmp_path.unlink()
        raise


def _choose_unique_backup_name(backup_dir: Path, prefix: str, now_utc: datetime) -> str:
    stamp = _compact_utc(now_utc)
    candidate = f"{prefix}_{stamp}.db"
    if not (backup_dir / candidate).exists():
        return candidate
    suffix = 2
    while True:
        candidate = f"{prefix}_{stamp}_{suffix}.db"
        if not (backup_dir / candidate).exists():
            return candidate
        suffix += 1


def _parse_created_month(record: BackupRecord) -> tuple[int, int] | None:
    try:
        raw = record.created_at_utc.replace("Z", "+00:00")
        dt = datetime.fromisoformat(raw)
        return dt.year, dt.month
    except ValueError:
        return None


def compute_retention_keep_set(
    records: list[BackupRecord],
    *,
    daily_limit: int,
    monthly_limit: int,
) -> set[str]:
    """Return filenames to preserve under retention rules.

    - Always preserves pre_restore_*.db safety backups.
    - Always preserves at least 1 newest verified regular backup if any exist.
    - Keeps newest `daily_limit` regular backups.
    - Keeps oldest verified regular backup from each of the most recent `monthly_limit`
      distinct calendar months.
    """
    keep: set[str] = set()
    regular: list[BackupRecord] = []
    for rec in records:
        if rec.filename.startswith("pre_restore_") or rec.trigger == "pre_restore":
            keep.add(rec.filename)
        else:
            regular.append(rec)

    regular.sort(key=lambda r: (r.created_at_utc, r.filename), reverse=True)
    for rec in regular[:daily_limit]:
        keep.add(rec.filename)

    verified_regular = [
        r for r in regular if r.sha256_ok and r.quick_check_ok and r.foreign_key_check_ok
    ]
    if verified_regular:
        keep.add(verified_regular[0].filename)

    if monthly_limit > 0:
        by_month: dict[tuple[int, int], list[BackupRecord]] = {}
        for rec in verified_regular:
            ym = _parse_created_month(rec)
            if ym is not None:
                by_month.setdefault(ym, []).append(rec)
        for ym in sorted(by_month.keys(), reverse=True)[:monthly_limit]:
            # Oldest verified backup in that calendar month
            oldest = min(by_month[ym], key=lambda r: (r.created_at_utc, r.filename))
            keep.add(oldest.filename)

    return keep


def _prune_backups_locked(
    backup_dir: Path,
    records: list[BackupRecord],
    *,
    daily_limit: int,
    monthly_limit: int,
) -> tuple[list[BackupRecord], int]:
    keep = compute_retention_keep_set(
        records,
        daily_limit=daily_limit,
        monthly_limit=monthly_limit,
    )
    kept: list[BackupRecord] = []
    pruned_count = 0
    for rec in records:
        if rec.filename in keep:
            kept.append(rec)
            continue
        target = backup_dir / rec.filename
        if target.exists() and not target.is_symlink():
            try:
                target.unlink()
            except OSError:
                kept.append(rec)
                continue
        pruned_count += 1
    return kept, pruned_count


def create_sqlite_snapshot(src_db_path: Path, dst_path: Path) -> None:
    """Copy a live WAL-mode SQLite DB into a self-contained DELETE-mode snapshot."""
    if not src_db_path.is_file():
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="DATABASE_FILE_NOT_FOUND",
            message="Configured SQLite database file was not found.",
        )
    src_uri = build_sqlite_uri(src_db_path, mode="ro")
    src_conn = sqlite3.connect(src_uri, uri=True, timeout=10.0)
    dst_conn = sqlite3.connect(str(dst_path), timeout=10.0)
    try:
        src_conn.backup(dst_conn, pages=256, sleep=0.05)
        jm_row = dst_conn.execute("PRAGMA journal_mode = DELETE;").fetchone()
        if jm_row != ("delete",):
            raise AppError(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="BACKUP_INTEGRITY_FAILED",
                message="Failed to convert backup snapshot to self-contained DELETE journal mode.",
            )
    finally:
        dst_conn.close()
        src_conn.close()


def create_backup_file_locked(
    *,
    src_db_path: Path,
    backup_dir: Path,
    trigger: BackupTrigger,
    prefix: str = "sankalpa_backup",
) -> BackupRecord:
    """Create, verify, hash, and atomically promote a backup file (caller holds lock)."""
    now = _utc_now()
    filename = _choose_unique_backup_name(backup_dir, prefix, now)
    final_path = backup_dir / filename
    tmp_path = backup_dir / f".{filename}.{uuid.uuid4().hex}.tmp"

    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, _FILE_MODE)
    os.close(fd)
    try:
        create_sqlite_snapshot(src_db_path, tmp_path)
        os.chmod(tmp_path, _FILE_MODE)
        qc_ok, fk_ok, revision, err = inspect_sqlite_file(tmp_path)
        if not qc_ok or not fk_ok:
            raise AppError(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="BACKUP_INTEGRITY_FAILED",
                message=err or "Backup integrity check failed.",
            )
        sidecars = find_backup_sidecars(tmp_path)
        if sidecars:
            raise AppError(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="BACKUP_SIDECAR_UNEXPECTED",
                message="Backup snapshot unexpectedly produced SQLite sidecar files.",
            )
        digest = compute_sha256(tmp_path)
        size_bytes = tmp_path.stat().st_size
        os.replace(tmp_path, final_path)
        os.chmod(final_path, _FILE_MODE)
    except Exception:
        _remove_sidecars_best_effort(tmp_path)
        if tmp_path.exists():
            with suppress(OSError):
                tmp_path.unlink()
        raise

    now_iso = _format_utc(now)
    return BackupRecord(
        filename=filename,
        created_at_utc=now_iso,
        size_bytes=size_bytes,
        sha256=digest,
        schema_revision=revision,
        sha256_ok=True,
        quick_check_ok=qc_ok,
        foreign_key_check_ok=fk_ok,
        file_exists=True,
        trigger=trigger,
        last_verified_at_utc=now_iso,
    )


def create_backup(
    settings: Settings,
    *,
    prune: bool = True,
    trigger: BackupTrigger = "manual",
) -> tuple[BackupRecord, int]:
    """Create an online SQLite backup, update manifest.json, and optionally prune."""
    db_path = require_sqlite_file_path(settings)
    backup_dir = resolve_backup_dir(settings)

    with acquire_backup_lock(backup_dir):
        records, _warning = read_manifest(backup_dir)
        prefix = "pre_restore" if trigger == "pre_restore" else "sankalpa_backup"
        record = create_backup_file_locked(
            src_db_path=db_path,
            backup_dir=backup_dir,
            trigger=trigger,
            prefix=prefix,
        )
        records.insert(0, record)
        pruned_count = 0
        if prune and trigger != "pre_restore":
            records, pruned_count = _prune_backups_locked(
                backup_dir,
                records,
                daily_limit=settings.backup_retention_daily,
                monthly_limit=settings.backup_retention_monthly,
            )
        write_manifest(backup_dir, records)

    logger.info(
        "Created SQLite backup filename=%s trigger=%s size_bytes=%d pruned=%d",
        record.filename,
        record.trigger,
        record.size_bytes,
        pruned_count,
    )
    return record, pruned_count


def list_backups(settings: Settings) -> BackupListResponse:
    """List backups recorded in manifest.json without crashing on missing/corrupt files."""
    backup_dir = resolve_backup_dir(settings)
    records, warning = read_manifest(backup_dir)
    total_size = 0
    sidecar_flagged: list[str] = []
    for rec in records:
        target = backup_dir / rec.filename
        exists = target.is_file() and not target.is_symlink()
        rec.file_exists = exists
        if exists:
            try:
                rec.size_bytes = target.stat().st_size
            except OSError:
                rec.file_exists = False
                rec.size_bytes = 0
            if find_backup_sidecars(target):
                rec.quick_check_ok = False
                sidecar_flagged.append(rec.filename)
        else:
            rec.size_bytes = 0
        total_size += rec.size_bytes
    if sidecar_flagged:
        sc_warning = (
            "Unexpected SQLite sidecar file(s) detected alongside backup(s): "
            f"{', '.join(sidecar_flagged)}."
        )
        warning = f"{warning} {sc_warning}".strip() if warning else sc_warning
    latest_healthy = next(
        (r.created_at_utc for r in records if _is_record_healthy(r)),
        None,
    )
    return BackupListResponse(
        backup_dir_label=format_backup_dir_label(settings),
        retention=BackupRetentionPolicy(
            daily=settings.backup_retention_daily,
            monthly=settings.backup_retention_monthly,
        ),
        latest_healthy_at_utc=latest_healthy,
        total_size_bytes=total_size,
        backups=records,
        warning=warning,
    )


def verify_backup(settings: Settings, filename: str) -> BackupVerifyResponse:
    """Recompute SHA-256 and run read-only SQLite integrity checks on a backup file."""
    valid_name = validate_backup_filename(filename)
    backup_dir = resolve_backup_dir(settings)
    target_path = _safe_backup_path(backup_dir, valid_name)

    with acquire_backup_lock(backup_dir):
        records, _warning = read_manifest(backup_dir)
        manifest_entry = next((r for r in records if r.filename == valid_name), None)
        if manifest_entry is None and not target_path.exists():
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="BACKUP_NOT_FOUND",
                message="Backup not found.",
            )

        now_iso = _format_utc(_utc_now())
        if not target_path.is_file():
            if manifest_entry is not None:
                manifest_entry.sha256_ok = False
                manifest_entry.quick_check_ok = False
                manifest_entry.foreign_key_check_ok = False
                manifest_entry.last_verified_at_utc = now_iso
                write_manifest(backup_dir, records)
            return BackupVerifyResponse(
                filename=valid_name,
                exists=False,
                sha256_match=False,
                quick_check_ok=False,
                foreign_key_check_ok=False,
                verified_at_utc=now_iso,
                error="Backup file is missing from disk.",
            )

        actual_sha = compute_sha256(target_path)
        sha_match = manifest_entry is not None and actual_sha == manifest_entry.sha256
        qc_ok, fk_ok, _revision, err = inspect_sqlite_file(target_path, immutable=True)
        sidecars = find_backup_sidecars(target_path)

        error_parts: list[str] = []
        if manifest_entry is None:
            error_parts.append("Backup is not recorded in manifest.json.")
        elif not sha_match:
            error_parts.append("SHA-256 checksum does not match manifest.")
        if sidecars:
            qc_ok = False
            error_parts.append(
                "Unexpected SQLite sidecar file(s) found alongside backup: "
                f"{', '.join(p.name for p in sidecars)}."
            )
        if err:
            error_parts.append(err)

        if manifest_entry is not None:
            manifest_entry.sha256_ok = sha_match
            manifest_entry.quick_check_ok = qc_ok
            manifest_entry.foreign_key_check_ok = fk_ok
            manifest_entry.last_verified_at_utc = now_iso
            write_manifest(backup_dir, records)

    return BackupVerifyResponse(
        filename=valid_name,
        exists=True,
        sha256_match=sha_match,
        quick_check_ok=qc_ok,
        foreign_key_check_ok=fk_ok,
        verified_at_utc=now_iso,
        error=" ".join(error_parts) if error_parts else None,
    )


def delete_backup(settings: Settings, filename: str) -> None:
    """Delete a backup file and remove its manifest entry under backup lock."""
    valid_name = validate_backup_filename(filename)
    backup_dir = resolve_backup_dir(settings)
    target_path = _safe_backup_path(backup_dir, valid_name)

    with acquire_backup_lock(backup_dir):
        records, _warning = read_manifest(backup_dir)
        has_entry = any(r.filename == valid_name for r in records)
        has_file = target_path.exists()
        if not has_entry and not has_file:
            raise AppError(
                status_code=status.HTTP_404_NOT_FOUND,
                code="BACKUP_NOT_FOUND",
                message="Backup not found.",
            )
        if has_file:
            target_path.unlink()
        _remove_sidecars_best_effort(target_path)
        updated = [r for r in records if r.filename != valid_name]
        if len(updated) != len(records):
            write_manifest(backup_dir, updated)

    logger.info("Deleted SQLite backup filename=%s", valid_name)
