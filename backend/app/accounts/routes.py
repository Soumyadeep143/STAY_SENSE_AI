"""Sign-up, sign-in, sessions and saved trips.

Every route answers honestly when no database is connected: the feature is
switched off, and the page says so instead of pretending a trip was saved.
"""

from __future__ import annotations

import json
import re
from datetime import timedelta

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from . import security, store

router = APIRouter(prefix="/api/v1/accounts", tags=["accounts"])

COOKIE = "staysense_session"
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s.]+(\.[^@\s.]+)+$")
MIN_PASSWORD = 8
MAX_PAYLOAD = 20_000
OFF = "Accounts are not switched on: no database is connected to this deployment."


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


class TripBody(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    payload: dict


def _json(payload: dict, status: int) -> Response:
    return Response(json.dumps(payload), status_code=status, media_type="application/json")


def _secure(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    return proto == "https"


def _set_session(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=security.SESSION_DAYS * 24 * 3600,
        httponly=True,
        secure=_secure(request),
        samesite="lax",
        path="/",
    )


def _clear_session(response: Response, request: Request) -> None:
    response.delete_cookie(COOKIE, path="/", httponly=True, secure=_secure(request), samesite="lax")


def _start_session(response: Response, request: Request, account_id: str) -> None:
    token = security.new_session_token()
    store.create_session(security.token_fingerprint(token), account_id, store.now() + timedelta(days=security.SESSION_DAYS))
    _set_session(response, request, token)


def current_account(request: Request):
    token = request.cookies.get(COOKIE)
    if not token or not store.available():
        return None
    return store.session_account(security.token_fingerprint(token))


@router.get("/me")
async def me(request: Request):
    if not store.available():
        return {"status": "unavailable", "message": OFF}
    account = current_account(request)
    if not account:
        return {"status": "signed_out"}
    return {"status": "signed_in", "email": account["email"], "since": account["created_at"]}


@router.post("/register")
async def register(body: Credentials, request: Request, response: Response):
    if not store.available():
        return _json({"status": "unavailable", "message": OFF}, 503)
    email = body.email.strip().lower()
    if not EMAIL.match(email):
        return _json({"status": "invalid_email", "message": "That does not look like an email address."}, 400)
    if len(body.password) < MIN_PASSWORD:
        return _json({"status": "weak_password", "message": f"Use at least {MIN_PASSWORD} characters."}, 400)
    if store.account_by_email(email):
        return _json({"status": "email_taken", "message": "An account with that email already exists. Sign in instead."}, 409)
    password_hash, salt = security.hash_password(body.password)
    try:
        account = store.create_account(email, password_hash, salt)
    except Exception:
        return _json({"status": "email_taken", "message": "An account with that email already exists. Sign in instead."}, 409)
    _start_session(response, request, account["id"])
    return {"status": "signed_in", "email": account["email"], "since": account["created_at"]}


@router.post("/login")
async def login(body: Credentials, request: Request, response: Response):
    if not store.available():
        return _json({"status": "unavailable", "message": OFF}, 503)
    email = body.email.strip().lower()
    row = store.account_by_email(email)
    if not row or not security.verify_password(body.password, row[3], row[2]):
        return _json({"status": "wrong_credentials", "message": "That email and password do not match an account."}, 401)
    _start_session(response, request, row[0])
    return {"status": "signed_in", "email": row[1], "since": row[4]}


@router.post("/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE)
    if token and store.available():
        store.delete_session(security.token_fingerprint(token))
    _clear_session(response, request)
    return {"status": "signed_out"}


@router.get("/trips")
async def trips(request: Request):
    if not store.available():
        return {"status": "unavailable", "message": OFF, "trips": []}
    account = current_account(request)
    if not account:
        return _json({"status": "signed_out", "trips": []}, 401)
    return {"status": "success", "trips": store.list_trips(account["id"])}


@router.post("/trips")
async def save_trip(body: TripBody, request: Request):
    if not store.available():
        return _json({"status": "unavailable", "message": OFF}, 503)
    account = current_account(request)
    if not account:
        return _json({"status": "signed_out", "message": "Sign in to save this trip to your account."}, 401)
    title = body.title.strip()
    if not title:
        return _json({"status": "invalid_title", "message": "Give the trip a name."}, 400)
    if len(json.dumps(body.payload)) > MAX_PAYLOAD:
        return _json({"status": "too_large", "message": "That trip is too large to save."}, 400)
    return {"status": "success", "trip": store.save_trip(account["id"], title, body.payload)}


@router.delete("/trips/{trip_id}")
async def delete_trip(trip_id: str, request: Request):
    if not store.available():
        return _json({"status": "unavailable", "message": OFF}, 503)
    account = current_account(request)
    if not account:
        return _json({"status": "signed_out"}, 401)
    if not store.delete_trip(account["id"], trip_id):
        return _json({"status": "not_found", "message": "That trip is not in this account."}, 404)
    return {"status": "success", "deleted": True}
