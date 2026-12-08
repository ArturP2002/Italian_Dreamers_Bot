"""Track when inbox threads were viewed (badge clear after open).

Revision ID: 0019_message_viewed_at
Revises: 0018_product_limits_comments
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0019_message_viewed_at"
down_revision = "0018_product_limits_comments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "message_requests",
        sa.Column("recipient_viewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "message_requests",
        sa.Column("sender_viewed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("message_requests", "sender_viewed_at")
    op.drop_column("message_requests", "recipient_viewed_at")
