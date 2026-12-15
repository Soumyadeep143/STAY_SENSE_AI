"""Licensed imagery, real coordinates and the provider adapters.

The rule these tests enforce: an image is rendered only when it carries an
author, a licence, a licence URL and the Commons file page, and the file it
points at actually exists.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.budget.engine import plan_trip  # noqa: E402
from app.providers import imagery, provider_status  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend" / "public"
ALLOWED = ("cc by", "cc by-sa", "cc0", "public domain")


def request(**overrides):
    payload = {
        "origin": "bengaluru",
        "destination": "manali",
        "budget": {"amount": 5000, "scope": "total"},
        "travellers": 2,
        "days": 3,
    }
    payload.update(overrides)
    return payload


def test_every_image_carries_a_credit_and_a_licence_in_the_allowed_set():
    for key, record in imagery.load_imagery()["images"].items():
        credit = record["credit"]
        assert credit["author"], key
        assert credit["licence_url"].startswith("https://creativecommons.org/"), key
        assert credit["file_page"].startswith("https://"), key
        assert credit["source"], key
        assert any(credit["licence"].lower().startswith(allowed) for allowed in ALLOWED), key


def test_every_image_file_exists_at_every_declared_width():
    for key, record in imagery.load_imagery()["images"].items():
        for width in record["widths"]:
            path = PUBLIC / "places" / f"{key}-{width}.webp"
            assert path.is_file(), path
            assert path.stat().st_size > 5000, path


def test_the_response_carries_the_credit_for_every_image_it_uses():
    result = plan_trip(request())
    assert result["images"]
    for image in result["images"]:
        assert image["author"] and image["licence"] and image["file_page"]
    used = {image["key"] for image in result["images"]}
    assert result["plan"]["destination"]["image"]["key"] in used
    assert set(image["key"] for image in result["licences"]) == used


def test_a_stay_card_labels_the_category_and_the_area_separately():
    plan = plan_trip(request())["plan"]
    stay = next(line for line in plan["lines"] if line["category"] == "accommodation")
    assert stay["image"]["role"] == "category"
    assert stay["image"]["label"] == "Illustrative of the category, not this property"
    assert stay["area_image"]["role"] == "area"
    assert stay["area_image"]["label"] == "Area photograph, not the property"
    assert "provider agreement" in stay["image_note"]


def test_a_food_line_shows_the_regional_dish_and_names_the_missing_provider():
    plan = plan_trip(request())["plan"]
    food = next(line for line in plan["lines"] if line["category"] == "food")
    assert food["image"]["role"] == "dish"
    assert food["image"]["label"] == "Illustrative of the dish, not a restaurant plate"
    assert "places provider key" in food["image_note"]


def test_every_transport_option_shows_its_mode_with_the_service_caveat():
    plan = plan_trip(request())["plan"]
    for option in plan["transport"]["options"]:
        assert option["image"]["role"] == "mode"
        assert option["image"]["label"] == "Illustrative of the mode, not this service"


def test_every_destination_can_illustrate_all_three_categories():
    from app.budget.engine import destinations
    from app.providers import imagery

    for key, destination in destinations().items():
        if destination.missing:
            continue
        assert imagery.mode_image("train"), key
        assert imagery.dish_image(key), key
        assert imagery.stay_category_image(key), key
        assert imagery.destination_image(key), key


def test_map_stops_use_real_coordinates_with_a_source():
    plan = plan_trip(request())["plan"]
    stops = plan["map"]["stops"]
    assert len(stops) == 3
    for stop in stops:
        assert 8 <= stop["lat"] <= 36 and 68 <= stop["lon"] <= 98, stop["label"]
        assert stop["source"]["publisher"] == "Wikidata"
        assert stop["source"]["id"].startswith("Q")
        assert stop["source"]["url"].startswith("https://www.wikidata.org/wiki/Q")
    assert plan["map"]["attribution"] == "OpenStreetMap contributors"
    assert plan["map"]["categories"] == ["area", "attraction"]


def test_alternatives_carry_a_picture_and_a_pin():
    rows = plan_trip(request())["alternatives"]
    assert rows
    for row in rows:
        assert row["image"]["credit"]["author"]
        assert row["coords"]["source"]["publisher"] == "Wikidata"


def test_providers_report_unavailable_with_a_reason_and_what_they_would_return():
    status = provider_status()
    for key in ("places", "stays"):
        assert status[key]["status"] == "unavailable"
        assert status[key]["code"]
        assert status[key]["requires"]
        assert status[key]["would_return"]
        assert status[key]["message"]


def test_the_places_adapter_returns_the_reason_without_a_key(monkeypatch):
    monkeypatch.delenv("GOOGLE_PLACES_API_KEY", raising=False)
    from app.providers import places

    result = places.places_lookup("breakfast in Manali")
    assert result["status"] == "unavailable"
    assert result["code"] == "provider_not_configured"
    assert result["results"] == []


def test_the_stay_adapter_returns_the_reason_without_a_partnership(monkeypatch):
    monkeypatch.delenv("STAY_PROVIDER_API_KEY", raising=False)
    from app.providers import stays

    result = stays.stays_lookup("manali-budget-room")
    assert result["status"] == "unavailable"
    assert result["code"] == "no_provider_partnership"
    assert result["results"] == []


def test_an_image_reference_without_credit_is_refused(tmp_path, monkeypatch):
    broken = {"version": 1, "retrieved_at": "2026-12-15", "images": {
        "x": {"file": "x", "kind": "hero", "subject": "s", "caption": "c", "widths": [480], "aspect": 1.6,
              "credit": {"author": "", "licence": "CC BY-SA 4.0", "licence_url": "", "file_page": "", "source": ""}},
    }, "by_destination": {}, "by_sightseeing": {}}
    path = tmp_path / "imagery.json"
    path.write_text(json.dumps(broken))
    monkeypatch.setattr(imagery, "DATA_PATH", path)
    imagery.load_imagery.cache_clear()
    try:
        with pytest.raises(ValueError):
            imagery.load_imagery()
    finally:
        imagery.load_imagery.cache_clear()


def test_every_featured_city_carries_a_credited_photograph():
    from app.budget import catalog as world_catalog

    cards = world_catalog.featured()
    world = [card for card in cards if card["evidence_tier"] != 1]
    assert world, "the featured list holds no world cities"
    for card in world:
        image = imagery.city_image(card["name"])
        assert image, card["name"]
        assert image["src"].startswith("/places/city-")
        assert image["credit"]["author"] and image["credit"]["file_page"].startswith("https://commons.wikimedia.org/")
        assert image["label"], card["name"]
