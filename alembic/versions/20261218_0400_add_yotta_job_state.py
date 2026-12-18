"""Persist Yotta transcription jobs across worker retries.

Revision ID: 20261218_0400
Revises: 20260815_1200
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op
from shared.config import settings

revision = "20261218_0400"
down_revision = "20260815_1200"
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema = settings.db_schema or None
    op.add_column("recordings", sa.Column("yotta_job_id", sa.Text()), schema=schema)
    op.add_column(
        "recordings",
        sa.Column("yotta_submission_started_at", sa.DateTime(timezone=True)),
        schema=schema,
    )


def downgrade() -> None:
    schema = settings.db_schema or None
    op.drop_column("recordings", "yotta_submission_started_at", schema=schema)
    op.drop_column("recordings", "yotta_job_id", schema=schema)
