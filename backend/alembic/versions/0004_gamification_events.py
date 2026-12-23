"""Create gamification_events table, gamification_enabled setting, analytics_trend widget, and index.

Revision ID: 0004_gamification_events
Revises: 0003_scoring_v2_and_reflections
Create Date: 2026-12-23 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.models.base import UTCDateTime

revision: str = "0004_gamification_events"
down_revision: str | Sequence[str] | None = "0003_scoring_v2_and_reflections"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD_WIDGET_TYPES = (
    "widget_type IN ('score_ring','calendar_heatmap','tracker_kpi','tracker_quick_log',"
    "'workspace_summary','streak_xp','daily_notes')"
)
_NEW_WIDGET_TYPES = (
    "widget_type IN ('score_ring','calendar_heatmap','tracker_kpi','tracker_quick_log',"
    "'workspace_summary','streak_xp','daily_notes','analytics_trend')"
)


def upgrade() -> None:
    # 1. Batch-add configurable gamification opt-in/out toggle to user_settings
    with op.batch_alter_table("user_settings", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "gamification_enabled",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )

    # 2. Extend dashboard_widgets CHECK constraint to allow 'analytics_trend'
    with op.batch_alter_table("dashboard_widgets", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_dashboard_widgets_widget_type"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_dashboard_widgets_widget_type"),
            _NEW_WIDGET_TYPES,
        )

    # 3. gamification_events (DATABASE.md §3.4 #19)
    op.create_table(
        "gamification_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("event_type", sa.String(length=25), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("xp_delta", sa.Integer(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('daily_xp','streak_bonus','milestone_bonus',"
            "'achievement','manual_adjust')",
            name=op.f("ck_gamification_events_event_type"),
        ),
        sa.CheckConstraint(
            "xp_delta >= 0",
            name=op.f("ck_gamification_events_xp_delta"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_gamification_events_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gamification_events")),
        sa.UniqueConstraint("user_id", "code", name="uq_gamification_user_code"),
    )
    op.create_index(
        "idx_gamification_user_date",
        "gamification_events",
        ["user_id", "record_date"],
        unique=False,
    )
    op.create_index(
        "idx_gamification_user_type_created",
        "gamification_events",
        ["user_id", "event_type", "created_at_utc"],
        unique=False,
    )

    # 4. Batched analytics join index on tracker_score_snapshots
    op.create_index(
        "idx_tss_user_daily_score",
        "tracker_score_snapshots",
        ["user_id", "daily_score_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("idx_tss_user_daily_score", table_name="tracker_score_snapshots")

    op.drop_index("idx_gamification_user_type_created", table_name="gamification_events")
    op.drop_index("idx_gamification_user_date", table_name="gamification_events")
    op.drop_table("gamification_events")

    op.execute(sa.text("DELETE FROM dashboard_widgets WHERE widget_type = 'analytics_trend'"))
    with op.batch_alter_table("dashboard_widgets", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_dashboard_widgets_widget_type"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_dashboard_widgets_widget_type"),
            _OLD_WIDGET_TYPES,
        )

    with op.batch_alter_table("user_settings", schema=None) as batch_op:
        batch_op.drop_column("gamification_enabled")
