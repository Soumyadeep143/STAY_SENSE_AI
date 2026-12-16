"""Accounts, sessions and saved trips.

One SQL dialect for both backends: text ids, ISO timestamps and a JSON payload
stored as text. Postgres comes from Vercel Postgres (Neon) through
STAYSENSE_DATABASE_URL; a local file through STAYSENSE_DB_PATH is for
development and tests only.
"""

from __future__ import annotations

import json
import os
import sqlite3
import ssl
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote, urlsplit

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS accounts ("
    " id TEXT PRIMARY KEY,"
    " email TEXT NOT NULL UNIQUE,"
    " password_hash TEXT NOT NULL,"
    " salt TEXT NOT NULL,"
    " created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS account_sessions ("
    " token_hash TEXT PRIMARY KEY,"
    " account_id TEXT NOT NULL,"
    " expires_at TEXT NOT NULL,"
    " created_at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS saved_trips ("
    " id TEXT PRIMARY KEY,"
    " account_id TEXT NOT NULL,"
    " title TEXT NOT NULL,"
    " payload TEXT NOT NULL,"
    " created_at TEXT NOT NULL,"
    " updated_at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS saved_trips_by_account ON saved_trips (account_id, updated_at)",
)

PLACEHOLDER = {"postgres": "%s", "sqlite": "?"}


def postgres_url() -> str:
    return os.environ.get("STAYSENSE_DATABASE_URL") or os.environ.get("DATABASE_URL") or ""


def sqlite_path() -> str:
    return os.environ.get("STAYSENSE_DB_PATH") or ""


def backend_name() -> str:
    if postgres_url():
        return "postgres"
    if sqlite_path():
        return "sqlite"
    return ""


def available() -> bool:
    return bool(backend_name())


def now() -> datetime:
    return datetime.now(timezone.utc)


def stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    name = backend_name()
    if name == "postgres":
        import pg8000.dbapi as pg8000

        parts = urlsplit(postgres_url())
        connection = pg8000.connect(
            user=unquote(parts.username or ""),
            password=unquote(parts.password or ""),
            host=parts.hostname or "",
            port=parts.port or 5432,
            database=(parts.path or "/postgres").lstrip("/"),
            ssl_context=ssl.create_default_context(),
            timeout=15,
        )
    elif name == "sqlite":
        connection = sqlite3.connect(sqlite_path())
    else:
        raise RuntimeError("no database is configured")
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


_schema_ready = False


def ensure_schema() -> None:
    global _schema_ready
    if _schema_ready or not available():
        return
    with connect() as connection:
        cursor = connection.cursor()
        for statement in SCHEMA:
            cursor.execute(statement)
    _schema_ready = True


def _run(sql: str, params: tuple = (), *, one: bool = False, many: bool = False):
    ensure_schema()
    statement = sql.format(P=PLACEHOLDER[backend_name()])
    with connect() as connection:
        cursor = connection.cursor()
        if params:
            cursor.execute(statement, params)
        else:
            cursor.execute(statement)
        if one:
            return cursor.fetchone()
        if many:
            return cursor.fetchall()
        return None


def create_account(email: str, password_hash: str, salt: str) -> dict:
    account_id = uuid.uuid4().hex
    created = stamp(now())
    _run(
        "INSERT INTO accounts (id, email, password_hash, salt, created_at) VALUES ({P}, {P}, {P}, {P}, {P})",
        (account_id, email, password_hash, salt, created),
    )
    return {"id": account_id, "email": email, "created_at": created}


def account_by_email(email: str):
    return _run(
        "SELECT id, email, password_hash, salt, created_at FROM accounts WHERE email = {P}",
        (email,),
        one=True,
    )


def account_by_id(account_id: str):
    return _run(
        "SELECT id, email, password_hash, salt, created_at FROM accounts WHERE id = {P}",
        (account_id,),
        one=True,
    )


def create_session(token_hash: str, account_id: str, expires_at: datetime) -> None:
    _run(
        "INSERT INTO account_sessions (token_hash, account_id, expires_at, created_at) VALUES ({P}, {P}, {P}, {P})",
        (token_hash, account_id, stamp(expires_at), stamp(now())),
    )


def session_account(token_hash: str):
    row = _run(
        "SELECT s.account_id, s.expires_at, a.email, a.created_at"
        " FROM account_sessions s JOIN accounts a ON a.id = s.account_id"
        " WHERE s.token_hash = {P}",
        (token_hash,),
        one=True,
    )
    if not row:
        return None
    if row[1] < stamp(now()):
        delete_session(token_hash)
        return None
    return {"id": row[0], "email": row[2], "created_at": row[3]}


def delete_session(token_hash: str) -> None:
    _run("DELETE FROM account_sessions WHERE token_hash = {P}", (token_hash,))


def purge_expired_sessions() -> None:
    _run("DELETE FROM account_sessions WHERE expires_at < {P}", (stamp(now()),))


def list_trips(account_id: str) -> list[dict]:
    rows = _run(
        "SELECT id, title, payload, created_at, updated_at FROM saved_trips"
        " WHERE account_id = {P} ORDER BY updated_at DESC",
        (account_id,),
        many=True,
    ) or []
    return [
        {"id": row[0], "title": row[1], "payload": json.loads(row[2]), "created_at": row[3], "updated_at": row[4]}
        for row in rows
    ]


def save_trip(account_id: str, title: str, payload: dict) -> dict:
    trip_id = uuid.uuid4().hex
    created = stamp(now())
    _run(
        "INSERT INTO saved_trips (id, account_id, title, payload, created_at, updated_at)"
        " VALUES ({P}, {P}, {P}, {P}, {P}, {P})",
        (trip_id, account_id, title, json.dumps(payload, ensure_ascii=False), created, created),
    )
    return {"id": trip_id, "title": title, "payload": payload, "created_at": created, "updated_at": created}


def delete_trip(account_id: str, trip_id: str) -> bool:
    row = _run(
        "SELECT id FROM saved_trips WHERE id = {P} AND account_id = {P}",
        (trip_id, account_id),
        one=True,
    )
    if not row:
        return False
    _run("DELETE FROM saved_trips WHERE id = {P} AND account_id = {P}", (trip_id, account_id))
    return True


def count_accounts() -> int:
    row = _run("SELECT COUNT(*) FROM accounts", one=True)
    return int(row[0]) if row else 0
