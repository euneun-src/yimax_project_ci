# CGV 무비차트 갱신

# 로컬 Compose의 chart-refresh는 시작 직후와 이후 3시간마다 CGV 무비차트를 수집
# 홈페이지를 새로고침하면 마지막 성공본을 표시. 성공본이 없으면 movie_chart.json을 사용

import argparse
import json
import logging
import re
import tempfile
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from chart_data import CACHE, SNAPSHOT

SOURCE = "https://cgv.co.kr/"
CARD = '[class*="mainMovieChartCard_textWrap"]'
POSTER = re.compile(r"https://cdn\.cgv\.co\.kr/cgvpomsfilm/Movie/Thumbnail/Poster/\d+/([0-9]+)/[^/?]+\.jpg")
EXTRACT = """cards => cards.flatMap(card => {
    const title = card.querySelector('p span')?.textContent.trim();
    const labels = [...card.querySelectorAll('span')].map(e => e.textContent.trim());
    const rate = labels.find(label => /^예매율\\s+[\\d.]+%$/.test(label));
    if (!title || !rate) return [];
    const date = labels.find(label => /\\d{4}\\.\\d{2}\\.\\d{2} 개봉/.test(label));
    const poster = card.parentElement.querySelector('img[src*="/Poster/"]')?.src;
    const rating = card.querySelector('p img[alt]')?.alt.trim() || null;
    const audience = labels.find(label => label.startsWith('누적 '))?.slice(3).trim() || null;
    return [{title, rating, audience, rate: rate.match(/[\\d.]+/)[0],
             release_date: date?.match(/\\d{4}\\.\\d{2}\\.\\d{2}/)[0].replaceAll('.', '-') ?? null,
             poster}];
})"""


def collect():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(locale="ko-KR")
        response = page.goto(SOURCE, wait_until="domcontentloaded", timeout=20000)
        if response is None or not response.ok:
            raise RuntimeError(f"CGV returned HTTP {response.status if response else 'unknown'}")
        page.locator(CARD).filter(has_text="예매율").first.wait_for(state="attached", timeout=15000)
        return page.locator(CARD).evaluate_all(EXTRACT)


def publish(movies):
    if len(movies) < 10 or len({movie["title"] for movie in movies}) != len(movies):
        raise ValueError("CGV chart was incomplete or contained duplicate entries")

    original = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    mappings = {
        POSTER.fullmatch(movie["poster"])[1]: movie["movie_id"]
        for movie in original["movies"] if "movie_id" in movie
    }
    for movie in movies:
        poster = POSTER.fullmatch(movie.get("poster") or "")
        if not poster:
            movie.pop("poster", None)
        elif poster[1] in mappings:
            movie["movie_id"] = mappings[poster[1]]

    collected_at = datetime.now(ZoneInfo("Asia/Seoul"))
    chart = {
        "as_of": collected_at.date().isoformat(),
        "collected_at": collected_at.isoformat(timespec="seconds"),
        "movies": movies,
    }
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=CACHE.parent, delete=False) as file:
        json.dump(chart, file, ensure_ascii=False)
    from pathlib import Path
    Path(file.name).replace(CACHE)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=3 * 60 * 60)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            movies = collect()
            publish(movies)
            logging.info("Updated CGV chart with %d titles", len(movies))
        except Exception:
            logging.exception("CGV refresh failed. Keeping the last successful chart.")
            if args.once:
                raise SystemExit(1)
        if args.once:
            return
        time.sleep(max(60, args.interval))


if __name__ == "__main__":
    main()
