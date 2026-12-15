# 로컬용 수동 실행 기능테스트
# 두 계정이 같은 좌석을 예매하면 한 명만 성공하고, 다른 계정은 409를 받으며, 당첨 티켓은 본인만 볼 수 있음

import concurrent.futures
import http.cookiejar
import re
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

BASE = os.getenv("YIMAX_TEST_URL", "http://127.0.0.1:18088")


def request(client, path, form=None):
    data = urllib.parse.urlencode(form).encode() if form else None
    try:
        response = client.open(BASE + path, data, timeout=10)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        return response.status, response.url, response.read().decode()


def token(html):
    return re.search(r'name="token" value="([^"]+)"', html)[1]


def login(name):
    client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    _, _, html = request(client, "/login")
    status, _, html = request(client, "/login", dict(username=name, password="yimax1234", token=token(html)))
    assert status == 200 and name in html
    assert "좌석 선택" in request(client, "/shows/1")[2]
    return client


def main():
    clients = [login(name) for name in ("demo1", "demo2")]
    assert "듄" in request(clients[0], "/")[2]
    pages = [request(c, "/shows/1/seats")[2] for c in clients]
    assert pages[0].count('name="seat"') == 624
    seat = re.search(r'name="seat" value="(\d+)"\s+required', pages[0])[1]
    start = threading.Barrier(2)

    def reserve(index):
        start.wait()
        return request(clients[index], "/shows/1/reservations", dict(token=token(pages[index]), seat=seat))

    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results = list(pool.map(reserve, (0, 1)))
    assert sorted(r[0] for r in results) == [200, 409]
    winner = next(i for i,r in enumerate(results) if r[0] == 200)
    _, url, ticket = results[winner]
    assert "예매가 완료" in ticket
    loser = 1 - winner
    assert "새 좌석" in results[loser][2]
    assert request(clients[loser], urllib.parse.urlsplit(url).path)[0] == 404
    assert urllib.parse.urlsplit(url).path in request(clients[winner], "/me")[2]
    print("PASS — two logins, 624 seats, one ticket, one conflict, owner-only history")


if __name__ == "__main__":
    main()
