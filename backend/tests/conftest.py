from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

TEST_JWT_SECRET = "test-only-secret-key-with-at-least-32-chars-0123456789"


@pytest.fixture
def sqlite_db_path(tmp_path: Path) -> Path:
    """Return an isolated temp file path inside a private data directory."""
    return tmp_path / "private_data" / "test_sankalpa.db"


@pytest.fixture
def test_settings(sqlite_db_path: Path) -> Settings:
    """Build deterministic Settings targeting the temp SQLite database."""
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{sqlite_db_path}",
        jwt_secret_key=TEST_JWT_SECRET,
        access_token_expire_minutes=15,
        refresh_token_expire_days=14,
        cookie_secure=False,
        cors_origins=["http://127.0.0.1:5173"],
        log_level="WARNING",
    )


@pytest.fixture
def app(test_settings: Settings) -> Generator[FastAPI, None, None]:
    application = create_app(test_settings)
    yield application
    application.state.engine.dispose()


@pytest.fixture
def client(app: FastAPI) -> Generator[TestClient, None, None]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
