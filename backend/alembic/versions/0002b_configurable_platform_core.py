"""Create configurable platform core tables and 10 system starter templates.

Revision ID: 0002b_configurable_platform_core
Revises: 0002a_password_reset_tokens
Create Date: 2026-12-21 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from app.models.base import UTCDateTime
from app.modules.templates.starter_seeds import STARTER_TEMPLATE_SEEDS

revision: str = "0002b_configurable_platform_core"
down_revision: str | Sequence[str] | None = "0002a_password_reset_tokens"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.String(length=280), nullable=True),
        sa.Column(
            "icon",
            sa.String(length=40),
            server_default=sa.text("'folder'"),
            nullable=False,
        ),
        sa.Column(
            "color_token",
            sa.String(length=24),
            server_default=sa.text("'indigo'"),
            nullable=False,
        ),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_workspaces_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspaces")),
        sa.UniqueConstraint("user_id", "slug", name="uq_workspaces_user_slug"),
    )
    op.create_index(
        "idx_workspaces_user_order",
        "workspaces",
        ["user_id", "is_archived", "sort_order"],
        unique=False,
    )

    op.create_table(
        "tracker_categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("parent_category_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column(
            "icon",
            sa.String(length=40),
            server_default=sa.text("'tag'"),
            nullable=False,
        ),
        sa.Column(
            "color_token",
            sa.String(length=24),
            server_default=sa.text("'slate'"),
            nullable=False,
        ),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["parent_category_id"],
            ["tracker_categories.id"],
            name=op.f("fk_tracker_categories_parent_category_id_tracker_categories"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_tracker_categories_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_tracker_categories_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tracker_categories")),
    )
    op.create_index(
        "idx_tracker_categories_ws",
        "tracker_categories",
        ["user_id", "workspace_id", "parent_category_id", "sort_order"],
        unique=False,
    )

    op.create_table(
        "trackers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=True),
        sa.Column("category_id", sa.Uuid(), nullable=True),
        sa.Column("template_key", sa.String(length=64), nullable=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=400), nullable=True),
        sa.Column(
            "icon",
            sa.String(length=40),
            server_default=sa.text("'activity'"),
            nullable=False,
        ),
        sa.Column(
            "color_token",
            sa.String(length=24),
            server_default=sa.text("'indigo'"),
            nullable=False,
        ),
        sa.Column("entry_mode", sa.String(length=20), nullable=False),
        sa.Column(
            "tracking_mode",
            sa.String(length=20),
            server_default=sa.text("'manual_input'"),
            nullable=False,
        ),
        sa.Column("target_config_json", sa.JSON(), nullable=True),
        sa.Column("schedule_json", sa.JSON(), nullable=False),
        sa.Column("status_config_json", sa.JSON(), nullable=False),
        sa.Column(
            "show_in_calendar",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
        sa.Column(
            "visibility",
            sa.String(length=20),
            server_default=sa.text("'standard'"),
            nullable=False,
        ),
        sa.Column(
            "rating_enabled",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("rating_config_json", sa.JSON(), nullable=True),
        sa.Column(
            "scoring_enabled",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "scoring_weight",
            sa.Numeric(precision=6, scale=2),
            server_default=sa.text("10.00"),
            nullable=False,
        ),
        sa.Column("scoring_rule_type", sa.String(length=30), nullable=True),
        sa.Column("scoring_config_json", sa.JSON(), nullable=True),
        sa.Column("connector_key", sa.String(length=40), nullable=True),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("archived_at_utc", UTCDateTime(), nullable=True),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "entry_mode IN ('single_daily','multi_entry')",
            name=op.f("ck_trackers_entry_mode"),
        ),
        sa.CheckConstraint(
            "tracking_mode IN ('manual_input','yes_no')",
            name=op.f("ck_trackers_tracking_mode"),
        ),
        sa.CheckConstraint(
            "visibility IN ('standard','private')",
            name=op.f("ck_trackers_visibility"),
        ),
        sa.CheckConstraint(
            "scoring_weight >= 0",
            name=op.f("ck_trackers_scoring_weight"),
        ),
        sa.CheckConstraint(
            "scoring_rule_type IS NULL OR scoring_rule_type IN "
            "('binary','threshold_linear','cap_decay','target_band','scale_linear',"
            "'checklist_ratio','range_tiers','composite_weighted')",
            name=op.f("ck_trackers_scoring_rule_type"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["tracker_categories.id"],
            name=op.f("fk_trackers_category_id_tracker_categories"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_trackers_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_trackers_workspace_id_workspaces"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trackers")),
    )
    op.create_index(
        "idx_trackers_user_ws",
        "trackers",
        ["user_id", "workspace_id", "is_archived", "sort_order"],
        unique=False,
    )
    op.create_index(
        "idx_trackers_user_scoring",
        "trackers",
        ["user_id", "scoring_enabled", "is_archived"],
        unique=False,
    )
    op.create_index(
        "idx_trackers_user_vis",
        "trackers",
        ["user_id", "visibility", "is_archived"],
        unique=False,
    )

    op.create_table(
        "tracker_fields",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("tracker_id", sa.Uuid(), nullable=False),
        sa.Column("field_key", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.Column("field_type", sa.String(length=20), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=True),
        sa.Column(
            "is_required",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "is_primary_metric",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "aggregation_mode",
            sa.String(length=15),
            server_default=sa.text("'sum'"),
            nullable=False,
        ),
        sa.Column("default_value_json", sa.JSON(), nullable=True),
        sa.Column("validation_json", sa.JSON(), nullable=False),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "field_type IN ('boolean','number','duration','rating','checklist',"
            "'text','select','multi_select','currency','time_of_day')",
            name=op.f("ck_tracker_fields_field_type"),
        ),
        sa.CheckConstraint(
            "aggregation_mode IN ('sum','avg','latest','max','min','count')",
            name=op.f("ck_tracker_fields_aggregation_mode"),
        ),
        sa.ForeignKeyConstraint(
            ["tracker_id"],
            ["trackers.id"],
            name=op.f("fk_tracker_fields_tracker_id_trackers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_tracker_fields_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tracker_fields")),
        sa.UniqueConstraint("tracker_id", "field_key", name="uq_tracker_fields_tracker_key"),
    )
    op.create_index(
        "uq_tracker_fields_primary_metric",
        "tracker_fields",
        ["tracker_id"],
        unique=True,
        sqlite_where=sa.text("is_primary_metric = true AND is_archived = false"),
        postgresql_where=sa.text("is_primary_metric = true AND is_archived = false"),
    )
    op.create_index(
        "idx_tracker_fields_tracker",
        "tracker_fields",
        ["user_id", "tracker_id", "is_archived", "sort_order"],
        unique=False,
    )

    op.create_table(
        "tracker_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("tracker_id", sa.Uuid(), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("occurred_at_utc", UTCDateTime(), nullable=False),
        sa.Column("values_json", sa.JSON(), nullable=False),
        sa.Column("primary_numeric_value", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("primary_boolean_value", sa.Boolean(), nullable=True),
        sa.Column("target_snapshot_json", sa.JSON(), nullable=True),
        sa.Column("completion_ratio", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column(
            "computed_status_key",
            sa.String(length=40),
            server_default=sa.text("'unlogged'"),
            nullable=False,
        ),
        sa.Column("status_override_key", sa.String(length=40), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "source",
            sa.String(length=20),
            server_default=sa.text("'manual'"),
            nullable=False,
        ),
        sa.Column("client_entry_id", sa.String(length=64), nullable=True),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "completion_ratio IS NULL OR (completion_ratio >= 0 AND completion_ratio <= 1)",
            name=op.f("ck_tracker_entries_completion_ratio"),
        ),
        sa.CheckConstraint(
            "source IN ('manual','timer','telemetry','import')",
            name=op.f("ck_tracker_entries_source"),
        ),
        sa.ForeignKeyConstraint(
            ["tracker_id"],
            ["trackers.id"],
            name=op.f("fk_tracker_entries_tracker_id_trackers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_tracker_entries_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tracker_entries")),
    )
    op.create_index(
        "uq_tracker_entries_user_client_id",
        "tracker_entries",
        ["user_id", "client_entry_id"],
        unique=True,
        sqlite_where=sa.text("client_entry_id IS NOT NULL"),
        postgresql_where=sa.text("client_entry_id IS NOT NULL"),
    )
    op.create_index(
        "idx_tracker_entries_tracker_date",
        "tracker_entries",
        ["user_id", "tracker_id", "record_date", "occurred_at_utc"],
        unique=False,
    )
    op.create_index(
        "idx_tracker_entries_user_date",
        "tracker_entries",
        ["user_id", "record_date"],
        unique=False,
    )

    op.create_table(
        "tracker_daily_summaries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("tracker_id", sa.Uuid(), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("is_scheduled", sa.Boolean(), nullable=False),
        sa.Column(
            "is_exempt",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "entry_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("aggregated_value", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("field_aggregates_json", sa.JSON(), nullable=True),
        sa.Column("target_value", sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column("completion_ratio", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("status_key", sa.String(length=40), nullable=False),
        sa.Column("status_label_snapshot", sa.String(length=60), nullable=False),
        sa.Column("status_kind", sa.String(length=20), nullable=False),
        sa.Column(
            "status_source",
            sa.String(length=20),
            server_default=sa.text("'unlogged'"),
            nullable=False,
        ),
        sa.Column("status_color_token", sa.String(length=24), nullable=False),
        sa.Column("computed_rating", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("rating_scale_max", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("rating_explanation_json", sa.JSON(), nullable=True),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.CheckConstraint(
            "entry_count >= 0",
            name=op.f("ck_tracker_daily_summaries_entry_count"),
        ),
        sa.CheckConstraint(
            "completion_ratio IS NULL OR (completion_ratio >= 0 AND completion_ratio <= 1)",
            name=op.f("ck_tracker_daily_summaries_completion_ratio"),
        ),
        sa.CheckConstraint(
            "status_kind IN ('complete','partial','missed','neutral','unlogged')",
            name=op.f("ck_tracker_daily_summaries_status_kind"),
        ),
        sa.CheckConstraint(
            "status_source IN ('entry','manual_mark','exemption','unlogged')",
            name=op.f("ck_tracker_daily_summaries_status_source"),
        ),
        sa.ForeignKeyConstraint(
            ["tracker_id"],
            ["trackers.id"],
            name=op.f("fk_tracker_daily_summaries_tracker_id_trackers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_tracker_daily_summaries_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tracker_daily_summaries")),
        sa.UniqueConstraint(
            "user_id",
            "tracker_id",
            "record_date",
            name="uq_tds_user_tracker_date",
        ),
    )
    op.create_index(
        "idx_tds_user_date",
        "tracker_daily_summaries",
        ["user_id", "record_date"],
        unique=False,
    )
    op.create_index(
        "idx_tds_tracker_date",
        "tracker_daily_summaries",
        ["user_id", "tracker_id", "record_date"],
        unique=False,
    )

    op.create_table(
        "tracker_templates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("template_key", sa.String(length=64), nullable=False),
        sa.Column("scope", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=400), nullable=True),
        sa.Column("icon", sa.String(length=40), nullable=False),
        sa.Column("suggested_workspace_name", sa.String(length=80), nullable=True),
        sa.Column("definition_json", sa.JSON(), nullable=False),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "scope IN ('system_starter','user_custom')",
            name=op.f("ck_tracker_templates_scope"),
        ),
        sa.CheckConstraint(
            "(scope = 'system_starter' AND user_id IS NULL) OR "
            "(scope = 'user_custom' AND user_id IS NOT NULL)",
            name=op.f("ck_tracker_templates_scope_user"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_tracker_templates_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tracker_templates")),
    )
    op.create_index(
        "uq_tracker_templates_system_key",
        "tracker_templates",
        ["template_key"],
        unique=True,
        sqlite_where=sa.text("scope = 'system_starter'"),
        postgresql_where=sa.text("scope = 'system_starter'"),
    )
    op.create_index(
        "uq_tracker_templates_user_key",
        "tracker_templates",
        ["user_id", "template_key"],
        unique=True,
        sqlite_where=sa.text("scope = 'user_custom'"),
        postgresql_where=sa.text("scope = 'user_custom'"),
    )

    op.create_table(
        "dashboard_widgets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("widget_type", sa.String(length=30), nullable=False),
        sa.Column("title_override", sa.String(length=80), nullable=True),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column(
            "is_pinned",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "size",
            sa.String(length=10),
            server_default=sa.text("'md'"),
            nullable=False,
        ),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "widget_type IN ('score_ring','calendar_heatmap','tracker_kpi','tracker_quick_log',"
            "'workspace_summary','streak_xp','daily_notes')",
            name=op.f("ck_dashboard_widgets_widget_type"),
        ),
        sa.CheckConstraint(
            "size IN ('sm','md','lg')",
            name=op.f("ck_dashboard_widgets_size"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_dashboard_widgets_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dashboard_widgets")),
    )
    op.create_index(
        "idx_dashboard_widgets_user",
        "dashboard_widgets",
        ["user_id", "is_pinned", "sort_order"],
        unique=False,
    )

    op.create_table(
        "calendar_status_presets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("status_key", sa.String(length=40), nullable=False),
        sa.Column("label", sa.String(length=60), nullable=False),
        sa.Column("status_kind", sa.String(length=20), nullable=False),
        sa.Column("color_token", sa.String(length=24), nullable=False),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_default",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status_kind IN ('complete','partial','missed','neutral')",
            name=op.f("ck_calendar_status_presets_status_kind"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_calendar_status_presets_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_status_presets")),
        sa.UniqueConstraint(
            "user_id",
            "status_key",
            name="uq_calendar_status_presets_user_key",
        ),
    )
    op.create_index(
        "idx_csp_user_order",
        "calendar_status_presets",
        ["user_id", "is_archived", "sort_order"],
        unique=False,
    )

    op.create_table(
        "calendar_day_marks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("scope_type", sa.String(length=20), nullable=False),
        sa.Column("tracker_id", sa.Uuid(), nullable=True),
        sa.Column("preset_id", sa.Uuid(), nullable=True),
        sa.Column("status_key", sa.String(length=40), nullable=False),
        sa.Column("status_kind", sa.String(length=20), nullable=False),
        sa.Column("status_label_snapshot", sa.String(length=60), nullable=False),
        sa.Column("color_token_snapshot", sa.String(length=24), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at_utc", UTCDateTime(), nullable=False),
        sa.Column("updated_at_utc", UTCDateTime(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "scope_type IN ('overall','tracker')",
            name=op.f("ck_calendar_day_marks_scope_type"),
        ),
        sa.CheckConstraint(
            "status_kind IN ('complete','partial','missed','neutral')",
            name=op.f("ck_calendar_day_marks_status_kind"),
        ),
        sa.CheckConstraint(
            "(scope_type = 'overall' AND tracker_id IS NULL) OR "
            "(scope_type = 'tracker' AND tracker_id IS NOT NULL)",
            name=op.f("ck_calendar_day_marks_scope_tracker"),
        ),
        sa.ForeignKeyConstraint(
            ["preset_id"],
            ["calendar_status_presets.id"],
            name=op.f("fk_calendar_day_marks_preset_id_calendar_status_presets"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["tracker_id"],
            ["trackers.id"],
            name=op.f("fk_calendar_day_marks_tracker_id_trackers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_calendar_day_marks_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_day_marks")),
    )
    op.create_index(
        "uq_calendar_day_marks_overall",
        "calendar_day_marks",
        ["user_id", "record_date"],
        unique=True,
        sqlite_where=sa.text("scope_type = 'overall'"),
        postgresql_where=sa.text("scope_type = 'overall'"),
    )
    op.create_index(
        "uq_calendar_day_marks_tracker",
        "calendar_day_marks",
        ["user_id", "tracker_id", "record_date"],
        unique=True,
        sqlite_where=sa.text("scope_type = 'tracker'"),
        postgresql_where=sa.text("scope_type = 'tracker'"),
    )
    op.create_index(
        "idx_cdm_user_date",
        "calendar_day_marks",
        ["user_id", "record_date"],
        unique=False,
    )
    op.create_index(
        "idx_cdm_tracker_date",
        "calendar_day_marks",
        ["user_id", "tracker_id", "record_date"],
        unique=False,
    )

    templates_table = sa.table(
        "tracker_templates",
        sa.column("id", sa.Uuid()),
        sa.column("user_id", sa.Uuid()),
        sa.column("template_key", sa.String(length=64)),
        sa.column("scope", sa.String(length=20)),
        sa.column("name", sa.String(length=100)),
        sa.column("description", sa.String(length=400)),
        sa.column("icon", sa.String(length=40)),
        sa.column("suggested_workspace_name", sa.String(length=80)),
        sa.column("definition_json", sa.JSON()),
        sa.column("is_archived", sa.Boolean()),
        sa.column("created_at_utc", UTCDateTime()),
        sa.column("updated_at_utc", UTCDateTime()),
        sa.column("version", sa.Integer()),
    )
    op.bulk_insert(templates_table, STARTER_TEMPLATE_SEEDS)


def downgrade() -> None:
    op.drop_index("idx_cdm_tracker_date", table_name="calendar_day_marks")
    op.drop_index("idx_cdm_user_date", table_name="calendar_day_marks")
    op.drop_index("uq_calendar_day_marks_tracker", table_name="calendar_day_marks")
    op.drop_index("uq_calendar_day_marks_overall", table_name="calendar_day_marks")
    op.drop_table("calendar_day_marks")

    op.drop_index("idx_csp_user_order", table_name="calendar_status_presets")
    op.drop_table("calendar_status_presets")

    op.drop_index("idx_dashboard_widgets_user", table_name="dashboard_widgets")
    op.drop_table("dashboard_widgets")

    op.drop_index("uq_tracker_templates_user_key", table_name="tracker_templates")
    op.drop_index("uq_tracker_templates_system_key", table_name="tracker_templates")
    op.drop_table("tracker_templates")

    op.drop_index("idx_tds_tracker_date", table_name="tracker_daily_summaries")
    op.drop_index("idx_tds_user_date", table_name="tracker_daily_summaries")
    op.drop_table("tracker_daily_summaries")

    op.drop_index("idx_tracker_entries_user_date", table_name="tracker_entries")
    op.drop_index("idx_tracker_entries_tracker_date", table_name="tracker_entries")
    op.drop_index("uq_tracker_entries_user_client_id", table_name="tracker_entries")
    op.drop_table("tracker_entries")

    op.drop_index("idx_tracker_fields_tracker", table_name="tracker_fields")
    op.drop_index("uq_tracker_fields_primary_metric", table_name="tracker_fields")
    op.drop_table("tracker_fields")

    op.drop_index("idx_trackers_user_vis", table_name="trackers")
    op.drop_index("idx_trackers_user_scoring", table_name="trackers")
    op.drop_index("idx_trackers_user_ws", table_name="trackers")
    op.drop_table("trackers")

    op.drop_index("idx_tracker_categories_ws", table_name="tracker_categories")
    op.drop_table("tracker_categories")

    op.drop_index("idx_workspaces_user_order", table_name="workspaces")
    op.drop_table("workspaces")
