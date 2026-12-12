# 마지막 성공 데이터를 읽고, 없으면 기본 차트를 사용

import json
import os
from pathlib import Path

SNAPSHOT = Path(__file__).with_name("movie_chart.json")
CACHE = Path(os.getenv("MOVIE_CHART_CACHE", "/chart-cache/latest.json"))


def load_chart():
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return json.loads(SNAPSHOT.read_text(encoding="utf-8"))
