"""Initial M1 core tables and scoring formula v1.0.0 seed.

Revision ID: 0001_initial_core_tables
Revises:
Create Date: 2026-12-21 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.models.base import UTCDateTime
from app.modules.scoring.models import FORMULA_V1_0_0_SEED

revision: str = "0001_initial_core_tables"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("last_login_at_utc", UTCDateTime(), nullable=True),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.CheckConstraint("role IN ('user','admin')", name=op.f("ck_users_role")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )

    op.create_table(
        "scoring_formula_versions",
        sa.Column("version", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("rubric_definition_json", sa.JSON(), nullable=False),
        sa.Column("is_deprecated", sa.Boolean(), nullable=False),
        sa.Column("released_at_utc", UTCDateTime(), nullable=False),
        sa.PrimaryKeyConstraint("version", name=op.f("pk_scoring_formula_versions")),
    )

    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("family_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("replaced_by_session_id", sa.Uuid(), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("last_used_at_utc", UTCDateTime(), nullable=False),
        sa.Column("expires_at_utc", UTCDateTime(), nullable=False),
        sa.Column("revoked_at_utc", UTCDateTime(), nullable=True),
        sa.Column("revoked_reason", sa.String(length=40), nullable=True),
        sa.CheckConstraint(
            "revoked_reason IS NULL OR revoked_reason IN "
            "('rotated','logout','reuse_detected','password_changed','admin_revoked','expired')",
            name=op.f("ck_auth_sessions_revoked_reason"),
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by_session_id"],
            ["auth_sessions.id"],
            name=op.f("fk_auth_sessions_replaced_by_session_id_auth_sessions"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_auth_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_sessions")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_auth_sessions_token_hash")),
    )
    op.create_index(
        "idx_auth_sessions_family",
        "auth_sessions",
        ["family_id"],
        unique=False,
    )
    op.create_index(
        "idx_auth_sessions_user_active",
        "auth_sessions",
        ["user_id", "revoked_at_utc", "expires_at_utc"],
        unique=False,
    )

    op.create_table(
        "user_settings",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("week_start_day", sa.Integer(), nullable=False),
        sa.Column("targets_json", sa.JSON(), nullable=False),
        sa.Column("active_formula_version", sa.String(length=20), nullable=False),
        sa.Column("scoring_missing_policy", sa.String(length=30), nullable=False),
        sa.Column("hide_private_mode", sa.Boolean(), nullable=False),
        sa.Column("vault_enabled", sa.Boolean(), nullable=False),
        sa.Column("vault_passcode_hash", sa.String(length=255), nullable=True),
        sa.Column("vault_kdf_salt", sa.LargeBinary(length=32), nullable=True),
        sa.Column("vault_autolock_seconds", sa.Integer(), nullable=False),
        sa.Column("vault_include_restraint_signal", sa.Boolean(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "week_start_day BETWEEN 0 AND 6",
            name=op.f("ck_user_settings_week_start_day"),
        ),
        sa.CheckConstraint(
            "scoring_missing_policy IN ('normalize_active','neutral_baseline','zero_unlogged')",
            name=op.f("ck_user_settings_missing_policy"),
        ),
        sa.CheckConstraint(
            "vault_autolock_seconds BETWEEN 30 AND 3600",
            name=op.f("ck_user_settings_vault_autolock"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_settings_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_user_settings")),
    )

    op.create_table(
        "daily_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("day_timezone", sa.String(length=64), nullable=False),
        sa.Column("is_rest_day", sa.Boolean(), nullable=False),
        sa.Column("is_sick_or_travel_day", sa.Boolean(), nullable=False),
        sa.Column("zero_spend_confirmed", sa.Boolean(), nullable=False),
        sa.Column("day_plan_created_at_utc", UTCDateTime(), nullable=True),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_daily_records_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_daily_records")),
        sa.UniqueConstraint("user_id", "record_date", name="uq_daily_records_user_date"),
    )
    op.create_index(
        "idx_daily_records_user_date",
        "daily_records",
        ["user_id", "record_date"],
        unique=False,
    )

    formula_table = sa.table(
        "scoring_formula_versions",
        sa.column("version", sa.String(length=20)),
        sa.column("name", sa.String(length=120)),
        sa.column("description", sa.Text()),
        sa.column("rubric_definition_json", sa.JSON()),
        sa.column("is_deprecated", sa.Boolean()),
        sa.column("released_at_utc", UTCDateTime()),
    )
    op.bulk_insert(formula_table, [FORMULA_V1_0_0_SEED])


def downgrade() -> None:
    op.drop_index("idx_daily_records_user_date", table_name="daily_records")
    op.drop_table("daily_records")
    op.drop_table("user_settings")
    op.drop_index("idx_auth_sessions_user_active", table_name="auth_sessions")
    op.drop_index("idx_auth_sessions_family", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_table("scoring_formula_versions")
    op.drop_table("users")
