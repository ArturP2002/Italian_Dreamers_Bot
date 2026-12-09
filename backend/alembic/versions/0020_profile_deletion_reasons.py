"""Store exit survey reason when a user deletes their profile.

Revision ID: 0020_profile_deletion_reasons
Revises: 0019_message_viewed_at
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0020_profile_deletion_reasons"
down_revision = "0019_message_viewed_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "profile_deletion_reasons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("profile_id", sa.Integer(), nullable=True),
        sa.Column("reason_code", sa.String(length=64), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_profile_deletion_reasons_user_id", "profile_deletion_reasons", ["user_id"])
    op.create_index(
        "ix_profile_deletion_reasons_reason_code", "profile_deletion_reasons", ["reason_code"]
    )
    op.create_index(
        "ix_profile_deletion_reasons_created_at", "profile_deletion_reasons", ["created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_profile_deletion_reasons_created_at", table_name="profile_deletion_reasons")
    op.drop_index("ix_profile_deletion_reasons_reason_code", table_name="profile_deletion_reasons")
    op.drop_index("ix_profile_deletion_reasons_user_id", table_name="profile_deletion_reasons")
    op.drop_table("profile_deletion_reasons")
