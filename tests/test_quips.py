import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import app as app_module

STATIC_DIR = Path(app_module.__file__).parent / "static"
PAGE = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
QUIPS: dict[str, list[str]] = json.loads((STATIC_DIR / "quips.json").read_text(encoding="utf-8"))
ALL_QUIPS = [text for texts in QUIPS.values() for text in texts]
MAX_LENGTH = 18


def _find_in_page(pattern: str) -> str:
    found = re.search(pattern, PAGE, re.DOTALL)
    assert found is not None, pattern
    return found.group(1)


def test_every_weather_mood_has_quips_and_icon() -> None:
    icons = _find_in_page(r"const QUIP_ICON = \{(.*?)\};")
    moods = _find_in_page(r"function weatherMood\(weather\) \{(.*?)\n        \}")

    assert set(re.findall(r"(\w+): ICON", icons)) == set(QUIPS)
    assert set(re.findall(r"return '(\w+)'", moods)) == set(QUIPS)


def test_quips_are_many_and_unique() -> None:
    assert len(ALL_QUIPS) >= 1000
    assert len(ALL_QUIPS) == len(set(ALL_QUIPS))


def test_each_mood_has_more_quips_than_recent_ones_kept_out() -> None:
    # 목록을 다 보면 최근에 나온 것만 빼고 다시 고르므로 그보다 많아야 고를 것이 남는다.
    recent = int(_find_in_page(r"const RECENT_QUIPS = (\d+);"))

    assert min(len(texts) for texts in QUIPS.values()) > recent


def test_quips_are_short_plain_korean() -> None:
    # 한글, 숫자, 쉼표, 한 칸 띄어쓰기만 허용한다. 아이콘은 화면에서 붙인다.
    plain = re.compile(r"[가-힣0-9]+(,? [가-힣0-9]+)*")

    wrong = [text for text in ALL_QUIPS if len(text) > MAX_LENGTH or not plain.fullmatch(text)]

    assert wrong == []


def test_quips_file_is_served() -> None:
    response = TestClient(app_module.app).get("/static/quips.json")

    assert response.status_code == 200
    assert response.json() == QUIPS
