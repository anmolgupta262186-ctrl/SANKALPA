"""Offline/scheduled SQLite online backup CLI for SANKALPA (M6).

Usage:
    cd backend && uv run python -m app.cli.backup [--prune|--no-prune] [--trigger scheduled|manual]
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.modules.backups import service as backups_service


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli.backup",
        description="Create a WAL-safe online SQLite backup with SHA-256 verification.",
    )
    parser.add_argument(
        "--prune",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Apply daily/monthly retention pruning after creating backup (default: true).",
    )
    parser.add_argument(
        "--trigger",
        choices=("manual", "scheduled"),
        default="manual",
        help="Backup trigger label recorded in manifest.json.",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    settings: Settings | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    try:
        cfg = settings if settings is not None else get_settings()
        configure_logging(cfg.log_level)
        record, pruned_count = backups_service.create_backup(
            cfg,
            prune=args.prune,
            trigger=args.trigger,
        )
    except AppError as exc:
        print(f"Error [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1
    except Exception:
        print("Error: SQLite backup failed.", file=sys.stderr)
        return 1

    print(
        f"Backup created: {record.filename} "
        f"(size={record.size_bytes}B, revision={record.schema_revision or 'none'}, "
        f"sha256={record.sha256[:12]}..., pruned={pruned_count})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
