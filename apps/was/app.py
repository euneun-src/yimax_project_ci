import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

import pymysql
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

KST = timezone(timedelta(hours=9))
DUNE_MOVIE_ID = 1

app = Flask(__name__, static_folder=None)
app.config["TICKET_PRICE"] = 20000
opening = os.getenv("BOOKING_OPEN_AT", "").strip()
if opening:
    opening_time = datetime.fromisoformat(opening)
    app.config["BOOKING_OPEN_AT"] = (opening_time.replace(tzinfo=KST)
                                     if opening_time.tzinfo is None else opening_time.astimezone(KST))
else:
    app.config["BOOKING_OPEN_AT"] = None
app.secret_key = os.getenv("SECRET_KEY")
app.config["SHOW_DEMO_CREDENTIALS"] = os.getenv("SHOW_DEMO_CREDENTIALS") == "1"


def db():
    if "db" not in g:
        g.db = pymysql.connect(host=os.environ["DB_HOST"], port=int(os.getenv("DB_PORT", "3306")), user=os.environ["DB_USER"],
                               password=os.environ["DB_PASSWORD"], database=os.environ["DB_NAME"],
                               charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor, autocommit=True)
    return g.db


@app.teardown_appcontext
def close_db(error):
    if "db" in g:
        g.db.close()


def rows(sql, args=()):
    with db().cursor() as cursor:
        cursor.execute(sql, args)
        return cursor.fetchall()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "uid" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def csrf():
    if request.method == "POST" and (not session.get("token") or request.form.get("token") != session["token"]):
        abort(400)


@app.context_processor
def context():
    if not app.secret_key:
        return {"token": None}
    if "token" not in session:
        session["token"] = secrets.token_urlsafe(24)
    return {"token": session["token"]}


@app.get("/")
def home():
    with app.open_resource("movie_chart.json") as snapshot:
        chart = json.load(snapshot)
    show_ids = {row["movie_id"]: row["show_id"] for row in rows(
        "SELECT movie_id, MIN(id) AS show_id FROM shows GROUP BY movie_id"
    )}
    opening_time = app.config["BOOKING_OPEN_AT"]
    seconds = (opening_time - datetime.now(KST)).total_seconds() if opening_time else 0
    return render_template("home.html", chart=chart, show_ids=show_ids,
                           dune_movie_id=DUNE_MOVIE_ID, opening_time=opening_time,
                           opening_delay_ms=max(0, round(seconds * 1000)))


@app.route("/login", methods=["GET", "POST"])
def login():
    if not app.secret_key:
        abort(503, description="Session configuration is missing.")
    if request.method == "POST":
        users = rows("SELECT * FROM users WHERE username=%s", (request.form.get("username"),))
        if users and check_password_hash(users[0]["password_hash"], request.form.get("password", "")):
            session.clear()
            session.update(uid=users[0]["id"], username=users[0]["username"])
            return redirect(url_for("mypage"))
        return render_template("login.html", error="아이디와 비밀번호를 확인해 주세요."), 401
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# shows.starts_at is local Korean time. Use the same DB clock for display and cancellation.
CAN_CANCEL = "sh.starts_at >= UTC_TIMESTAMP() + INTERVAL 9 HOUR + INTERVAL 20 MINUTE"


def user_tickets(rid=None):
    sql = f"""
        SELECT r.id, m.id AS movie_id, m.title, s.label, sh.starts_at, {CAN_CANCEL} AS can_cancel,
               TIMESTAMPADD(SECOND, UNIX_TIMESTAMP(r.created_at), TIMESTAMP '1970-01-01 09:00:00') AS booked_kst
        FROM reservations r
        JOIN seats s ON s.id=r.seat_id
        JOIN shows sh ON sh.id=r.show_id
        JOIN movies m ON m.id=sh.movie_id
        WHERE r.user_id=%s
    """
    args = [session["uid"]]
    if rid is not None:
        sql += " AND r.id=%s"
        args.append(rid)
    tickets = rows(sql + " ORDER BY r.id DESC", tuple(args))
    if not tickets:
        return []
    with app.open_resource("movie_chart.json") as snapshot:
        posters = {m["movie_id"]: m.get("poster") for m in json.load(snapshot)["movies"] if "movie_id" in m}
    for ticket in tickets:
        ticket["poster"] = posters.get(ticket["movie_id"])
        ticket["number"] = f"{ticket['booked_kst']:%Y-%m%d-%H%M}-{ticket['id']:04d}"
    return tickets


@app.get("/me")
@login_required
def mypage():
    tickets = user_tickets()
    return render_template("me.html", tickets=tickets)


