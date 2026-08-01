from __future__ import annotations

import asyncio
import uuid

import pytest

from shared.worker_base import AbstractWorker


class ConcurrentWorker(AbstractWorker):
    def __init__(self, item_count: int, concurrency: int) -> None:
        super().__init__(poll_interval=0.001, concurrency=concurrency)
        self.items = [uuid.uuid4() for _ in range(item_count)]
        self.claim_lock = asyncio.Lock()
        self.active = 0
        self.max_active = 0
        self.processed: list[uuid.UUID] = []

    def target_status(self) -> str:
        return "READY"

    def in_progress_status(self) -> str:
        return "WORKING"

    def lock_minutes(self) -> int:
        return 1

    async def _claim_next(self) -> uuid.UUID | None:
        async with self.claim_lock:
            return self.items.pop() if self.items else None

    async def process(self, row_id: uuid.UUID) -> None:
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        await asyncio.sleep(0.01)
        self.processed.append(row_id)
        self.active -= 1
        if len(self.processed) == 8:
            await self.stop()

    def _install_signal_handlers(self) -> None:
        pass


@pytest.mark.asyncio
async def test_worker_processes_multiple_rows_concurrently() -> None:
    worker = ConcurrentWorker(item_count=8, concurrency=4)

    await asyncio.wait_for(worker.run(), timeout=1)

    assert len(worker.processed) == 8
    assert worker.max_active == 4


def test_worker_rejects_invalid_concurrency() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        ConcurrentWorker(item_count=1, concurrency=0)
