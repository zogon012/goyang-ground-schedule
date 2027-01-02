import asyncio
import json
import logging
import random
from datetime import datetime, timedelta
from typing import Any

from simple import KST, get_today_complete_info_json
from history_writer import HistoryWriter
from schedule_store import ScheduleSnapshot, ScheduleStore

logger = logging.getLogger(__name__)

FAILURE_RETRY_SECONDS = 60
MAX_FAILURE_RETRIES = 3


class ScheduleService:
    def __init__(
        self,
        store: ScheduleStore,
        refresh_min_seconds: int,
        refresh_max_seconds: int,
        history_writer: HistoryWriter | None = None,
    ) -> None:
        if refresh_min_seconds <= 0 or refresh_max_seconds < refresh_min_seconds:
            raise ValueError("유효하지 않은 수집 주기입니다.")

        self._store = store
        self._refresh_min_seconds = refresh_min_seconds
        self._refresh_max_seconds = refresh_max_seconds
        self._history_writer = history_writer
        self._next_refresh_at: datetime | None = None
        self._last_error: str | None = None
        self._collector_task: asyncio.Task[None] | None = None

    async def initialize(self) -> None:
        await asyncio.to_thread(self._store.initialize)

    async def get_schedule(self, target_date: str) -> tuple[ScheduleSnapshot | None, dict[str, Any]]:
        snapshot = await asyncio.to_thread(self._store.get_latest_snapshot, target_date)
        return snapshot, self.status(snapshot)

    async def get_today(self) -> tuple[ScheduleSnapshot | None, dict[str, Any]]:
        return await self.get_schedule(self._today_string())

    async def get_available_dates(self) -> list[dict[str, str]]:
        dates = await asyncio.to_thread(self._store.get_available_dates)
        return [{"date": date_value, "fetched_at": fetched_at.isoformat()} for date_value, fetched_at in dates]

    async def collect_today(self) -> bool:
        started_at = self._now()
        target_date = self._today_string()
        try:
            payload = await asyncio.to_thread(self._collect_payload)
            completed_at = self._now()
            changed = await asyncio.to_thread(self._store.save_snapshot, payload, completed_at)
            if changed and self._history_writer is not None:
                await asyncio.to_thread(self._history_writer.write_snapshot, payload, completed_at)
            await asyncio.to_thread(
                self._store.save_collection_run,
                target_date,
                started_at,
                completed_at,
                "success",
            )
            self._last_error = None
            logger.info("예약 현황 수집 완료: %s", target_date)
            return True
        except Exception as error:
            completed_at = self._now()
            self._last_error = str(error)
            await asyncio.to_thread(
                self._store.save_collection_run,
                target_date,
                started_at,
                completed_at,
                "failure",
                self._last_error,
            )
            logger.exception("예약 현황 수집 실패")
            return False

    def start(self) -> None:
        if self._collector_task is None:
            self._collector_task = asyncio.create_task(self._run_collector())

    async def stop(self) -> None:
        if self._collector_task is None:
            return
        self._collector_task.cancel()
        try:
            await self._collector_task
        except asyncio.CancelledError:
            pass
        self._collector_task = None

    def status(self, snapshot: ScheduleSnapshot | None) -> dict[str, Any]:
        now = self._now()
        stale_after = timedelta(seconds=self._refresh_max_seconds * 2)
        is_stale = (
            snapshot is None
            or self._last_error is not None
            or now - snapshot.fetched_at > stale_after
        )
        return {
            "fetched_at": snapshot.fetched_at.isoformat() if snapshot else None,
            "next_refresh_at": self._next_refresh_at.isoformat() if self._next_refresh_at else None,
            "is_stale": is_stale,
            "last_error": self._last_error,
        }

    async def _run_collector(self) -> None:
        failures = 0
        while True:
            failures = 0 if await self.collect_today() else failures + 1
            delay_seconds = self._next_delay_seconds(failures)
            self._next_refresh_at = self._now() + timedelta(seconds=delay_seconds)
            await asyncio.sleep(delay_seconds)

    def _next_delay_seconds(self, failures: int) -> int:
        # 실패하면 잠시 뒤 다시 시도하되, 계속 실패하면 원본 사이트에 부담을 주지 않게 평소 주기로 돌아간다.
        if 0 < failures <= MAX_FAILURE_RETRIES:
            return FAILURE_RETRY_SECONDS
        return random.randint(self._refresh_min_seconds, self._refresh_max_seconds)

    @staticmethod
    def _collect_payload() -> dict[str, Any]:
        return json.loads(get_today_complete_info_json())

    @staticmethod
    def _now() -> datetime:
        return datetime.now(KST)

    @staticmethod
    def _today_string() -> str:
        return datetime.now(KST).date().isoformat()
