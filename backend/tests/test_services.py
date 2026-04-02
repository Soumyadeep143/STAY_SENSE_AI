# backend/tests/test_services.py

from app.services.intent_extractor import extract_intent


def test_intent_extraction():
    query = "safe stay for solo female near MG Road"

    intent = extract_intent(query)

    assert intent["persona"] == "solo_female"
    assert "safety" in intent["priority"]