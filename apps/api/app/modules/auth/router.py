"""Sign-in routes (/api/auth/...) and the dependency that guards every other /api route."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from app.core import auth

router = APIRouter(prefix="/auth", tags=["auth"])

NOT_SIGNED_IN = {"code": "NOT_SIGNED_IN", "message": "Please sign in."}
INVALID_LOGIN = {"code": "INVALID_LOGIN", "message": "Wrong username or password."}
TOO_MANY_ATTEMPTS = {
    "code": "TOO_MANY_ATTEMPTS",
    "message": "Too many failed sign-ins. Try again in 15 minutes.",
}


class LoginRequest(BaseModel):
    username: str = Field(max_length=auth.MAX_FIELD_CHARS)
    password: str = Field(max_length=auth.MAX_FIELD_CHARS)


class SessionState(BaseModel):
    """Whether sign-in is on, and who is signed in (None when no one is)."""

    enabled: bool
    username: str | None


def _client(request: Request) -> str:
    return request.client.host if request.client is not None else "unknown"


def require_session(request: Request) -> None:
    """Refuse the request with 401 unless sign-in is off or the session cookie is valid."""
    config = auth.settings()
    if config is None:
        return
    if auth.session_user(config, request.cookies.get(auth.COOKIE_NAME)) is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=NOT_SIGNED_IN)


@router.get("/session", response_model=SessionState)
def session(request: Request) -> SessionState:
    config = auth.settings()
    if config is None:
        return SessionState(enabled=False, username=None)
    return SessionState(enabled=True, username=auth.session_user(config, request.cookies.get(auth.COOKIE_NAME)))


@router.post("/login", response_model=SessionState)
def login(body: LoginRequest, request: Request, response: Response) -> SessionState:
    config = auth.settings()
    if config is None:
        return SessionState(enabled=False, username=None)
    client = _client(request)
    if auth.too_many_failures(client):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=TOO_MANY_ATTEMPTS)
    if not auth.check_login(config, body.username, body.password):
        auth.record_failure(client)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=INVALID_LOGIN)
    auth.clear_failures(client)
    response.set_cookie(
        auth.COOKIE_NAME,
        auth.make_session(config),
        max_age=auth.SESSION_SECONDS,
        httponly=True,
        samesite="strict",
        secure=config.secure_cookie,
        path="/",
    )
    return SessionState(enabled=True, username=config.username)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> Response:
    response.status_code = status.HTTP_204_NO_CONTENT
    response.delete_cookie(auth.COOKIE_NAME, path="/", httponly=True, samesite="strict")
    return response
