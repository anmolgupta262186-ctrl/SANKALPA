"""Safe CLI-only SQLite database restore workflow for SANKALPA (M6).

Usage:
    cd backend && uv run python -m app.cli.restore --backup <file> --confirm [--allow-unlisted]

Safety guarantees:
- Refuses to run without --confirm.
- Refuses to run while backend appears listening on APP_HOST:APP_PORT.
- Verifies SHA-256 against manifest.json (unless --allow-unlisted for external files).
- Runs PRAGMA quick_check & foreign_key_check on backup before touching live DB.
- Creates automatic pre_restore_<UTC>.db safety snapshot of current live DB.
- Restores atomically via sqlite3.Connection.backup() + os.replace() with 0o600 perms.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import socket
import sqlite3
import sys
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.modules.backups import service as backups_service

_FILE_MODE = 0o600
_DIR_MODE = 0o700


class RestoreError(Exception):
    """Domain or safety failure during CLI database restore."""


@dataclass(frozen=True)
class RestoreResult:
    restored_from: str
    schema_revision: str | None
    pre_restore_backup: str | None


def _is_port_accepting(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _resolve_source_backup(backup_arg: str, backup_dir: Path) -> tuple[Path, str | None]:
    """Resolve backup argument to (resolved_path, manifest_filename_or_None)."""
    if "/" not in backup_arg and "\\" not in backup_arg:
        try:
            valid_name = backups_service.validate_backup_filename(backup_arg)
        except AppError as exc:
            raise RestoreError(exc.message) from exc
        candidate = backup_dir / valid_name
        if candidate.is_symlink():
            raise RestoreError("Backup file must not be a symbolic link.")
        resolved = candidate.resolve(strict=False)
        if not resolved.is_relative_to(backup_dir.resolve()):
            raise RestoreError("Backup path escapes backup directory.")
        return resolved, valid_name

    external = Path(backup_arg).expanduser()
    if external.is_symlink():
        raise RestoreError("Backup file must not be a symbolic link.")
    resolved = external.resolve(strict=False)
    manifest_name: str | None = None
    if resolved.parent == backup_dir.resolve() and backups_service.BACKUP_FILENAME_RE.match(
        resolved.name
    ):
        manifest_name = resolved.name
    return resolved, manifest_name


def restore_database(
    settings: Settings,
    *,
    backup_arg: str,
    confirm: bool,
    allow_unlisted: bool = False,
    check_server_running: bool = True,
) -> RestoreResult:
    """Restore live SQLite database safely from a verified backup file."""
    if not confirm:
        raise RestoreError("Restore aborted: pass --confirm explicitly to replace the database.")

    if check_server_running and _is_port_accepting(settings.app_host, settings.app_port):
        raise RestoreError(
            f"SANKALPA backend appears to be running on {settings.app_host}:{settings.app_port}. "
            "Stop it first (systemctl --user stop sankalpa.service or "
            "scripts/sankalpa-desktop.sh --stop)."
        )

    db_path = backups_service.require_sqlite_file_path(settings)
    backup_dir = backups_service.resolve_backup_dir(settings)
    source_path, manifest_name = _resolve_source_backup(backup_arg, backup_dir)

    if not source_path.is_file():
        raise RestoreError(f"Backup file not found: {backup_arg}")

    with backups_service.acquire_backup_lock(backup_dir):
        records, _warning = backups_service.read_manifest(backup_dir)
        manifest_entry = (
            next((r for r in records if r.filename == manifest_name), None)
            if manifest_name is not None
            else None
        )

        if manifest_entry is not None:
            actual_sha = backups_service.compute_sha256(source_path)
            if actual_sha != manifest_entry.sha256:
                raise RestoreError(
                    "SHA-256 checksum mismatch against manifest.json. Restore aborted."
                )
        elif not allow_unlisted:
            raise RestoreError(
                "Backup is not listed in manifest.json. Pass --allow-unlisted only for "
                "trusted external backup files."
            )

        sidecars = backups_service.find_backup_sidecars(source_path)
        if sidecars:
            names = ", ".join(p.name for p in sidecars)
            raise RestoreError(
                f"Unexpected SQLite sidecar file(s) found alongside backup ({names}). "
                "Restore aborted to prevent unverified sidecar data from being loaded."
            )

        qc_ok, fk_ok, revision, err = backups_service.inspect_sqlite_file(
            source_path, immutable=True
        )
        if not qc_ok or not fk_ok:
            raise RestoreError(
                f"Backup failed SQLite integrity check ({err or 'integrity error'}). "
                "Restore aborted."
            )

        pre_restore_filename: str | None = None
        if db_path.is_file():
            safety_rec = backups_service.create_backup_file_locked(
                src_db_path=db_path,
                backup_dir=backup_dir,
                trigger="pre_restore",
                prefix="pre_restore",
            )
            records.insert(0, safety_rec)
            backups_service.write_manifest(backup_dir, records)
            pre_restore_filename = safety_rec.filename

        db_path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(db_path.parent, _DIR_MODE)

        staged_path = db_path.parent / f".{db_path.name}.restore.{uuid.uuid4().hex}.tmp"
        fd = os.open(staged_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, _FILE_MODE)
        os.close(fd)
        try:
            src_uri = backups_service.build_sqlite_uri(source_path, immutable=True)
            src_conn = sqlite3.connect(src_uri, uri=True, timeout=10.0)
            dst_conn = sqlite3.connect(str(staged_path), timeout=10.0)
            try:
                src_conn.backup(dst_conn, pages=256, sleep=0.05)
                dst_conn.execute("PRAGMA journal_mode = DELETE;")
                dst_qc = dst_conn.execute("PRAGMA quick_check;").fetchall()
                if dst_qc != [("ok",)]:
                    raise RestoreError("Staged restore failed PRAGMA quick_check.")
            finally:
                dst_conn.close()
                src_conn.close()

            os.chmod(staged_path, _FILE_MODE)
            for suffix in ("-wal", "-shm", "-journal"):
                sidecar = Path(f"{db_path}{suffix}")
                if sidecar.exists():
                    sidecar.unlink()
            os.replace(staged_path, db_path)
            os.chmod(db_path, _FILE_MODE)
        except Exception:
            for suffix in ("-wal", "-shm", "-journal"):
                staged_sidecar = Path(f"{staged_path}{suffix}")
                if staged_sidecar.exists() and not staged_sidecar.is_symlink():
                    with contextlib.suppress(OSError):
                        staged_sidecar.unlink()
            if staged_path.exists():
                with contextlib.suppress(OSError):
                    staged_path.unlink()
            raise

        final_qc_ok, final_fk_ok, final_revision, final_err = backups_service.inspect_sqlite_file(
            db_path, immutable=True
        )
        if not final_qc_ok or not final_fk_ok:
            raise RestoreError(
                f"Restored database failed final integrity check ({final_err or 'error'}). "
                f"Safety copy available: {pre_restore_filename}"
            )

    return RestoreResult(
        restored_from=source_path.name,
        schema_revision=final_revision or revision,
        pre_restore_backup=pre_restore_filename,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli.restore",
        description="Safely restore a SANKALPA SQLite database from a verified backup.",
    )
    parser.add_argument(
        "--backup",
        required=True,
        type=str,
        help="Backup filename inside BACKUP_DIR or explicit file path.",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Explicitly confirm replacing the live SQLite database.",
    )
    parser.add_argument(
        "--allow-unlisted",
        action="store_true",
        help="Allow restoring a backup file not listed in manifest.json.",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    settings: Settings | None = None,
    check_server_running: bool = True,
) -> int:
    args = build_parser().parse_args(argv)
    try:
        cfg = settings if settings is not None else get_settings()
        configure_logging(cfg.log_level)
        result = restore_database(
            cfg,
            backup_arg=args.backup,
            confirm=args.confirm,
            allow_unlisted=args.allow_unlisted,
            check_server_running=check_server_running,
        )
    except RestoreError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except AppError as exc:
        print(f"Error [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1
    except Exception:
        print("Error: Database restore failed.", file=sys.stderr)
        return 1

    print(f"Database restored successfully from: {result.restored_from}")
    print(f"Schema revision: {result.schema_revision or 'none'}")
    if result.pre_restore_backup:
        print(f"Safety pre-restore backup saved as: {result.pre_restore_backup}")
    print(
        "Next steps: restart the backend (systemctl --user start sankalpa.service) "
        "and run 'uv run alembic upgrade head' if restoring an older schema revision."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
