"""The public adapter routes for the budget planner."""

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

path = Path(__file__).resolve().parents[2] / "api" / "index.py"
spec = importlib.util.spec_from_file_location("staysense_budget_adapter", path)
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
client = TestClient(adapter.app)

PLAN = "/api/v1/travel/plan/budget"
SCENARIO_A = {
    "origin": "bengaluru",
    "destination": "manali",
    "budget": {"amount": 5000, "scope": "total"},
    "travellers": 2,
    "days": 3,
}


def test_scenario_a_answers_over_http():
    response = client.post(PLAN, json=SCENARIO_A)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["feasibility"]["state"] == "not_feasible"
    assert body["plan"]["budget"]["deficit_vs_floor_paise"] == 1_249_000
    assert body["plan"]["totals"]["floor_paise"] == 1_749_000
    assert response.headers["cache-control"] == "no-store"


def test_every_plan_line_is_labelled_over_http():
    body = client.post(PLAN, json=SCENARIO_A).json()
    assert body["plan"]["lines"]
    for line in body["plan"]["lines"]:
        assert line["status"] in {"official_published", "third_party_listed", "indicative"}
        assert line["source"]["url"].startswith("https://")


def test_destination_list_declares_what_is_missing():
    body = client.get("/api/v1/travel/plan/destinations").json()
    assert body["count"] == 15
    munnar = next(item for item in body["destinations"] if item["id"] == "munnar")
    assert munnar["missing_data"] == []
    shimla = next(item for item in body["destinations"] if item["id"] == "shimla")
    # Shimla publishes no transport fare: the only train on the pair is a seasonal special.
    assert shimla["missing_data"] == ["transport"]
    rishikesh = next(item for item in body["destinations"] if item["id"] == "rishikesh")
    assert rishikesh["missing_data"] == []
    amritsar = next(item for item in body["destinations"] if item["id"] == "amritsar")
    assert amritsar["missing_data"] == []
    varanasi = next(item for item in body["destinations"] if item["id"] == "varanasi")
    assert varanasi["missing_data"] == []
    udaipur = next(item for item in body["destinations"] if item["id"] == "udaipur")
    assert udaipur["missing_data"] == []
    jaipur = next(item for item in body["destinations"] if item["id"] == "jaipur")
    assert jaipur["missing_data"] == []
    coorg = next(item for item in body["destinations"] if item["id"] == "coorg")
    assert "food" in coorg["missing_data"]
    manali = next(item for item in body["destinations"] if item["id"] == "manali")
    assert manali["missing_data"] == []


def test_source_list_is_public_and_dated():
    body = client.get("/api/v1/travel/plan/sources").json()
    assert body["count"] == 37
    for source in body["sources"]:
        assert source["url"].startswith("https://")
        assert source["retrieved_at"]


def test_bad_payloads_are_rejected_without_leaking_internals():
    for payload in (
        {**SCENARIO_A, "budget": {"amount": 0, "scope": "total"}},
        {**SCENARIO_A, "days": 1},
        {**SCENARIO_A, "travellers": 99},
        {**SCENARIO_A, "unknown": True},
        {"origin": "bengaluru"},
    ):
        response = client.post(PLAN, json=payload)
        assert response.status_code == 422
        assert response.json()["message"] == "Invalid budget request."
        assert "detail" not in response.json()


def test_engine_refusals_come_back_as_a_plain_reason():
    response = client.post(PLAN, json={**SCENARIO_A, "origin": "atlantis"})
    assert response.status_code == 422
    assert response.json()["message"].startswith("origin must be one of")


def test_planner_routes_do_not_open_the_agent_surface():
    for path in ("/api/v1/travel/plan/analyze", "/api/v1/travel/plan/stats", "/api/v1/travel/plan/agents"):
        assert client.get(path).status_code == 404


def test_provider_routes_state_what_is_missing():
    body = client.get("/api/v1/travel/plan/providers").json()
    assert body["providers"]["places"]["status"] == "unavailable"
    assert body["providers"]["places"]["requires"] == "GOOGLE_PLACES_API_KEY"
    assert body["providers"]["stays"]["code"] == "no_provider_partnership"


def test_imagery_route_publishes_the_licence_list():
    body = client.get("/api/v1/travel/plan/imagery").json()
    assert body["count"] == len(body["images"])
    for image in body["images"]:
        assert image["author"] and image["licence"] and image["file_page"]


