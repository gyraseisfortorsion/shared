"""Relax legacy recording columns for S3-backed ingest.

Revision ID: 20260616_2059
Revises: 20260616_2019
Create Date: 2026-06-16 20:59:00.000000
"""
from __future__ import annotations

from alembic import op

revision = "20260616_2059"
down_revision = "20260616_2019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'recordings'
                  AND column_name = 'audio_data'
            ) THEN
                ALTER TABLE recordings ALTER COLUMN audio_data DROP NOT NULL;
            END IF;

            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'recordings'
                  AND column_name = 'created_at'
            ) THEN
                ALTER TABLE recordings ALTER COLUMN created_at DROP NOT NULL;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'recordings'
                  AND column_name = 'audio_data'
            ) THEN
                UPDATE recordings SET audio_data = ''::bytea WHERE audio_data IS NULL;
                ALTER TABLE recordings ALTER COLUMN audio_data SET NOT NULL;
            END IF;

            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'recordings'
                  AND column_name = 'created_at'
            ) THEN
                UPDATE recordings SET created_at = uploaded_at WHERE created_at IS NULL;
                ALTER TABLE recordings ALTER COLUMN created_at SET NOT NULL;
            END IF;
        END
        $$;
        """
    )
