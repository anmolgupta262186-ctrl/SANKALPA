from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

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
    app_version: str = "0.1.0-m1"
    app_env: Literal["development", "test", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)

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


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime Settings instance."""
    return Settings()  # type: ignore[call-arg]
