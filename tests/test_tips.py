import json
import re
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

import app as app_module

STATIC_DIR = Path(app_module.__file__).parent / "static"
PAGE = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
TIPS: dict[str, dict[str, Any]] = json.loads((STATIC_DIR / "tips.json").read_text(encoding="utf-8"))
ALL_TIPS = [text for group in TIPS.values() for text in group["tips"]]
MAX_WEATHER_LENGTH = 24
MAX_LENGTH = 38


def _find_in_page(pattern: str) -> str:
    found = re.search(pattern, PAGE, re.DOTALL)
    assert found is not None, pattern
    return found.group(1)


def _table(name: str) -> dict[str, set[str]]:
    """화면 코드의 상황별 묶음 표를 읽는다."""
    body = _find_in_page(rf"const {name} = \{{(.*?)\n        \}};")
    rows = re.findall(r"(\w+): \[(.*?)\]", body)
    return {state: set(re.findall(r"'(\w+)'", keys)) for state, keys in rows}


def _list(name: str) -> set[str]:
    return set(re.findall(r"'(\w+)'", _find_in_page(rf"const {name} = \[(.*?)\];")))


def _returned_states(function: str) -> set[str]:
    body = _find_in_page(rf"function {function}\(weather\) \{{(.*?)\n        \}}")
    return set(re.findall(r"return '(\w+)'", body))


def test_page_and_file_use_the_same_groups() -> None:
    weather = [_table(name) for name in ("SKY_TIPS", "TEMPERATURE_TIPS", "FAIR_TIPS")]
    tables = [*weather, _table("LIMITED_TRAINING")]
    used = {key for table in tables for keys in table.values() for key in keys}
    used |= _list("OUTDOOR_TRAINING") | _list("INDOOR_TRAINING") | _list("CARE_TIPS")
    used |= {"warmup", "evening", "sun"}

    assert used == set(TIPS)


def test_every_weather_state_has_icon_and_tips() -> None:
    sky = _returned_states("skyState") - {"clear"}
    temperature = _returned_states("temperatureState")
    icons = set(re.findall(r"(\w+): ICON", _find_in_page(r"const STATE_ICON = \{(.*?)\};")))

    assert icons == sky | temperature
    assert set(_table("SKY_TIPS")) == sky
    assert set(_table("TEMPERATURE_TIPS")) | set(_table("FAIR_TIPS")) == temperature


def test_bad_weather_leaves_out_slippery_or_tiring_training() -> None:
    tiring = {"shoot", "duel", "defend", "setpiece", "speed", "stamina", "position", "record", "plan"}
    limited = _table("LIMITED_TRAINING")

    assert set(limited) == {"rain", "fog", "cold", "hot"}
    for keys in [*limited.values(), _list("INDOOR_TRAINING")]:
        assert keys.isdisjoint(tiring)


def test_tips_are_many_and_unique() -> None:
    assert len(ALL_TIPS) >= 1000
    assert len(ALL_TIPS) == len(set(ALL_TIPS))


def test_every_choice_has_more_tips_than_recent_ones_kept_out() -> None:
    # 목록을 다 보면 최근에 나온 것만 빼고 다시 고르므로 그보다 많아야 고를 것이 남는다.
    recent = int(_find_in_page(r"const RECENT_TIPS = (\d+);"))
    tables = [_table(name) for name in ("SKY_TIPS", "TEMPERATURE_TIPS", "FAIR_TIPS")]
    pools = [keys for table in tables for keys in table.values()]
    # 혼자 쓰일 수 있는 묶음은 하나만으로도 충분해야 한다.
    alone = {"warmup", "evening", "sun"} | _list("OUTDOOR_TRAINING") | _list("INDOOR_TRAINING")
    pools += [{key} for key in alone]

    for keys in pools:
        assert sum(len(TIPS[key]["tips"]) for key in keys) > recent, keys


def test_tips_are_short_plain_korean() -> None:
    # 이모지, 가운뎃점, 괄호 없이 한글과 숫자, 꼭 필요한 영문만 쓴다.
    word = r"(?:[가-힣0-9%~]|\d\.\d|AED|SPF|TV|cm|m|L)+"
    plain = re.compile(rf"{word}(?:,? {word})*")
    weather = {
        key
        for name in ("SKY_TIPS", "TEMPERATURE_TIPS", "FAIR_TIPS")
        for keys in _table(name).values()
        for key in keys
    } | {"evening", "sun"}

    wrong = [
        text
        for key, group in TIPS.items()
        for text in group["tips"]
        if len(text) > (MAX_WEATHER_LENGTH if key in weather else MAX_LENGTH)
        or not plain.fullmatch(text)
    ]

    assert wrong == []


def test_tips_file_is_served() -> None:
    response = TestClient(app_module.app).get("/static/tips.json")

    assert response.status_code == 200
    assert response.json() == TIPS
