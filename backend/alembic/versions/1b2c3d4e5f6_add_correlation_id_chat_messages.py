"""Add correlation_id to chat_messages

Revision ID: 1b2c3d4e5f6
Revises: eaef192517ae
Create Date: 2025-11-01 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "eaef192517ae"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: add correlation_id column to chat_messages."""
    op.add_column(
        "chat_messages",
        sa.Column("correlation_id", postgresql.UUID(), nullable=True),
    )
    op.create_index(
        op.f("ix_chat_messages_correlation_id"),
        "chat_messages",
        ["correlation_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema: remove correlation_id column."""
    op.drop_index(
        op.f("ix_chat_messages_correlation_id"), table_name="chat_messages"
    )
    op.drop_column("chat_messages", "correlation_id")
