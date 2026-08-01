"""Shared PostgreSQL queue worker with concurrent, lock-safe processing."""
from __future__ import annotations

import asyncio
import logging
import signal
import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from shared.db import AsyncSessionLocal
from shared.models import Recording

logger = logging.getLogger(__name__)


class AbstractWorker(ABC):
    """Poll a PostgreSQL status queue using independent processing slots."""

    def __init__(self, poll_interval: float = 3.0, concurrency: int = 1) -> None:
        if concurrency < 1:
            raise ValueError("concurrency must be at least 1")
        self.poll_interval = poll_interval
        self.concurrency = concurrency
        self._running = False

    @abstractmethod
    def target_status(self) -> str: ...

    @abstractmethod
    def in_progress_status(self) -> str: ...

    @abstractmethod
    def lock_minutes(self) -> int: ...

    @abstractmethod
    async def process(self, row_id: uuid.UUID) -> None:
        """Process a claimed row and persist its success status."""
        ...

    async def run(self) -> None:
        """Run polling slots until SIGTERM or SIGINT requests shutdown."""
        self._running = True
        self._install_signal_handlers()
        logger.info(
            "%s started: status=%s concurrency=%d poll_interval=%.1fs",
            self.__class__.__name__,
            self.target_status(),
            self.concurrency,
            self.poll_interval,
        )
        async with asyncio.TaskGroup() as group:
            for slot in range(self.concurrency):
                group.create_task(self._run_slot(slot))

    async def _run_slot(self, slot: int) -> None:
        """Continuously claim and process work for one concurrency slot."""
        while self._running:
            try:
                claimed = await self._claim_next()
                if claimed:
                    await self._run_process(claimed)
                else:
                    await asyncio.sleep(self.poll_interval)
            except Exception:
                logger.exception("Unexpected error in polling slot %d", slot)
                await asyncio.sleep(self.poll_interval)

    async def stop(self) -> None:
        self._running = False
        logger.info("%s stopping after active items complete", self.__class__.__name__)

    async def run_once(self) -> uuid.UUID | None:
        """Claim and process at most one item for request-scoped runtimes."""
        claimed = await self._claim_next()
        if claimed is None:
            return None
        await self._run_process(claimed)
        return claimed

    async def _claim_next(self) -> uuid.UUID | None:
        """Atomically claim the oldest available row without blocking peers."""
        async with AsyncSessionLocal() as session:
            async with session.begin():
                result = await session.execute(
                    select(Recording)
                    .where(
                        Recording.status == self.target_status(),
                        (
                            Recording.locked_until.is_(None)
                            | (Recording.locked_until < datetime.now(UTC))
                        ),
                    )
                    .order_by(Recording.recorded_at.asc())
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
                recording = result.scalar_one_or_none()
                if recording is None:
                    return None

                recording.status = self.in_progress_status()
                recording.locked_until = datetime.now(UTC) + timedelta(
                    minutes=self.lock_minutes()
                )
                session.add(recording)
                logger.info(
                    "Claimed recording %s: %s -> %s",
                    recording.id,
                    self.target_status(),
                    self.in_progress_status(),
                )
                return recording.id

    async def _run_process(self, row_id: uuid.UUID) -> None:
        """Run business logic and preserve errors for lock-expiry recovery."""
        try:
            await self.process(row_id)
        except Exception as exc:
            async with AsyncSessionLocal() as session:
                recording = await session.get(Recording, row_id)
                if recording is not None:
                    recording.error_message = str(exc)
                    session.add(recording)
                    await session.commit()
            logger.exception("Processing recording %s failed", row_id)
            return

        logger.info("Processed recording %s", row_id)

    def _install_signal_handlers(self) -> None:
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, lambda: asyncio.create_task(self.stop()))
