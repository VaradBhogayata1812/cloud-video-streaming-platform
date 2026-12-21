"""MyFlix catalogue service.

Flask front end for the streaming platform:
  * browse popular films from the TMDB API
  * register / log in against a MySQL user store (AWS RDS in production)
  * play hosted videos, served by the separate NGINX streaming node

All configuration comes from environment variables (see .env.example).
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from functools import wraps

import bcrypt
import pymysql
import requests
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-me")

TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")
VIDEO_BASE_URL = os.environ.get("VIDEO_BASE_URL", "/static/videos").rstrip("/")
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "database": os.environ.get("DB_NAME", "myflixusers"),
    "user": os.environ.get("DB_USER", "myflix"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "connect_timeout": 5,
}

PLAYABLE_VIDEOS = [
    {"filename": "bbb.mp4", "thumbnail": "bbb.jpg", "title": "Big Buck Bunny"},
    {"filename": "sbw.mp4", "thumbnail": "sbw.jpg", "title": "Steamboat Willie"},
]


# ---------------------------------------------------------------- helpers
@contextmanager
def db_cursor():
    """Open a short-lived connection per request (no global connection at import time)."""
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    finally:
        conn.close()


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def check_password(hashed: str, plain: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def popular_movies(limit: int | None = None) -> list[dict]:
    if not TMDB_API_KEY:
        return []
    try:
        r = requests.get(
            "https://api.themoviedb.org/3/movie/popular",
            params={"api_key": TMDB_API_KEY, "page": 1},
            timeout=5,
        )
        r.raise_for_status()
        results = r.json().get("results", [])
    except requests.RequestException:
        app.logger.warning("TMDB request failed", exc_info=True)
        return []
    return results[:limit] if limit else results


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


# ----------------------------------------------------------------- routes
@app.get("/")
def home_page():
    return render_template("home.html", featured_movies=popular_movies(limit=5))


@app.get("/movies")
@login_required
def movies_page():
    movies = popular_movies()
    return render_template(
        "movies_list.html",
        movies=movies,
        featured_movie=movies[0] if movies else None,
        playable_videos=PLAYABLE_VIDEOS,
    )


@app.get("/video_player")
@login_required
def video_player():
    name = request.args.get("video", "")
    video = next((v for v in PLAYABLE_VIDEOS if v["filename"] == name), None)
    if video is None:  # allow-list: no arbitrary file names reach the template
        abort(404)
    return render_template(
        "video_player.html",
        video_name=video["filename"],
        video_thumbnail=video["thumbnail"],
        video_base_url=VIDEO_BASE_URL,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db_cursor() as cur:
            cur.execute("SELECT password_hash FROM users WHERE username = %s", (username,))
            row = cur.fetchone()
        if row and check_password(row[0], password):
            session["user"] = username
            return redirect(request.args.get("next") or url_for("movies_page"))
        return render_template("login.html", error="Invalid username or password."), 401
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or len(password) < 8:
            return render_template("register.html", error="Username required; password must be 8+ characters."), 400
        try:
            with db_cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, hash_password(password)),
                )
        except pymysql.err.IntegrityError:
            return render_template("register.html", error="That username is taken."), 409
        return redirect(url_for("login"))
    return render_template("register.html")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("home_page"))


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
