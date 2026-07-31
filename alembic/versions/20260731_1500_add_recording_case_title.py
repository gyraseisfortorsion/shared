"""Add concise LLM-generated case titles.

Revision ID: 20260731_1500
Revises: 20260729_0200
Create Date: 2026-07-31 15:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op
from shared.config import settings

revision = "20260731_1500"
down_revision = "20260729_0200"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "recordings",
        sa.Column("case_title", sa.Text(), nullable=True),
        schema=settings.db_schema or None,
    )


def downgrade() -> None:
    op.drop_column(
        "recordings",
        "case_title",
        schema=settings.db_schema or None,
    )
