"""Route tests with the database and TMDB stubbed out (no network, no MySQL)."""
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import catalogue  # noqa: E402


class FakeCursor:
    def __init__(self, store):
        self.store, self.row = store, None

    def execute(self, sql, params):
        if sql.startswith("SELECT"):
            h = self.store.get(params[0])
            self.row = (h,) if h else None
        else:
            if params[0] in self.store:
                raise catalogue.pymysql.err.IntegrityError
            self.store[params[0]] = params[1]

    def fetchone(self):
        return self.row


@pytest.fixture
def client(monkeypatch):
    store = {}

    @contextmanager
    def fake_db():
        yield FakeCursor(store)

    monkeypatch.setattr(catalogue, "db_cursor", fake_db)
    monkeypatch.setattr(catalogue, "popular_movies", lambda limit=None: [{"title": "Test", "poster_path": ""}])
    catalogue.app.config.update(TESTING=True)
    return catalogue.app.test_client()


def test_home_and_health(client):
    assert client.get("/").status_code == 200
    assert client.get("/healthz").get_json() == {"status": "ok"}


def test_movies_requires_login(client):
    r = client.get("/movies")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_register_login_then_watch(client):
    assert client.post("/register", data={"username": "ada", "password": "s3cret-pass"}).status_code == 302
    assert client.post("/register", data={"username": "ada", "password": "s3cret-pass"}).status_code == 409
    assert client.post("/login", data={"username": "ada", "password": "wrong-pass"}).status_code == 401
    assert client.post("/login", data={"username": "ada", "password": "s3cret-pass"}).status_code == 302
    assert client.get("/movies").status_code == 200
    page = client.get("/video_player?video=bbb.mp4")
    assert page.status_code == 200 and b"/static/videos/bbb.mp4" in page.data


def test_video_allow_list(client):
    client.post("/register", data={"username": "bob", "password": "another-pass"})
    client.post("/login", data={"username": "bob", "password": "another-pass"})
    assert client.get("/video_player?video=../../etc/passwd").status_code == 404


def test_short_password_rejected(client):
    assert client.post("/register", data={"username": "x", "password": "short"}).status_code == 400
