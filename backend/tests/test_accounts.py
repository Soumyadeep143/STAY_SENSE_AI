"""Accounts and saved trips, against a local database file."""

import importlib.util
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

ACCOUNT = "/api/v1/accounts"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("STAYSENSE_DB_PATH", str(tmp_path / "accounts.db"))
    monkeypatch.delenv("STAYSENSE_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    from app.accounts import store

    store._schema_ready = False
    path = Path(__file__).resolve().parents[2] / "api" / "index.py"
    spec = importlib.util.spec_from_file_location("staysense_accounts_adapter", path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    yield TestClient(adapter.app)
    store._schema_ready = False


def test_register_signs_in_and_me_knows_it(client):
    response = client.post(f"{ACCOUNT}/register", json={"email": "traveller@example.com", "password": "manali2026"})
    assert response.status_code == 200
    assert response.json()["status"] == "signed_in"
    assert client.cookies.get("staysense_session")
    me = client.get(f"{ACCOUNT}/me").json()
    assert me["status"] == "signed_in" and me["email"] == "traveller@example.com"


def test_the_password_is_never_stored_in_the_clear(client):
    from app.accounts import store

    client.post(f"{ACCOUNT}/register", json={"email": "plain@example.com", "password": "manali2026"})
    row = store.account_by_email("plain@example.com")
    assert "manali2026" not in row[2]
    assert len(row[2]) == 64 and len(row[3]) == 32


def test_a_second_account_cannot_take_the_same_email(client):
    client.post(f"{ACCOUNT}/register", json={"email": "twice@example.com", "password": "manali2026"})
    again = client.post(f"{ACCOUNT}/register", json={"email": "twice@example.com", "password": "another8"})
    assert again.status_code == 409
    assert again.json()["status"] == "email_taken"


def test_weak_password_and_bad_email_are_refused(client):
    assert client.post(f"{ACCOUNT}/register", json={"email": "short@example.com", "password": "short"}).status_code == 400
    assert client.post(f"{ACCOUNT}/register", json={"email": "not-an-email", "password": "manali2026"}).status_code == 400


def test_sign_in_needs_the_right_password(client):
    client.post(f"{ACCOUNT}/register", json={"email": "signin@example.com", "password": "manali2026"})
    client.post(f"{ACCOUNT}/logout")
    wrong = client.post(f"{ACCOUNT}/login", json={"email": "signin@example.com", "password": "wrongpass"})
    assert wrong.status_code == 401
    right = client.post(f"{ACCOUNT}/login", json={"email": "signin@example.com", "password": "manali2026"})
    assert right.status_code == 200 and right.json()["status"] == "signed_in"


def test_a_saved_trip_belongs_to_the_account_and_survives_a_new_session(client):
    client.post(f"{ACCOUNT}/register", json={"email": "saver@example.com", "password": "manali2026"})
    saved = client.post(
        f"{ACCOUNT}/trips",
        json={"title": "Bengaluru to Manali", "payload": {"destination": "manali", "budget": 5000, "travellers": 2, "days": 3}},
    )
    assert saved.status_code == 200
    trip_id = saved.json()["trip"]["id"]
    cookie = client.cookies.get("staysense_session")

    fresh = TestClient(client.app)
    fresh.cookies.set("staysense_session", cookie)
    trips = fresh.get(f"{ACCOUNT}/trips").json()["trips"]
    assert [trip["title"] for trip in trips] == ["Bengaluru to Manali"]
    assert trips[0]["payload"]["destination"] == "manali"

    assert fresh.delete(f"{ACCOUNT}/trips/{trip_id}").status_code == 200
    assert fresh.get(f"{ACCOUNT}/trips").json()["trips"] == []


def test_one_account_cannot_read_or_delete_another_accounts_trip(client):
    client.post(f"{ACCOUNT}/register", json={"email": "owner@example.com", "password": "manali2026"})
    trip_id = client.post(f"{ACCOUNT}/trips", json={"title": "Mine", "payload": {"destination": "manali"}}).json()["trip"]["id"]
    client.post(f"{ACCOUNT}/logout")
    client.post(f"{ACCOUNT}/register", json={"email": "other@example.com", "password": "manali2026"})
    assert client.get(f"{ACCOUNT}/trips").json()["trips"] == []
    assert client.delete(f"{ACCOUNT}/trips/{trip_id}").status_code == 404


def test_saving_needs_a_session(client):
    assert client.get(f"{ACCOUNT}/trips").status_code == 401
    assert client.post(f"{ACCOUNT}/trips", json={"title": "Nope", "payload": {}}).status_code == 401


def test_logout_ends_the_session_everywhere(client):
    client.post(f"{ACCOUNT}/register", json={"email": "leaver@example.com", "password": "manali2026"})
    cookie = client.cookies.get("staysense_session")
    client.post(f"{ACCOUNT}/logout")
    replay = TestClient(client.app)
    replay.cookies.set("staysense_session", cookie)
    assert replay.get(f"{ACCOUNT}/me").json()["status"] == "signed_out"


def test_without_a_database_every_route_says_so(client, monkeypatch):
    from app.accounts import store

    monkeypatch.setattr(store, "available", lambda: False)
    assert client.get(f"{ACCOUNT}/me").json()["status"] == "unavailable"
    assert client.post(f"{ACCOUNT}/register", json={"email": "x@example.com", "password": "manali2026"}).status_code == 503
    assert client.post(f"{ACCOUNT}/trips", json={"title": "x", "payload": {}}).status_code == 503
