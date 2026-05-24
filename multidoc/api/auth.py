from __future__ import annotations

from fastapi import Cookie, Depends, Header, HTTPException, Response, status
from itsdangerous import BadSignature, URLSafeTimedSerializer

from multidoc.config import Settings, get_settings

COOKIE_NAME = "multidoc_session"


def _serializer(settings: Settings) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.session_secret, salt="multidoc-session")


def create_session_cookie(response: Response, settings: Settings) -> None:
    token = _serializer(settings).dumps({"role": "admin"})
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookies,
        max_age=60 * 60 * 12,
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME)


def is_session_valid(token: str | None, settings: Settings) -> bool:
    if not token:
        return False
    try:
        payload = _serializer(settings).loads(token, max_age=60 * 60 * 12)
    except BadSignature:
        return False
    return payload.get("role") == "admin"


def require_auth(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    session_cookie: str | None = Cookie(default=None, alias=COOKIE_NAME),
    settings: Settings = Depends(get_settings),
) -> None:
    if not settings.auth_enabled:
        return
    if x_api_key and x_api_key in settings.api_keys:
        return
    if is_session_valid(session_cookie, settings):
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