def test_plan_over_http_carries_images_with_credits():
    body = client.post(PLAN, json=SCENARIO_A).json()
    assert body["images"]
    assert all(image["file_page"].startswith("https://commons.wikimedia.org/") for image in body["images"])
    assert body["plan"]["map"]["stops"]


def test_published_figures_survive_into_the_api_response():
    body = client.post(PLAN, json=SCENARIO_A).json()
    transport = next(line for line in body["plan"]["lines"] if line["category"] == "transport")
    assert transport["published"][0]["text"] == "Rs 950 to 1,050"
    assert transport["published"][0]["source_url"].startswith("https://")
    assert all(line["published"] for line in body["plan"]["lines"])


ASK = "/api/v1/travel/plan/ask"


def test_ask_route_answers_with_the_engine_plan_and_its_reading():
    response = client.post(ASK, json={"text": "I am travelling from Bangalore to Manali for 3 days with 2 people, budget 5000 rupees"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["understood"]["destination"] == "Manali"
    assert body["understood"]["travellers"] == 2
    assert body["plan"]["plan"]["feasibility"]["state"] == "not_feasible"
    assert body["plan"]["plan"]["totals"]["floor_paise"] == 1749000
    assert {item["field"] for item in body["reading"]} >= {"destination", "budget", "travellers", "days"}


def test_ask_route_asks_for_one_missing_detail_instead_of_planning():
    response = client.post(ASK, json={"text": "Manali for 3 days with 2 people"})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "needs_more"
    assert body["question"]["field"] == "budget"
    assert "plan" not in body


def test_ask_route_names_a_destination_it_cannot_price():
    response = client.post(ASK, json={"text": "I want to go to Goa for 4 days with 20000 rupees for two people"})
    body = response.json()
    assert body["status"] == "unknown_destination"
    assert "Goa" in body["note"]
    assert len(body["alternatives"]) == 15
    assert "plan" not in body


def test_ask_route_rejects_an_empty_request():
    assert client.post(ASK, json={"text": ""}).status_code == 422
    assert client.post(ASK, json={"text": "x"}).status_code == 422


CITIES = "/api/v1/travel/plan/cities"
COVERAGE = "/api/v1/travel/plan/coverage"


def test_cities_route_returns_rows_with_their_evidence_tier():
    body = client.get(CITIES, params={"q": "lisbon"}).json()
    assert body["status"] == "success"
    assert body["cities"][0]["name"] == "Lisbon"
    assert body["cities"][0]["evidence_tier"] == 2
    assert body["cities"][0]["evidence_label"] == "Country estimate"
    assert "not a city fare" in body["cities"][0]["evidence_note"]


def test_cities_route_puts_a_priced_destination_in_tier_one():
    body = client.get(CITIES, params={"q": "manali"}).json()
    assert body["cities"][0]["evidence_tier"] == 1
    assert body["cities"][0]["starting_price"]["priced"] is True


def test_coverage_route_publishes_the_numbers():
    body = client.get(COVERAGE).json()
    assert body["status"] == "success"
    assert body["searchable_destinations"] > 5000
    assert body["tier_one_cities"] == 15
    assert body["countries_with_a_price_index"] >= 150
    assert body["catalogue_source"]["licence"] == "CC BY 4.0"


FEATURED = "/api/v1/travel/plan/featured"


def test_featured_route_carries_a_tier_on_every_card_and_no_fare_for_estimates():
    body = client.get(FEATURED).json()
    assert body["status"] == "success"
    assert body["count"] >= 8
    tiers = {card["evidence_tier"] for card in body["cards"]}
    assert tiers == {1, 2}
    for card in body["cards"]:
        if card["evidence_tier"] == 2:
            assert "starting_price" not in card
            assert card["country_price_index"] > 0


def test_estimate_route_says_no_live_price_applies():
    body = client.get("/api/v1/travel/plan/estimate", params={"city": "Lisbon"}).json()
    assert body["status"] == "ok"
    assert body["live"]["status"] == "unavailable"
    assert body["live"]["applied"] is False
    assert "dated public listing" in body["live"]["note"]


def test_providers_route_names_the_live_feed_state():
    body = client.get("/api/v1/travel/plan/providers").json()
    assert body["providers"]["live_prices"]["status"] == "unavailable"
    assert body["providers"]["live_prices"]["requires"] == "TRAVEL_PRICE_FEED_API_KEY"
