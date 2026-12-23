"""Create scoring v2 tables, reflections table, min coverage column, and v2.0.0 formula seed.

Revision ID: 0003_scoring_v2_and_reflections
Revises: 0002b_configurable_platform_core
Create Date: 2026-12-23 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.models.base import UTCDateTime
from app.modules.scoring.models import FORMULA_V2_0_0_SEED

revision: str = "0003_scoring_v2_and_reflections"
down_revision: str | Sequence[str] | None = "0002b_configurable_platform_core"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Batch-add configurable minimum coverage % to user_settings (ARD-05 #3)
    with op.batch_alter_table("user_settings", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "scoring_min_coverage_pct",
                sa.Numeric(precision=5, scale=2),
                nullable=False,
                server_default=sa.text("50.00"),
            )
        )
        batch_op.create_check_constraint(
            op.f("ck_user_settings_min_coverage_pct"),
            "scoring_min_coverage_pct >= 0 AND scoring_min_coverage_pct <= 100",
        )

    # 2. Seed v2.0.0 formula version alongside untouched v1.0.0 (ARD-05 #8)
    formula_table = sa.table(
        "scoring_formula_versions",
        sa.column("version", sa.String(length=20)),
        sa.column("name", sa.String(length=120)),
        sa.column("description", sa.Text()),
        sa.column("rubric_definition_json", sa.JSON()),
        sa.column("is_deprecated", sa.Boolean()),
        sa.column("released_at_utc", UTCDateTime()),
    )
    op.bulk_insert(formula_table, [FORMULA_V2_0_0_SEED])

    # 3. daily_scores (DATABASE.md §3.3 #16)
    op.create_table(
        "daily_scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("formula_version", sa.String(length=20), nullable=False),
        sa.Column("total_score", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("coverage_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("min_coverage_pct_snapshot", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column(
            "active_trackers_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "scheduled_scored_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "is_valid_day",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("output_quality_index", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("consistency_index_14d", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("missing_policy_used", sa.String(length=30), nullable=False),
        sa.Column("config_snapshot_json", sa.JSON(), nullable=False),
        sa.Column(
            "is_current",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column("computed_at_utc", UTCDateTime(), nullable=False),
        sa.CheckConstraint(
            "total_score IS NULL OR (total_score >= 0 AND total_score <= 100)",
            name=op.f("ck_daily_scores_total_score_bounds"),
        ),
        sa.CheckConstraint(
            "coverage_pct >= 0 AND coverage_pct <= 100",
            name=op.f("ck_daily_scores_coverage_pct_bounds"),
        ),
        sa.CheckConstraint(
            "min_coverage_pct_snapshot >= 0 AND min_coverage_pct_snapshot <= 100",
            name=op.f("ck_daily_scores_min_coverage_pct_bounds"),
        ),
        sa.CheckConstraint(
            "active_trackers_count >= 0",
            name=op.f("ck_daily_scores_active_trackers_count"),
        ),
        sa.CheckConstraint(
            "scheduled_scored_count >= 0",
            name=op.f("ck_daily_scores_scheduled_scored_count"),
        ),
        sa.CheckConstraint(
            "output_quality_index IS NULL OR "
            "(output_quality_index >= 0 AND output_quality_index <= 100)",
            name=op.f("ck_daily_scores_output_quality_bounds"),
        ),
        sa.CheckConstraint(
            "consistency_index_14d IS NULL OR "
            "(consistency_index_14d >= 0 AND consistency_index_14d <= 100)",
            name=op.f("ck_daily_scores_consistency_index_bounds"),
        ),
        sa.CheckConstraint(
            "missing_policy_used IN ('normalize_active','neutral_baseline','zero_unlogged')",
            name=op.f("ck_daily_scores_missing_policy_used"),
        ),
        sa.ForeignKeyConstraint(
            ["formula_version"],
            ["scoring_formula_versions.version"],
            name=op.f("fk_daily_scores_formula_version_scoring_formula_versions"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_daily_scores_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_daily_scores")),
    )
    op.create_index(
        "uq_daily_scores_user_date_current",
        "daily_scores",
        ["user_id", "record_date"],
        unique=True,
        sqlite_where=sa.text("is_current = true"),
        postgresql_where=sa.text("is_current = true"),
    )
    op.create_index(
        "idx_daily_scores_user_date_curr",
        "daily_scores",
        ["user_id", "record_date", "is_current"],
        unique=False,
    )

    # 4. tracker_score_snapshots (DATABASE.md §3.3 #17)
    op.create_table(
        "tracker_score_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("daily_score_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("tracker_id", sa.Uuid(), nullable=True),
        sa.Column("tracker_name_snapshot", sa.String(length=100), nullable=False),
        sa.Column("weight_snapshot", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("rule_type_snapshot", sa.String(length=30), nullable=False),
        sa.Column("score", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("data_status", sa.String(length=20), nullable=False),
        sa.Column("inputs_snapshot_json", sa.JSON(), nullable=False),
        sa.CheckConstraint(
            "weight_snapshot >= 0",
            name=op.f("ck_tracker_score_snapshots_weight_snapshot"),
        ),
        sa.CheckConstraint(
            "score IS NULL OR (score >= 0 AND score <= 10)",
            name=op.f("ck_tracker_score_snapshots_score_bounds"),
        ),
        sa.CheckConstraint(
            "data_status IN ('logged','partial','rest_exempt','missing','not_scheduled')",
            name=op.f("ck_tracker_score_snapshots_data_status"),
        ),
        sa.ForeignKeyConstraint(
            ["daily_score_id"],
            ["daily_scores.id"],
            name=op.f("fk_tracker_score_snapshots_daily_score_id_daily_scores"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tracker_id"],
            ["trackers.id"],
            name=op.f("fk_tracker_score_snapshots_tracker_id_trackers"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_tracker_score_snapshots_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tracker_score_snapshots")),
    )
    op.create_index(
        "idx_tss_user_tracker",
        "tracker_score_snapshots",
        ["user_id", "tracker_id", "daily_score_id"],
        unique=False,
    )

    # 5. reflections (DATABASE.md §3.3 #18)
    op.create_table(
        "reflections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("period_type", sa.String(length=10), nullable=False),
        sa.Column("period_key", sa.String(length=10), nullable=False),
        sa.Column("mood_rating", sa.Integer(), nullable=True),
        sa.Column("energy_rating", sa.Integer(), nullable=True),
        sa.Column("wins_text", sa.Text(), nullable=True),
        sa.Column("friction_text", sa.Text(), nullable=True),
        sa.Column("next_focus_text", sa.Text(), nullable=True),
        sa.Column("missed_targets_json", sa.JSON(), nullable=True),
        sa.Column("freeform_markdown", sa.Text(), nullable=True),
        sa.Column(
            "honesty_check_completed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.CheckConstraint(
            "period_type IN ('daily','weekly','monthly')",
            name=op.f("ck_reflections_period_type"),
        ),
        sa.CheckConstraint(
            "mood_rating IS NULL OR (mood_rating BETWEEN 1 AND 5)",
            name=op.f("ck_reflections_mood_rating"),
        ),
        sa.CheckConstraint(
            "energy_rating IS NULL OR (energy_rating BETWEEN 1 AND 5)",
            name=op.f("ck_reflections_energy_rating"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_reflections_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reflections")),
        sa.UniqueConstraint(
            "user_id",
            "period_type",
            "period_key",
            name="uq_reflections_user_period",
        ),
    )
    op.create_index(
        "idx_reflections_user_type_key",
        "reflections",
        ["user_id", "period_type", "period_key"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("idx_reflections_user_type_key", table_name="reflections")
    op.drop_table("reflections")

    op.drop_index("idx_tss_user_tracker", table_name="tracker_score_snapshots")
    op.drop_table("tracker_score_snapshots")

    op.drop_index("idx_daily_scores_user_date_curr", table_name="daily_scores")
    op.drop_index("uq_daily_scores_user_date_current", table_name="daily_scores")
    op.drop_table("daily_scores")

    op.execute(
        sa.text(
            "UPDATE user_settings SET active_formula_version = 'v1.0.0' "
            "WHERE active_formula_version = 'v2.0.0'"
        )
    )
    op.execute(sa.text("DELETE FROM scoring_formula_versions WHERE version = 'v2.0.0'"))

    with op.batch_alter_table("user_settings", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_user_settings_min_coverage_pct"), type_="check")
        batch_op.drop_column("scoring_min_coverage_pct")
