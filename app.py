import asyncio
import contextlib
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

import pytz
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from history_writer import HistoryWriter
from schedule_service import ScheduleService
from schedule_store import ScheduleStore
from weather_service import WeatherService, WeatherUnavailableError

VERSION = "1.6.0"
LOG_LEVEL = os.getenv("LOG_LEVEL", "WARNING").upper()
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/schedules.db")
HISTORY_PATH = os.getenv("HISTORY_PATH", "data/history")
REFRESH_MIN_SECONDS = int(os.getenv("REFRESH_MIN_SECONDS", "2700"))
REFRESH_MAX_SECONDS = int(os.getenv("REFRESH_MAX_SECONDS", "5400"))
COLLECTOR_ENABLED = os.getenv("COLLECTOR_ENABLED", "true").lower() == "true"

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.WARNING),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

schedule_service = ScheduleService(
    store=ScheduleStore(DATABASE_PATH),
    refresh_min_seconds=REFRESH_MIN_SECONDS,
    refresh_max_seconds=REFRESH_MAX_SECONDS,
    history_writer=HistoryWriter(HISTORY_PATH),
)
weather_service = WeatherService()


async def _collect_initial_schedule() -> None:
    if not await schedule_service.collect_today():
        logger.warning("초기 예약 현황 수집에 실패했습니다.")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await schedule_service.initialize()
    initial_task: asyncio.Task[None] | None = None
    # 수집은 백그라운드에서 돌려 첫 수집이 느려도 서버가 바로 응답하게 한다.
    # 수집기는 시작하자마자 한 번 수집하므로 따로 첫 수집을 하지 않는다.
    if COLLECTOR_ENABLED:
        schedule_service.start()
    else:
        snapshot, _ = await schedule_service.get_today()
        if snapshot is None:
            initial_task = asyncio.create_task(_collect_initial_schedule())
    yield
    if initial_task is not None and not initial_task.done():
        initial_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await initial_task
    await schedule_service.stop()


app = FastAPI(title="축구장 예약 현황 API", version=VERSION, lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root() -> FileResponse:
    return FileResponse("static/index.html")


@app.get("/current-time")
async def get_current_time() -> dict[str, Any]:
    kst = pytz.timezone("Asia/Seoul")
    now = datetime.now(kst)
    return {
        "current_time": now.strftime("%H:%M:%S"),
        "current_hour": now.hour,
        "current_minute": now.minute,
        "current_second": now.second,
        "timestamp": now.isoformat(),
    }


@app.get("/today")
async def get_today_schedule() -> dict[str, Any]:
    snapshot, metadata = await schedule_service.get_today()
    if snapshot is None:
        raise HTTPException(
            status_code=503,
            detail={"message": "수집된 예약 데이터가 없습니다.", "metadata": metadata},
        )
    return {**snapshot.payload, "metadata": metadata}


@app.get("/schedule")
async def get_schedule(date: str) -> dict[str, Any]:
    try:
        target_date = datetime.strptime(date, "%Y-%m-%d").date().isoformat()
    except ValueError as error:
        raise HTTPException(status_code=400, detail="날짜 형식은 YYYY-MM-DD여야 합니다.") from error

    snapshot, metadata = await schedule_service.get_schedule(target_date)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="해당 날짜의 저장된 예약 데이터가 없습니다.")
    return {**snapshot.payload, "metadata": metadata}


@app.get("/weather")
async def get_weather(date: str) -> dict[str, Any]:
    try:
        target_date = datetime.strptime(date, "%Y-%m-%d").date().isoformat()
    except ValueError as error:
        raise HTTPException(status_code=400, detail="날짜 형식은 YYYY-MM-DD여야 합니다.") from error

    try:
        return await weather_service.get_hourly(target_date)
    except WeatherUnavailableError as error:
        raise HTTPException(status_code=503, detail="날씨 정보를 가져오지 못했습니다.") from error


@app.get("/available-dates")
async def get_available_dates() -> dict[str, list[dict[str, str]]]:
    return {"dates": await schedule_service.get_available_dates()}


@app.get("/today/raw")
async def get_today_schedule_raw() -> dict[str, Any]:
    snapshot, _ = await schedule_service.get_today()
    if snapshot is None:
        raise HTTPException(status_code=503, detail="수집된 예약 데이터가 없습니다.")
    return snapshot.payload.get("fields", {})


@app.get("/health")
async def health_check() -> dict[str, Any]:
    snapshot, metadata = await schedule_service.get_today()
    return {
        "status": "healthy" if snapshot is not None else "degraded",
        "version": VERSION,
        "data_available": snapshot is not None,
        "collector_enabled": COLLECTOR_ENABLED,
        "metadata": metadata,
    }
