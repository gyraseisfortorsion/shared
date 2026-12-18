"""SQLAlchemy ORM models shared across all server components."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    UUID,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from shared.config import settings


class RecordingStatus(str, enum.Enum):
    PENDING_FILTER = "PENDING_FILTER"
    FILTERING = "FILTERING"
    FILTER_FAILED = "FILTER_FAILED"
    SAVED = "SAVED"
    TRANSCRIBING = "TRANSCRIBING"
    TRANSCRIBED = "TRANSCRIBED"
    ANALYZING = "ANALYZING"
    ANALYZED = "ANALYZED"
    FAILED = "FAILED"


class Base(DeclarativeBase):
    metadata = MetaData(schema=settings.db_schema or None)


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    location: Mapped[str | None] = mapped_column(Text, nullable=True)
    api_key_hash: Mapped[str] = mapped_column(Text, nullable=False)
    license_key_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    machine_fingerprint_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="active")
    app_version: Mapped[str | None] = mapped_column(Text, nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class LicenseKey(Base):
    __tablename__ = "license_keys"
    __table_args__ = (
        CheckConstraint(
            """
            (is_activated = false AND activated_device_id IS NULL AND activated_at IS NULL)
            OR
            (is_activated = true AND activated_device_id IS NOT NULL AND activated_at IS NOT NULL)
            """,
            name="ck_license_keys_activation_state",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    key_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    key_hint: Mapped[str] = mapped_column(Text, nullable=False)
    is_activated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )
    activated_device_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(f"{settings.db_schema}.devices.id", ondelete="RESTRICT"),
        nullable=True,
        unique=True,
    )
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class Recording(Base):
    __tablename__ = "recordings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    device_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    s3_key: Mapped[str] = mapped_column(Text, nullable=False)
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    duration_s: Mapped[float | None] = mapped_column(Float, nullable=True)

    # recorded_at is parsed from the filename timestamp — accurate even during offline periods
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    status: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=RecordingStatus.SAVED,
        index=True,
    )
    # Set when a worker claims the row; reaper resets rows where locked_until < NOW()
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Populated by TranscriptionWorker
    # A submitted Yotta job must survive worker restarts and polling retries.
    yotta_job_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    yotta_submission_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    transcription: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Diarized turns from the STT provider:
    #   [{"role": "клиент"|"продавец"|null, "spk": 0|1|null,
    #     "text": str, "start": float|null, "end": float|null}, ...]
    # NULL for recordings transcribed before diarization existed; [] when the
    # provider returned no turns. Kept raw so the API owns the presentation.
    dialog: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    transcribed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Populated by LLMWorker
    is_rejection: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    rejection_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    possible_drug_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_upsell: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    upsell_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    upsell_product_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    case_title: Mapped[str | None] = mapped_column(Text, nullable=True)
    analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
