"""Product limits, catalog impressions, comment notify, bot heartbeat.

Revision ID: 0018_product_limits_comments
Revises: 0017_plus_only_shift
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0018_product_limits_comments"
down_revision = "0017_plus_only_shift"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(length=64), primary_key=True),
        sa.Column("value", sa.String(length=255), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "user_daily_usage",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("usage_date", sa.Date(), nullable=False),
        sa.Column("catalog_views", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("likes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("new_chats", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "usage_date", name="uq_user_daily_usage_day"),
    )
    op.create_index("ix_user_daily_usage_user_id", "user_daily_usage", ["user_id"])
    op.create_index("ix_user_daily_usage_usage_date", "user_daily_usage", ["usage_date"])

    op.create_table(
        "catalog_impressions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("profile_id", sa.Integer(), sa.ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "profile_id", name="uq_catalog_impressions_user_profile"),
    )
    op.create_index("ix_catalog_impressions_user_id", "catalog_impressions", ["user_id"])
    op.create_index("ix_catalog_impressions_profile_id", "catalog_impressions", ["profile_id"])

    op.add_column(
        "users",
        sa.Column(
            "comment_reply_notify",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
    )
    op.add_column(
        "users",
        sa.Column("last_unlimited_until", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "last_unlimited_until")
    op.drop_column("users", "comment_reply_notify")
    op.drop_index("ix_catalog_impressions_profile_id", table_name="catalog_impressions")
    op.drop_index("ix_catalog_impressions_user_id", table_name="catalog_impressions")
    op.drop_table("catalog_impressions")
    op.drop_index("ix_user_daily_usage_usage_date", table_name="user_daily_usage")
    op.drop_index("ix_user_daily_usage_user_id", table_name="user_daily_usage")
    op.drop_table("user_daily_usage")
    op.drop_table("app_settings")
