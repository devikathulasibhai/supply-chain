"""Sign-in for the app: one account set in the environment, and a signed session cookie.

Sign-in is on only when APP_LOGIN_USERNAME and APP_LOGIN_PASSWORD_HASH are both set
(.env or the real environment). With either one unset the app stays open, as before.

- The password is never stored: APP_LOGIN_PASSWORD_HASH holds a PBKDF2-SHA256 hash made by
  `python -m app.core.auth` (from apps/api), which asks for the password without showing it.
- The session is a cookie holding the username and an expiry, signed with HMAC-SHA256 using
  APP_SESSION_SECRET. Without that secret a random one is made at start, so every session
  ends when the API restarts.
- Failed sign-ins are limited per client address (in memory).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from dataclasses import dataclass

COOKIE_NAME = "sc_session"
SESSION_SECONDS = 8 * 60 * 60
HASH_SCHEME = "pbkdf2_sha256"
HASH_ITERATIONS = 600_000
MAX_FAILURES = 5
FAILURE_WINDOW_SECONDS = 15 * 60
MAX_FIELD_CHARS = 200

_RANDOM_SECRET = secrets.token_bytes(32)


@dataclass(frozen=True)
class LoginSettings:
    username: str
    password_hash: str
    secret: bytes
    secure_cookie: bool


def settings() -> LoginSettings | None:
    """The sign-in settings, or None when sign-in is off (no username or no hash)."""
    username = os.environ.get("APP_LOGIN_USERNAME") or ""
    password_hash = os.environ.get("APP_LOGIN_PASSWORD_HASH") or ""
    if not username or not password_hash:
        return None
    secret = os.environ.get("APP_SESSION_SECRET")
    return LoginSettings(
        username=username,
        password_hash=password_hash,
        secret=secret.encode() if secret else _RANDOM_SECRET,
        secure_cookie=os.environ.get("APP_COOKIE_SECURE", "").lower() in {"1", "true", "yes"},
    )


# --- password hashes ---------------------------------------------------------------------


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password: str, *, iterations: int = HASH_ITERATIONS, salt: bytes | None = None) -> str:
    """`pbkdf2_sha256$<iterations>$<salt>$<hash>`, for APP_LOGIN_PASSWORD_HASH."""
    salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"{HASH_SCHEME}${iterations}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    """True when `password` matches the stored hash; False for any malformed hash."""
    try:
        scheme, iterations, salt, expected = stored.split("$")
        if scheme != HASH_SCHEME:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), _unb64(salt), int(iterations))
        return hmac.compare_digest(digest, _unb64(expected))
    except (ValueError, TypeError):
        return False


def check_login(config: LoginSettings, username: str, password: str) -> bool:
    """Both must match; the password is always checked, so a wrong name takes as long."""
    password_ok = verify_password(password, config.password_hash)
    name_ok = hmac.compare_digest(username.encode(), config.username.encode())
    return password_ok and name_ok


# --- session cookies ---------------------------------------------------------------------


def _sign(secret: bytes, payload: str) -> str:
    return _b64(hmac.new(secret, payload.encode(), hashlib.sha256).digest())


def make_session(config: LoginSettings, *, now: float | None = None) -> str:
    """A cookie value for the configured user, valid for SESSION_SECONDS."""
    issued = int(now if now is not None else time.time())
    payload = _b64(json.dumps({"u": config.username, "exp": issued + SESSION_SECONDS}).encode())
    return f"{payload}.{_sign(config.secret, payload)}"


def session_user(config: LoginSettings, cookie: str | None, *, now: float | None = None) -> str | None:
    """The signed-in username, or None for a missing, forged, expired or outdated cookie."""
    if not cookie or cookie.count(".") != 1:
        return None
    payload, signature = cookie.split(".")
    if not hmac.compare_digest(signature, _sign(config.secret, payload)):
        return None
    try:
        data = json.loads(_unb64(payload))
        username, expires = data["u"], int(data["exp"])
    except (ValueError, TypeError, KeyError):
        return None
    if expires <= (now if now is not None else time.time()):
        return None
    if username != config.username:  # the account was renamed since
        return None
    return username


# --- failed sign-in limit ------------------------------------------------------------------

_failures: dict[str, list[float]] = {}
_failures_lock = threading.Lock()


def _recent(client: str, now: float) -> list[float]:
    kept = [t for t in _failures.get(client, []) if now - t < FAILURE_WINDOW_SECONDS]
    if kept:
        _failures[client] = kept
    else:
        _failures.pop(client, None)
    return kept


def too_many_failures(client: str, *, now: float | None = None) -> bool:
    with _failures_lock:
        return len(_recent(client, now if now is not None else time.time())) >= MAX_FAILURES


def record_failure(client: str, *, now: float | None = None) -> None:
    moment = now if now is not None else time.time()
    with _failures_lock:
        _failures[client] = _recent(client, moment) + [moment]
        if len(_failures) > 10_000:  # keep memory bounded
            _failures.clear()


def clear_failures(client: str | None = None) -> None:
    with _failures_lock:
        if client is None:
            _failures.clear()
        else:
            _failures.pop(client, None)


def main() -> int:
    """Ask for a password twice and print the APP_LOGIN_PASSWORD_HASH line for .env."""
    import getpass

    password = getpass.getpass("New password: ")
    if len(password) < 8:
        print("Use at least 8 characters.")
        return 1
    if getpass.getpass("Repeat password: ") != password:
        print("The passwords do not match.")
        return 1
    print("Add these lines to the repo-root .env (and set APP_LOGIN_USERNAME):")
    print(f"APP_LOGIN_PASSWORD_HASH='{hash_password(password)}'")
    print(f"APP_SESSION_SECRET={secrets.token_urlsafe(32)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
