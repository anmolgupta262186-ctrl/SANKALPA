import os
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from sqlalchemy.engine import make_url


def resolve_explicit_env_file(raw_value: str) -> Path:
    """Resolve an explicit SANKALPA_ENV_FILE path and fail closed if empty or missing."""
    cleaned = raw_value.strip()
    if not cleaned:
        raise ValueError("SANKALPA_ENV_FILE is set but empty.")
    path = Path(cleaned).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"SANKALPA_ENV_FILE does not exist: {path}")
    return path


def resolve_sqlite_url_against_dir(database_url: str, base_dir: Path) -> str:
    """Resolve relative file-backed SQLite URLs deterministically against base_dir."""
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite"):
        return database_url
    db_name = url.database
    if not db_name or db_name == ":memory:" or db_name.startswith("file::memory:"):
        return database_url
    expanded = Path(db_name).expanduser()
    resolved = expanded.resolve() if expanded.is_absolute() else (base_dir / expanded).resolve()
    return url.set(database=str(resolved)).render_as_string(hide_password=False)


def resolve_dir_against_base(raw_path: str, base_dir: Path) -> str:
    """Resolve relative directory paths deterministically against base_dir."""
    expanded = Path(raw_path).expanduser()
    resolved = expanded.resolve() if expanded.is_absolute() else (base_dir / expanded).resolve()
    return str(resolved)


_INSECURE_JWT_SECRET_MARKERS: tuple[str, ...] = (
    "replace_with",
    "replace_me",
    "replaceme",
    "changeme",
    "change_me",
    "placeholder",
    "your_secret",
    "your_jwt",
    "example_secret",
    "example_key",
    "default_secret",
    "default_key",
    "insecure",
    "insert_here",
    "secret_key_here",
    "jwt_secret_here",
    "supersecret",
    "super_secret",
    "mysecret",
    "my_secret",
    "generated_via",
)

_INSECURE_RESEND_KEY_MARKERS: tuple[str, ...] = (
    *_INSECURE_JWT_SECRET_MARKERS,
    "re_replace",
    "re_placeholder",
    "your_resend",
)


class Settings(BaseSettings):
    """Typed application configuration loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        hide_input_in_errors=True,
    )

    app_name: str = "SANKALPA"
    app_version: str = "1.0.0"
    app_env: Literal["development", "test", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    openapi_docs_enabled: bool | None = None
    rate_limit_enabled: bool = True

    database_url: str = "sqlite:///./data/sankalpa.db"

    jwt_secret_key: str = Field(..., min_length=32, repr=False)
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=5, le=60)
    refresh_token_expire_days: int = Field(default=14, ge=1, le=30)
    refresh_cookie_name: str = "sankalpa_refresh"
    cookie_secure: bool = False

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173"]
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Optional Email Password Recovery (ARD-13 / Q2 / Q3) — disabled by default.
    email_recovery_enabled: bool = False
    email_provider: Literal["resend"] = "resend"
    resend_api_key: SecretStr | None = Field(default=None, repr=False)
    resend_from_email: str | None = None
    app_public_base_url: str = "http://127.0.0.1:5173"
    password_reset_token_expire_minutes: int = Field(default=30, ge=10, le=60)

    # M6: Single-origin production SPA serving & online SQLite backups.
    serve_frontend_dist: bool = False
    frontend_dist_dir: str = "../frontend/dist"
    backup_dir: str = "./data/backups"
    backup_retention_daily: int = Field(default=14, ge=1, le=90)
    backup_retention_monthly: int = Field(default=6, ge=0, le=36)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        if "SANKALPA_ENV_FILE" in os.environ:
            resolved_env = resolve_explicit_env_file(os.environ["SANKALPA_ENV_FILE"])
            explicit_dotenv = DotEnvSettingsSource(
                settings_cls,
                env_file=resolved_env,
                env_file_encoding="utf-8",
            )
            return init_settings, env_settings, explicit_dotenv, file_secret_settings
        return init_settings, env_settings, dotenv_settings, file_secret_settings

    @model_validator(mode="after")
    def resolve_relative_user_data_paths(self) -> "Settings":
        if "SANKALPA_ENV_FILE" in os.environ:
            base_dir = resolve_explicit_env_file(os.environ["SANKALPA_ENV_FILE"]).parent
        else:
            base_dir = Path.cwd().resolve()
        self.database_url = resolve_sqlite_url_against_dir(self.database_url, base_dir)
        self.backup_dir = resolve_dir_against_base(self.backup_dir, base_dir)
        return self

    @field_validator("jwt_secret_key")
    @classmethod
    def reject_insecure_jwt_secret(cls, value: str) -> str:
        guidance = (
            "JWT_SECRET_KEY must be a strong secret of at least 32 non-whitespace characters "
            "with no placeholder markers. Generate one with: "
            'python3 -c "import secrets; print(secrets.token_urlsafe(48))"'
        )
        stripped = value.strip()
        if stripped != value or len(stripped) < 32:
            raise ValueError(guidance)
        normalized = value.lower().replace("-", "_").replace(" ", "_")
        if any(marker in normalized for marker in _INSECURE_JWT_SECRET_MARKERS):
            raise ValueError(guidance)
        if (
            normalized.startswith(("todo", "fixme"))
            or normalized.endswith(("todo", "fixme"))
            or "_todo_" in normalized
            or "_fixme_" in normalized
        ):
            raise ValueError(guidance)
        if len(set(value)) < 8:
            raise ValueError(guidance)
        return value

    @field_validator("cors_origins")
    @classmethod
    def forbid_wildcard_with_credentials(cls, origins: list[str]) -> list[str]:
        if "*" in origins:
            raise ValueError("Wildcard '*' CORS origin is forbidden when credentials are enabled")
        return origins

    @field_validator("app_public_base_url")
    @classmethod
    def normalize_public_base_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        parsed = urlparse(cleaned)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("APP_PUBLIC_BASE_URL must be an absolute http:// or https:// URL")
        return cleaned

    @model_validator(mode="after")
    def validate_email_recovery_settings(self) -> "Settings":
        if not self.email_recovery_enabled:
            return self
        raw_key = self.resend_api_key.get_secret_value().strip() if self.resend_api_key else ""
        if not raw_key or len(raw_key) < 12:
            raise ValueError("RESEND_API_KEY must be configured when EMAIL_RECOVERY_ENABLED=true")
        normalized_key = raw_key.lower().replace("-", "_").replace(" ", "_")
        if any(marker in normalized_key for marker in _INSECURE_RESEND_KEY_MARKERS):
            raise ValueError("RESEND_API_KEY must not contain placeholder markers")
        from_email = (self.resend_from_email or "").strip()
        if (not from_email or "@" not in from_email or " " in from_email.split("<")[-1]) and (
            "<" not in from_email or ">" not in from_email or "@" not in from_email
        ):
            raise ValueError(
                "RESEND_FROM_EMAIL must be a valid sender address when EMAIL_RECOVERY_ENABLED=true"
            )
        return self

    @property
    def effective_openapi_docs_enabled(self) -> bool:
        """Disable OpenAPI/Swagger UI automatically in production unless explicitly enabled."""
        if self.openapi_docs_enabled is not None:
            return self.openapi_docs_enabled
        return self.app_env != "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime Settings instance."""
    return Settings()  # type: ignore[call-arg]
