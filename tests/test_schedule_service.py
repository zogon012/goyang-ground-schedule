import asyncio
from datetime import datetime

import pytest

from schedule_service import FAILURE_RETRY_SECONDS, ScheduleService
from schedule_store import ScheduleStore
from simple import ScheduleParseError


@pytest.mark.asyncio
async def test_collection_saves_snapshot(tmp_path, monkeypatch) -> None:
    service = ScheduleService(ScheduleStore(str(tmp_path / "schedules.db")), 180, 420)
    await service.initialize()
    payload = {"date": service._today_string(), "weekday": "토", "fields": {}}
    monkeypatch.setattr(service, "_collect_payload", lambda: payload)

    assert await service.collect_today()
    snapshot, metadata = await service.get_today()

    assert snapshot is not None
    assert snapshot.payload == payload
    assert metadata["fetched_at"] is not None


def test_store_returns_latest_snapshot(tmp_path) -> None:
    store = ScheduleStore(str(tmp_path / "schedules.db"))
    store.initialize()
    payload = {"date": "2026-10-31", "weekday": "토", "fields": {}}
    fetched_at = datetime.fromisoformat("2026-10-31T10:00:00+09:00")
    store.save_snapshot(payload, fetched_at)

    snapshot = store.get_latest_snapshot("2026-10-31")

    assert snapshot is not None
    assert snapshot.fetched_at == fetched_at


def test_store_skips_identical_snapshot(tmp_path) -> None:
    store = ScheduleStore(str(tmp_path / "schedules.db"))
    store.initialize()
    payload = {"date": "2026-10-31", "weekday": "토", "fields": {}}

    assert store.save_snapshot(payload, datetime.fromisoformat("2026-10-31T10:00:00+09:00"))
    assert not store.save_snapshot(payload, datetime.fromisoformat("2026-10-31T11:00:00+09:00"))
    assert len(store.get_available_dates()) == 1


@pytest.mark.asyncio
async def test_failed_collection_keeps_previous_snapshot(tmp_path, monkeypatch) -> None:
    service = ScheduleService(ScheduleStore(str(tmp_path / "schedules.db")), 180, 420)
    await service.initialize()
    payload = {"date": service._today_string(), "weekday": "토", "fields": {}}
    monkeypatch.setattr(service, "_collect_payload", lambda: payload)
    assert await service.collect_today()
    _, metadata = await service.get_today()
    assert not metadata["is_stale"]

    def fail() -> dict:
        raise ScheduleParseError("오늘의 경기 영역을 찾지 못했습니다.")

    monkeypatch.setattr(service, "_collect_payload", fail)
    assert not await service.collect_today()
    snapshot, metadata = await service.get_today()

    assert snapshot is not None
    assert snapshot.payload == payload
    assert metadata["is_stale"]
    assert metadata["last_error"] == "오늘의 경기 영역을 찾지 못했습니다."


@pytest.mark.parametrize(
    ("failures", "is_quick"),
    [(0, False), (1, True), (3, True), (4, False)],
)
def test_collector_retries_soon_only_after_few_failures(tmp_path, failures, is_quick) -> None:
    service = ScheduleService(ScheduleStore(str(tmp_path / "schedules.db")), 2700, 5400)

    delay_seconds = service._next_delay_seconds(failures)

    if is_quick:
        assert delay_seconds == FAILURE_RETRY_SECONDS
    else:
        assert 2700 <= delay_seconds <= 5400


@pytest.mark.asyncio
async def test_collector_recovers_after_failed_first_collection(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("schedule_service.FAILURE_RETRY_SECONDS", 0)
    service = ScheduleService(ScheduleStore(str(tmp_path / "schedules.db")), 2700, 5400)
    await service.initialize()
    payload = {"date": service._today_string(), "weekday": "토", "fields": {}}
    attempts = []

    def fail_once() -> dict:
        attempts.append(1)
        if len(attempts) == 1:
            raise ScheduleParseError("오늘의 경기 영역을 찾지 못했습니다.")
        return payload

    monkeypatch.setattr(service, "_collect_payload", fail_once)
    service.start()
    for _ in range(100):
        snapshot, metadata = await service.get_today()
        if snapshot is not None and metadata["last_error"] is None:
            break
        await asyncio.sleep(0.02)
    await service.stop()

    assert len(attempts) == 2
    assert snapshot is not None
    assert snapshot.payload == payload
