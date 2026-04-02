# backend/tests/test_api.py

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200


def test_analyze():
    payload = {
        "query": "safe stay for solo female",
        "location": "MG Road Bangalore"
    }

    response = client.post("/api/v1/travel/analyze", json=payload)

    assert response.status_code == 200
    data = response.json()

    assert "data" in data or "area" in data