def show_info(sid):
    result = rows("SELECT sh.*,m.title FROM shows sh JOIN movies m ON m.id=sh.movie_id WHERE sh.id=%s", (sid,))
    if not result:
        abort(404)
    screening = result[0]
    live = screening["starts_at"].strftime("%H:%M")
    screening["times"] = []
    for start in sorted({"07:00", "10:05", "13:10", "16:15", "22:25", "25:30", live}):
        end = int(start[:2]) * 60 + int(start[3:]) + 160
        screening["times"].append((start, f"{end // 60:02d}:{end % 60:02d}"))
    return screening


def ensure_booking_open(screening):
    opening_time = app.config["BOOKING_OPEN_AT"]
    if (screening["movie_id"] == DUNE_MOVIE_ID and opening_time
            and datetime.now(KST) < opening_time):
        abort(403, description="아직 듄: 파트 3 예매가 시작되지 않았습니다.")


@app.get("/shows/<int:sid>")
@login_required
def show(sid):
    screening = show_info(sid)
    ensure_booking_open(screening)
    with app.open_resource("movie_chart.json") as snapshot:
        movies = json.load(snapshot)["movies"]
    selected = next((i for i, movie in enumerate(movies)
                     if movie.get("movie_id") == screening["movie_id"]), None)
    if selected is None:
        movies.insert(0, {"title": screening["title"]})
        selected = 0
    dates = [screening["starts_at"].date() + timedelta(days=n) for n in range(-6, 9)]
    seats = auditorium(sid)
    capacity = {"total": len(seats), "available": sum(not s["booked"] for s in seats)}
    return render_template("show.html", show=screening, movies=movies, selected=selected,
                           dates=dates, capacity=capacity)


WHEELCHAIR = {"A17", "A18", "A19", "A22", "A23", "A24"}


def auditorium(sid):
    seats = rows("""
        SELECT s.id, s.label, r.id AS booked
        FROM seats s LEFT JOIN reservations r ON r.seat_id=s.id AND r.show_id=%s
        ORDER BY LEFT(s.label,1), CAST(SUBSTRING(s.label,2) AS UNSIGNED)
    """, (sid,))
    for seat in seats:
        label = seat["label"]
        n = int(label[1:])
        seat["row"] = ord(label[0]) - ord("A") + 1
        seat["column"] = n + sum(n > aisle for aisle in (2, 15, 30, 43))
        seat["accessible"] = label in WHEELCHAIR
    return seats


def seat_page(sid, error=None):
    screening = show_info(sid)
    ensure_booking_open(screening)
    seats = auditorium(sid)
    return render_template("seats.html", show=screening, seats=seats, error=error,
                           available=sum(not s["booked"] for s in seats),
                           accessible=sum(s["accessible"] for s in seats))


@app.get("/shows/<int:sid>/seats")
@login_required
def seats(sid):
    return seat_page(sid)


@app.post("/shows/<int:sid>/reservations")
@login_required
def reserve(sid):
    ensure_booking_open(show_info(sid))
    seat = request.form.get("seat", type=int)
    if not seat or not rows("SELECT id FROM seats WHERE id=%s", (seat,)):
        abort(400)
    try:
        with db().cursor() as c:
            c.execute("INSERT INTO reservations(user_id,show_id,seat_id) VALUES (%s,%s,%s)", (session["uid"],sid,seat))
            rid = c.lastrowid
    except pymysql.err.IntegrityError as exc:
        if exc.args[0] != 1062:
            raise
        app.logger.info("seat conflict show=%s seat=%s",sid,seat)
        return seat_page(sid, "방금 다른 관객이 예매한 좌석입니다. 새 좌석을 선택해 주세요."), 409
    return redirect(url_for("ticket", rid=rid), code=303)


@app.get("/tickets/<int:rid>")
@login_required
def ticket(rid):
    result = user_tickets(rid)
    return render_template("ticket.html", t=result[0]) if result else abort(404)


@app.post("/tickets/<int:rid>/cancel")
@login_required
def cancel_ticket(rid):
    with db().cursor() as cursor:
        cursor.execute(f"""
            DELETE r FROM reservations r
            JOIN shows sh ON sh.id=r.show_id
            WHERE r.id=%s AND r.user_id=%s AND {CAN_CANCEL}
        """, (rid, session["uid"]))
        cancelled = cursor.rowcount
    if not cancelled:
        if not user_tickets(rid):
            abort(404)
        flash("상영 20분 전까지만 온라인 취소가 가능합니다.", "cancel_error")
        return redirect(url_for("ticket", rid=rid), code=303)
    return redirect(url_for("mypage", _anchor="my-tickets"), code=303)


@app.get("/health")
@app.get("/health/live")
def live():
    return {"status":"ok"}


@app.get("/health/ready")
def ready():
    rows("SELECT id FROM shows LIMIT 1")
    return {"status":"ready"}
