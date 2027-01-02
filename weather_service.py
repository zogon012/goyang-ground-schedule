import asyncio
import logging
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

GOYANG_LATITUDE = 37.6584
GOYANG_LONGITUDE = 126.8320
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_FIELDS = (
    "temperature_2m,apparent_temperature,precipitation_probability,precipitation,weather_code"
)
CACHE_SECONDS = 1800
REQUEST_TIMEOUT_SECONDS = 10


class WeatherUnavailableError(Exception):
    """날씨 정보를 가져오지 못했을 때 발생합니다."""


class WeatherService:
    def __init__(self, cache_seconds: int = CACHE_SECONDS) -> None:
        self._cache_seconds = cache_seconds
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}

    async def get_hourly(self, target_date: str) -> dict[str, Any]:
        cached = self._cache.get(target_date)
        if cached and time.monotonic() - cached[0] < self._cache_seconds:
            return cached[1]
        result = await asyncio.to_thread(self._fetch, target_date)
        self._cache[target_date] = (time.monotonic(), result)
        return result

    def _fetch(self, target_date: str) -> dict[str, Any]:
        params = {
            "latitude": GOYANG_LATITUDE,
            "longitude": GOYANG_LONGITUDE,
            "hourly": HOURLY_FIELDS,
            "timezone": "Asia/Seoul",
            "start_date": target_date,
            "end_date": target_date,
        }
        try:
            response = requests.get(FORECAST_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()
            return self._parse(target_date, response.json())
        except (requests.RequestException, ValueError, KeyError) as error:
            logger.warning("날씨 조회 실패: %s", error)
            raise WeatherUnavailableError(str(error)) from error

    @staticmethod
    def _parse(target_date: str, body: dict[str, Any]) -> dict[str, Any]:
        hourly = body["hourly"]
        hours: dict[str, dict[str, Any]] = {}
        for index, stamp in enumerate(hourly["time"]):
            hour = int(stamp[11:13])
            hours[str(hour)] = {
                "temperature": hourly["temperature_2m"][index],
                "apparent_temperature": hourly["apparent_temperature"][index],
                "precipitation_probability": hourly["precipitation_probability"][index],
                "precipitation": hourly["precipitation"][index],
                "weather_code": hourly["weather_code"][index],
            }
        return {"date": target_date, "source": "Open-Meteo", "hours": hours}
