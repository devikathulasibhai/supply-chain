"""Sign-in: one account from the environment, a signed session cookie, every route guarded."""

import pytest
from fastapi.testclient import TestClient

from app.core import auth
from app.main import app

PASSWORD = "correct horse battery"
# Few iterations keep the tests fast; the check reads the count from the hash itself.
HASH = auth.hash_password(PASSWORD, iterations=1_000)


@pytest.fixture
def signin_on(monkeypatch):
    monkeypatch.setenv("APP_LOGIN_USERNAME", "planner")
    monkeypatch.setenv("APP_LOGIN_PASSWORD_HASH", HASH)
    monkeypatch.setenv("APP_SESSION_SECRET", "test-secret")


def login(client, username="planner", password=PASSWORD):
    return client.post("/api/auth/login", json={"username": username, "password": password})


# --- hashes and cookies -----------------------------------------------------------------


def test_a_password_hash_checks_the_right_password_only():
    stored = auth.hash_password("s3cret-pass", iterations=1_000)
    assert stored.startswith("pbkdf2_sha256$1000$")
    assert "s3cret-pass" not in stored
    assert auth.verify_password("s3cret-pass", stored)
    assert not auth.verify_password("s3cret-pasS", stored)


@pytest.mark.parametrize("stored", ["", "plain", "md5$1$a$b", "pbkdf2_sha256$x$a$b", "pbkdf2_sha256$1$$"])
def test_a_malformed_hash_never_matches(stored):
    assert not auth.verify_password("anything", stored)


def config(secret=b"k", username="planner"):
    return auth.LoginSettings(username=username, password_hash=HASH, secret=secret, secure_cookie=False)


def test_a_session_cookie_is_signed_and_expires():
    cookie = auth.make_session(config(), now=1_000)
    assert auth.session_user(config(), cookie, now=1_001) == "planner"
    assert auth.session_user(config(), cookie, now=1_000 + auth.SESSION_SECONDS) is None
    assert auth.session_user(config(secret=b"other"), cookie, now=1_001) is None
    payload, signature = cookie.split(".")
    forged = auth._b64(b'{"u": "planner", "exp": 99999999999}')
    assert auth.session_user(config(), f"{forged}.{signature}", now=1_001) is None
    assert auth.session_user(config(username="someone-else"), cookie, now=1_001) is None


@pytest.mark.parametrize("cookie", [None, "", "abc", "a.b.c", ".", "x.y"])
def test_a_missing_or_garbled_cookie_is_no_session(cookie):
    assert auth.session_user(config(), cookie) is None


def test_settings_need_both_the_username_and_the_hash(monkeypatch):
    assert auth.settings() is None
    monkeypatch.setenv("APP_LOGIN_USERNAME", "planner")
    assert auth.settings() is None
    monkeypatch.setenv("APP_LOGIN_PASSWORD_HASH", HASH)
    assert auth.settings() is not None


# --- sign-in off: the app stays open --------------------------------------------------------


def test_with_sign_in_off_every_route_is_open_and_the_session_says_so():
    client = TestClient(app)
    assert client.get("/api/auth/session").json() == {"enabled": False, "username": None}
    assert client.get("/api/dataset").status_code != 401
    assert login(client).json() == {"enabled": False, "username": None}


# --- sign-in on ---------------------------------------------------------------------------


PROTECTED = [
    ("get", "/api/dataset"),
    ("get", "/api/orders/volume"),
    ("get", "/api/orders/stages"),
    ("get", "/api/risks/orders"),
    ("get", "/api/risks/summary"),
    ("get", "/api/demand/trend"),
    ("get", "/api/demand/outlook"),
    ("post", "/api/chat"),
    ("post", "/api/risks/orders/x/investigation"),
]


@pytest.mark.parametrize("method, url", PROTECTED)
def test_with_sign_in_on_every_data_route_needs_a_session(signin_on, method, url):
    response = getattr(TestClient(app), method)(url)
    assert response.status_code == 401
    assert response.json() == {"detail": {"code": "NOT_SIGNED_IN", "message": "Please sign in."}}


def test_health_and_the_session_check_stay_open(signin_on):
    client = TestClient(app)
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/auth/session").json() == {"enabled": True, "username": None}


def test_signing_in_sets_an_http_only_cookie_and_opens_the_routes(signin_on):
    client = TestClient(app)
    response = login(client)
    assert response.status_code == 200
    assert response.json() == {"enabled": True, "username": "planner"}
    header = response.headers["set-cookie"].lower()
    assert "httponly" in header and "samesite=strict" in header and f"max-age={auth.SESSION_SECONDS}" in header
    assert PASSWORD not in response.headers["set-cookie"]
    assert client.get("/api/auth/session").json() == {"enabled": True, "username": "planner"}
    assert client.get("/api/dataset").status_code != 401


@pytest.mark.parametrize("username, password", [("planner", "wrong"), ("other", PASSWORD), ("", "")])
def test_a_wrong_username_or_password_gets_one_message_and_no_cookie(signin_on, username, password):
    client = TestClient(app)
    response = login(client, username, password)
    assert response.status_code == 401
    assert response.json() == {"detail": {"code": "INVALID_LOGIN", "message": "Wrong username or password."}}
    assert "set-cookie" not in response.headers
    assert client.get("/api/dataset").status_code == 401


def test_signing_out_ends_the_session(signin_on):
    client = TestClient(app)
    login(client)
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/session").json() == {"enabled": True, "username": None}
    assert client.get("/api/dataset").status_code == 401


def test_too_many_failures_lock_out_sign_in_for_a_while(signin_on):
    client = TestClient(app)
    for _ in range(auth.MAX_FAILURES):
        assert login(client, password="wrong").status_code == 401
    response = login(client)  # even the right password, until the window passes
    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "TOO_MANY_ATTEMPTS"


def test_failures_older_than_the_window_do_not_count():
    for n in range(auth.MAX_FAILURES):
        auth.record_failure("1.2.3.4", now=n)
    assert auth.too_many_failures("1.2.3.4", now=auth.MAX_FAILURES)
    assert not auth.too_many_failures("1.2.3.4", now=auth.FAILURE_WINDOW_SECONDS + auth.MAX_FAILURES)


def test_a_too_long_field_is_refused_before_any_check(signin_on):
    response = login(TestClient(app), password="x" * (auth.MAX_FIELD_CHARS + 1))
    assert response.status_code == 422
