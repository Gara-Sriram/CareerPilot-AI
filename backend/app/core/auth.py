import re
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import HTTPException, Request, Response

from . import config

COOKIE = "careerpilot_session"
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def email_key(email):
    value = email.strip().lower()
    if not EMAIL.fullmatch(value):
        raise HTTPException(422, "Enter a valid email address.")
    return value


def password_bytes(password):
    value = password.encode()
    if len(value) > 72:
        raise HTTPException(422, "Password must fit within 72 UTF-8 bytes.")
    return value


def set_session(request, response: Response, user):
    now = datetime.now(UTC)
    value = jwt.encode(
        {
            "sub": user["id"],
            "email": user["email"],
            "iat": now,
            "exp": now + timedelta(hours=8),
            "aud": "careerpilot",
        },
        request.app.state.secret,
        algorithm="HS256",
    )
    response.set_cookie(
        COOKIE,
        value,
        max_age=28800,
        httponly=True,
        samesite="lax",
        secure=config.SECURE_COOKIE,
        path="/",
    )


def current_user(request: Request):
    try:
        payload = jwt.decode(
            request.cookies.get(COOKIE, ""),
            request.app.state.secret,
            algorithms=["HS256"],
            audience="careerpilot",
            options={"require": ["sub", "exp", "email"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in to continue.") from None
    user = request.app.state.store.get("users", payload["email"])
    if not user or user["id"] != payload["sub"]:
        raise HTTPException(401, "Sign in to continue.")
    return {key: value for key, value in user.items() if key != "password"}
