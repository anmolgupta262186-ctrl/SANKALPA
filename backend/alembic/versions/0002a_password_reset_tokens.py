"""Create isolated password_reset_tokens table for optional email recovery (ARD-13).

Revision ID: 0002a_password_reset_tokens
Revises: 0001_initial_core_tables
Create Date: 2026-12-21 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.models.base import UTCDateTime

revision: str = "0002a_password_reset_tokens"
down_revision: str | Sequence[str] | None = "0001_initial_core_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("expires_at_utc", UTCDateTime(), nullable=False),
        sa.Column("used_at_utc", UTCDateTime(), nullable=True),
        sa.Column("revoked_at_utc", UTCDateTime(), nullable=True),
        sa.Column("revoked_reason", sa.String(length=40), nullable=True),
        sa.Column("requested_ip", sa.String(length=64), nullable=True),
        sa.Column("requested_user_agent", sa.String(length=255), nullable=True),
        sa.CheckConstraint(
            "revoked_reason IS NULL OR revoked_reason IN "
            "('superseded','password_changed','delivery_failed','expired')",
            name=op.f("ck_password_reset_tokens_revoked_reason"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_password_reset_tokens_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_password_reset_tokens")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_password_reset_tokens_token_hash")),
    )
    op.create_index(
        "idx_password_reset_tokens_user_active",
        "password_reset_tokens",
        ["user_id", "used_at_utc", "revoked_at_utc", "expires_at_utc"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "idx_password_reset_tokens_user_active",
        table_name="password_reset_tokens",
    )
    op.drop_table("password_reset_tokens")
