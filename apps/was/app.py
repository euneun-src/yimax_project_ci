import json
from pathlib import Path
import os
import secrets
from functools import wraps

import pymysql
from flask import Flask, abort, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

app = Flask(__name__, static_folder=None)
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
    chart = json.loads(Path(__file__).with_name("movie_chart.json").read_text(encoding="utf-8"))
    show_ids = {row["movie_id"]: row["show_id"] for row in rows(
        "SELECT movie_id, MIN(id) AS show_id FROM shows GROUP BY movie_id"
    )}
    return render_template("home.html", chart=chart, show_ids=show_ids)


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


@app.get("/me")
@login_required
def mypage():
    tickets = rows("SELECT r.id,m.title,s.label FROM reservations r JOIN seats s ON s.id=r.seat_id JOIN shows sh ON sh.id=r.show_id JOIN movies m ON m.id=sh.movie_id WHERE r.user_id=%s ORDER BY r.id DESC", (session["uid"],))
    return render_template("me.html", tickets=tickets)


def show_info(sid):
    result = rows("SELECT sh.*,m.title FROM shows sh JOIN movies m ON m.id=sh.movie_id WHERE sh.id=%s", (sid,))
    return result[0] if result else abort(404)


@app.get("/shows/<int:sid>")
@login_required
def show(sid):
    return render_template("show.html", show=show_info(sid))


def seat_page(sid, error=None):
    seats = rows("SELECT s.*, r.id AS booked FROM seats s LEFT JOIN reservations r ON r.seat_id=s.id AND r.show_id=%s ORDER BY s.id", (sid,))
    return render_template("seats.html", show=show_info(sid), seats=seats, error=error)


@app.get("/shows/<int:sid>/seats")
@login_required
def seats(sid):
    return seat_page(sid)


@app.post("/shows/<int:sid>/reservations")
@login_required
def reserve(sid):
    show_info(sid)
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
    result = rows("SELECT r.id,m.title,sh.starts_at,s.label FROM reservations r JOIN shows sh ON sh.id=r.show_id JOIN movies m ON m.id=sh.movie_id JOIN seats s ON s.id=r.seat_id WHERE r.id=%s AND r.user_id=%s",(rid,session["uid"]))
    return render_template("ticket.html", t=result[0]) if result else abort(404)


@app.get("/health")
@app.get("/health/live")
def live():
    return {"status":"ok"}


@app.get("/health/ready")
def ready():
    rows("SELECT id FROM shows LIMIT 1")
    return {"status":"ready"}
