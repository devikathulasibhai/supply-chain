import pytest
from fastapi.testclient import TestClient

from app.core import auth
from app.main import app


@pytest.fixture(autouse=True)
def sign_in_off():
    """Sign-in stays off in tests, whatever the developer's .env says; auth tests turn it on.

    A private MonkeyPatch, not the shared `monkeypatch` fixture, so other modules' autouse
    fixtures keep their teardown order relative to the tests' own patches.
    """
    patch = pytest.MonkeyPatch()
    for name in ("APP_LOGIN_USERNAME", "APP_LOGIN_PASSWORD_HASH", "APP_SESSION_SECRET", "APP_COOKIE_SECURE"):
        patch.delenv(name, raising=False)
    auth.clear_failures()
    yield
    auth.clear_failures()
    patch.undo()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
