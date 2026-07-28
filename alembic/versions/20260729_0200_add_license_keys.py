"""Add database-backed activation license keys.

Revision ID: 20260729_0200
Revises: 20260705_2015
Create Date: 2026-07-29 02:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op
from shared.config import settings

revision = "20260729_0200"
down_revision = "20260705_2015"
branch_labels = None
depends_on = None


def _device_reference() -> str:
    schema = settings.db_schema.strip()
    if schema:
        return f"{schema}.devices.id"
    return "devices.id"


def upgrade() -> None:
    schema = settings.db_schema or None
    op.create_table(
        "license_keys",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("key_hash", sa.Text(), nullable=False),
        sa.Column("key_hint", sa.Text(), nullable=False),
        sa.Column(
            "is_activated",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("activated_device_id", sa.UUID(), nullable=True),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            """
            (is_activated = false AND activated_device_id IS NULL AND activated_at IS NULL)
            OR
            (is_activated = true AND activated_device_id IS NOT NULL AND activated_at IS NOT NULL)
            """,
            name="ck_license_keys_activation_state",
        ),
        sa.ForeignKeyConstraint(
            ["activated_device_id"],
            [_device_reference()],
            name="fk_license_keys_activated_device_id_devices",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("activated_device_id"),
        sa.UniqueConstraint("key_hash"),
        schema=schema,
    )
    op.create_index(
        "ix_license_keys_is_activated",
        "license_keys",
        ["is_activated"],
        unique=False,
        schema=schema,
    )


def downgrade() -> None:
    schema = settings.db_schema or None
    op.drop_index(
        "ix_license_keys_is_activated",
        table_name="license_keys",
        schema=schema,
    )
    op.drop_table("license_keys", schema=schema)
