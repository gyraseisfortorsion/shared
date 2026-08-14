"""Add diarized dialog turns to recordings.

Revision ID: 20260815_1200
Revises: 20260731_1500
Create Date: 2026-08-15 12:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op
from shared.config import settings

revision = "20260815_1200"
down_revision = "20260731_1500"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nullable with no default, so this is a metadata-only change on Postgres —
    # no table rewrite and no lock held over the existing rows.
    op.add_column(
        "recordings",
        sa.Column("dialog", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        schema=settings.db_schema,
    )


def downgrade() -> None:
    op.drop_column("recordings", "dialog", schema=settings.db_schema)
