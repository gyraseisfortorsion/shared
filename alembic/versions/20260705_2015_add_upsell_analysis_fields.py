"""Add explicit upsell analysis fields to recordings.

Revision ID: 20260705_2015
Revises: 20260621_1219
Create Date: 2026-07-05 20:15:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op
from shared.config import settings

revision = "20260705_2015"
down_revision = "20260621_1219"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "recordings",
        sa.Column("is_upsell", sa.Boolean(), nullable=True),
        schema=settings.db_schema,
    )
    op.add_column(
        "recordings",
        sa.Column("upsell_explanation", sa.Text(), nullable=True),
        schema=settings.db_schema,
    )
    op.add_column(
        "recordings",
        sa.Column("upsell_product_name", sa.Text(), nullable=True),
        schema=settings.db_schema,
    )


def downgrade() -> None:
    op.drop_column("recordings", "upsell_product_name", schema=settings.db_schema)
    op.drop_column("recordings", "upsell_explanation", schema=settings.db_schema)
    op.drop_column("recordings", "is_upsell", schema=settings.db_schema)
