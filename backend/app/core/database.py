import os
from collections.abc import Generator
from pathlib import Path
from typing import Any

from fastapi import Request
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

_DIR_MODE = 0o700
_FILE_MODE = 0o600


def resolve_sqlite_file_path(database_url: str) -> Path | None:
    """Return resolved filesystem Path for file-backed SQLite URLs, or None otherwise."""
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite"):
        return None
    db_name = url.database
    if not db_name or db_name == ":memory:" or db_name.startswith("file::memory:"):
        return None
    return Path(db_name).expanduser().resolve()


def _chmod_if_exists(path: Path, mode: int) -> None:
    if path.exists():
        os.chmod(path, mode)


def ensure_sqlite_permissions(database_url: str) -> Path | None:
    """Enforce owner-only POSIX permissions (0o700 dir, 0o600 DB/WAL/SHM files).

    NOTE (R-06 Amendment A): Filesystem permissions provide OS user-level access
    control only — they are NOT encryption at rest.
    """
    db_path = resolve_sqlite_file_path(database_url)
    if db_path is None:
        return None
    parent = db_path.parent
    parent.mkdir(parents=True, exist_ok=True)
    os.chmod(parent, _DIR_MODE)
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(f"{db_path}{suffix}")
        _chmod_if_exists(candidate, _FILE_MODE)
    return db_path


def apply_sqlite_pragmas(dbapi_connection: Any, *, is_memory: bool) -> None:
    """Apply mandatory SQLite durability and integrity pragmas on every connection."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = ON;")
        if not is_memory:
            cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("PRAGMA busy_timeout = 5000;")
        cursor.execute("PRAGMA synchronous = NORMAL;")
    finally:
        cursor.close()


def build_engine(database_url: str, *, use_null_pool: bool = False) -> Engine:
    """Create a synchronous SQLAlchemy 2.0 Engine with SQLite pragmas and permissions."""
    url = make_url(database_url)
    is_sqlite = url.drivername.startswith("sqlite")
    connect_args: dict[str, Any] = {}
    db_path: Path | None = None
    is_memory = False

    if is_sqlite:
        connect_args["check_same_thread"] = False
        connect_args["timeout"] = 5.0
        db_path = ensure_sqlite_permissions(database_url)
        is_memory = db_path is None

    pool_kwargs: dict[str, Any] = {"poolclass": NullPool} if use_null_pool else {}
    engine = create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=not use_null_pool,
        future=True,
        **pool_kwargs,
    )

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _on_sqlite_connect(dbapi_connection: Any, _connection_record: Any) -> None:
            apply_sqlite_pragmas(dbapi_connection, is_memory=is_memory)
            if db_path is not None:
                for suffix in ("", "-wal", "-shm"):
                    _chmod_if_exists(Path(f"{db_path}{suffix}"), _FILE_MODE)

    return engine


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a non-expiring-on-commit Session factory bound to engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db(request: Request) -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy Session per request."""
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    db = session_factory()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
