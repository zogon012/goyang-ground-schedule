import asyncio
from typing import Any

import requests
from fastapi.testclient import TestClient

import app as app_module
from weather_service import WeatherService, WeatherUnavailableError

SAMPLE_BODY = {
    "hourly": {
        "time": ["2026-12-18T07:00", "2026-12-18T08:00"],
        "temperature_2m": [-3.9, -2.5],
        "apparent_temperature": [-8.1, -6.4],
        "precipitation_probability": [0, 40],
        "precipitation": [0.0, 0.3],
        "weather_code": [0, 61],
    }
}


class FakeResponse:
    def __init__(self, body: dict[str, Any]) -> None:
        self._body = body

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self._body


def test_weather_service_parses_hourly_and_caches(monkeypatch) -> None:
    calls: list[dict[str, Any]] = []

    def fake_get(url: str, params: dict[str, Any], timeout: int) -> FakeResponse:
        calls.append(params)
        return FakeResponse(SAMPLE_BODY)

    monkeypatch.setattr(requests, "get", fake_get)
    service = WeatherService()

    first = asyncio.run(service.get_hourly("2026-12-18"))
    second = asyncio.run(service.get_hourly("2026-12-18"))

    assert first == second
    assert len(calls) == 1
    assert calls[0]["start_date"] == "2026-12-18"
    assert first["hours"]["8"] == {
        "temperature": -2.5,
        "apparent_temperature": -6.4,
        "precipitation_probability": 40,
        "precipitation": 0.3,
        "weather_code": 61,
    }


def test_weather_service_raises_on_request_error(monkeypatch) -> None:
    def failing_get(*_: Any, **__: Any) -> FakeResponse:
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(requests, "get", failing_get)
    service = WeatherService()

    try:
        asyncio.run(service.get_hourly("2026-12-18"))
    except WeatherUnavailableError:
        return
    raise AssertionError("WeatherUnavailableError가 발생해야 합니다.")


def test_weather_endpoint_returns_hours(monkeypatch) -> None:
    async def fake_hourly(target_date: str) -> dict[str, Any]:
        return {"date": target_date, "source": "test", "hours": {"7": {"temperature": 1.0}}}

    monkeypatch.setattr(app_module.weather_service, "get_hourly", fake_hourly)
    response = TestClient(app_module.app).get("/weather", params={"date": "2026-12-18"})

    assert response.status_code == 200
    assert response.json()["hours"]["7"]["temperature"] == 1.0


def test_weather_endpoint_rejects_bad_date() -> None:
    response = TestClient(app_module.app).get("/weather", params={"date": "20261218"})
    assert response.status_code == 400


def test_weather_endpoint_returns_503_when_unavailable(monkeypatch) -> None:
    async def failing_hourly(_: str) -> dict[str, Any]:
        raise WeatherUnavailableError("offline")

    monkeypatch.setattr(app_module.weather_service, "get_hourly", failing_hourly)
    response = TestClient(app_module.app).get("/weather", params={"date": "2026-12-18"})

    assert response.status_code == 503
