"""The collector's gates: refusal is the default and every line carries its page."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import collect_destination as collector


PAGE = """
== Get in ==
Trains from Bengaluru take about 6 hours and cost ₹250.
== Get around ==
An auto-rickshaw across town is about ₹60.
== See ==
* {{see | name=Old Fort | price=₹40 | hours=9AM-5PM | content=A fort.}}
* {{see | name=Town Museum | price=₹20 | hours= | content=A museum with no hours listed.}}
== Eat ==
* {{eat | name=Thali House | price=₹120 | content=Thalis.}}
* {{eat | name=Cafe Two | price=₹200 | content=Coffee.}}
* {{eat | name=Dhaba | price=₹150 | content=Meals.}}
== Sleep ==
* {{sleep | name=Guesthouse A | price=₹900 | content=Rooms.}}
* {{sleep | name=Guesthouse B | price=₹1,400 | content=Rooms.}}
"""


def sections_of(page: str = PAGE) -> dict[str, str]:
    return collector.sections(page)


def test_a_subsection_belongs_to_its_parent_section():
    parts = collector.sections("== Eat ==\n* {{eat | name=A | price=₹100}}\n=== Budget ===\n* {{eat | name=B | price=₹50}}\n")
    assert "{{eat" in parts["eat"]
    assert "name=B" in parts["eat"]


def test_prices_read_rupees_and_ranges():
    assert collector.prices("₹1,200") == [(1200, 1200)]
    assert collector.prices("Rs 350 - Rs 650") == [(350, 650)]
    assert collector.prices("no money here") == []


def test_transport_is_refused_when_no_train_number_was_supplied():
    line, why = collector.transport_line([], "MAQ", "SBC", "bengaluru", "Mangalore")
    assert line is None
    assert "will not invent one" in why


def test_transport_takes_the_cheapest_documented_sleeper_and_keeps_the_3ac_as_the_high_end(monkeypatch):
    fares = {
        "11111": {"train": "11111", "url": "https://erail.in/train-fare/11111?from=SBC&to=MAQ", "km": 424,
                  "time": "9:35", "sl": 380, "three_a": 1005, "classes": {}},
        "22222": {"train": "22222", "url": "https://erail.in/train-fare/22222?from=SBC&to=MAQ", "km": 503,
                  "time": "12:05", "sl": 275, "three_a": 725, "classes": {}},
    }
    monkeypatch.setattr(collector, "pair_km", lambda a, b: {"11111": 424, "22222": 503})
    monkeypatch.setattr(collector, "train_fare", lambda train, a, b, expect_km=None: (fares[train], ""))
    line, why = collector.transport_line(["11111", "22222"], "MAQ", "SBC", "bengaluru", "Mangalore")
    assert line["id"] == "collected-train-22222"
    assert line["per_person_one_way"] == {"low": 27500, "high": 72500}
    assert line["distance_km"] == 503
    assert line["duration_hours"] == 12
    assert line["source"]["publisher"].startswith("erail.in")
    assert line["source"]["url"].startswith("https://erail.in/train-fare/22222")
    assert [entry["text"] for entry in line["published"]] == ["Rs 275", "Rs 725"]
    assert line["other_trains_read"][0]["train"] == "11111"


def test_a_fare_page_without_a_sleeper_fare_is_refused(monkeypatch):
    monkeypatch.setattr(collector, "pair_km", lambda a, b: {"16511": 424})
    monkeypatch.setattr(collector, "train_fare", lambda train, a, b, expect_km=None: (None, "publishes no sleeper and 3AC fare"))
    line, why = collector.transport_line(["16511"], "MAQ", "SBC", "bengaluru", "Mangalore")
    assert line is None and "no sleeper and 3AC fare" in why


def test_food_band_needs_three_per_meal_prices():
    food, why = collector.food_line(sections_of()["eat"], "https://example/page")
    assert food and food["low"] == 24000  # two meals at the cheapest ₹120
    assert food["source"]["publisher"] == "Wikivoyage"
    assert "3 separately published per-meal prices" in food["basis"]
    assert food["priced_items"] == 3
    none, why = collector.food_line("* {{eat | name=One | price=₹100}}\n* {{eat | name=Two | price=₹200}}", "https://example/page")
    assert none is None and "at least three" in why


def test_a_room_rate_or_group_platter_is_not_a_meal_price():
    assert collector.meal_prices({"price": "₹1,400 per room"}) == []
    assert collector.meal_prices({"price": "₹900 for two"}) == []
    assert collector.meal_prices({"price": "₹4,000"}) == []  # above a per-meal ceiling
    assert collector.meal_prices({"price": "₹120"}) == [(120, 120)]


def test_a_meal_price_stated_in_prose_counts_and_is_quoted():
    block = "Thalis cost about ₹140 and a full meal is ₹150. Breakfast is ₹60."
    food, why = collector.food_line(block, "https://example/page")
    assert food, why
    assert food["low"] == 12000  # two meals at the cheapest ₹60
    assert food["published"][0]["text"] == "Breakfast is ₹60."
    assert "A meal as the page describes it" == food["published"][0]["label"]


def test_a_sight_with_a_fee_is_kept_with_its_hours_only_when_published():
    sights, why = collector.sightseeing_lines([sections_of()["see"]], "https://example/page")
    assert [sight["label"] for sight in sights] == ["Old Fort", "Town Museum"]
    assert sights[0]["hours_listed"] == "9AM-5PM"
    assert "hours_listed" not in sights[1]
    assert all(sight["source"]["url"] == "https://example/page" for sight in sights)


def test_a_page_with_no_priced_sight_is_refused():
    sights, why = collector.sightseeing_lines(["* {{see | name=Free Temple | price= | content=x}}"], "https://example/page")
    assert sights == [] and "no see or do listing" in why


def test_stays_band_comes_from_the_priced_listings_on_the_page():
    stay, why = collector.stay_line(sections_of()["sleep"], "https://example/page")
    assert stay["per_room_night"]["low"] == 90000
    assert stay["per_room_night"]["high"] == 115000  # the median of the priced listings, as the basis says
    assert "median" in stay["basis"]
    assert stay["source"]["url"] == "https://example/page"


def test_a_region_page_follows_its_district_pages(monkeypatch):
    region = "== Districts ==\n* [[North District]]\n* [[South District]]\n"
    district = "== Eat ==\n* {{eat | name=A | price=₹100}}\n* {{eat | name=B | price=₹150}}\n* {{eat | name=C | price=₹200}}\n"

    def fake_fetch(page):
        if page == "Region":
            return region, "https://en.wikivoyage.org/wiki/Region"
        return district, f"https://en.wikivoyage.org/wiki/{page.replace(' ', '_')}"

    monkeypatch.setattr(collector, "fetch", fake_fetch)
    record = collector.collect("Region", "bengaluru", station="XXX", trains=[], follow=True)
    assert record["collector"]["pages_followed"], "the district pages were not followed"
    assert record["collector"]["gates"]["food"]["ok"] is True


def test_a_refused_city_carries_no_record_at_all(monkeypatch):
    monkeypatch.setattr(collector, "fetch", lambda page: ("== Get in ==\nNothing about fares.\n", "https://example/page"))
    record = collector.collect("Nowhere", "bengaluru")
    assert record["status"] == "refused"
    assert "record" not in record
    assert len(record["missing"]) == len(collector.REQUIRED)
    assert all(item.split(":")[0] in collector.REQUIRED for item in record["missing"])


def test_a_facebook_link_is_skipped_rather_than_fought(monkeypatch):
    def boom(url):
        raise AssertionError("the collector tried to read a Facebook page")
    monkeypatch.setattr(collector, "http", boom)
    prices, source = collector.menu_prices({"name": "Cafe", "url": "https://www.facebook.com/cafe"})
    assert prices == [] and source is None


def test_menu_prices_come_from_the_restaurants_own_page_with_its_own_source(monkeypatch):
    menu = "<html><body><h3>Veg Thali</h3><p>Rs 140</p><p>Masala Dosa Rs 70</p><p>Coffee ₹30</p></body></html>"
    monkeypatch.setattr(collector, "http", lambda url: menu)
    prices, source = collector.menu_prices({"name": "Cafe", "url": "https://example-restaurant.in/menu"})
    assert [(low, label) for low, _, label, _ in prices] == [(140, "Veg Thali"), (70, "Masala Dosa"), (30, "Coffee")]
    assert source["publisher"] == "example-restaurant.in"
    assert source["url"] == "https://example-restaurant.in/menu"
    assert source["retrieved_at"]


def test_the_food_band_counts_menu_prices_and_says_how_many_it_rests_on(monkeypatch):
    menu = "<p>Thali Rs 140</p><p>Dosa Rs 70</p><p>Coffee ₹30</p>"
    monkeypatch.setattr(collector, "http", lambda url: menu)
    block = "== Eat ==\n* {{eat | name=Cafe | url=https://example-restaurant.in/menu | price= | content=x}}\n"
    food, why = collector.food_line(block, "https://en.wikivoyage.org/wiki/City")
    assert food, why
    assert food["priced_items"] == 3
    assert "rests on 3 separately published prices" in food["basis"]
    assert food["sources"][0]["url"] == "https://en.wikivoyage.org/wiki/City"
    assert food["sources"][1]["url"] == "https://example-restaurant.in/menu"


def test_the_count_sentence_warns_when_the_band_rests_on_one_or_two():
    assert "fewer than three" in collector.evidence_sentence(2)
    assert "one listing rather than" in collector.evidence_sentence(1)
    assert "fewer than three" not in collector.evidence_sentence(4)


def test_the_distance_gate_refuses_a_page_quoting_the_whole_route():
    ok, why = collector.distance_gate(670, 250)
    assert ok is False
    assert "2.7x" in why and "whole route" in why


def test_the_distance_gate_accepts_a_page_close_to_the_leg():
    ok, _ = collector.distance_gate(448, 448)
    assert ok is True
    ok, _ = collector.distance_gate(637, 613)  # a little longer than the median, still the segment
    assert ok is True


def test_the_distance_gate_refuses_when_there_is_no_documented_distance():
    ok, why = collector.distance_gate(400, None)
    assert ok is False and "cannot be tied to the segment" in why


def test_the_rishikesh_fare_is_refused_because_11449_quotes_its_whole_route():
    try:
        line, why = collector.transport_line(["11449"], "HW", "NDLS", "delhi", "Rishikesh")
    except Exception as error:  # network unavailable: the gate itself is covered above
        pytest.skip(f"erail unreachable: {error}")
    assert line is None
    assert "11449" in why and "whole route" in why


def test_a_city_whose_station_has_another_name_is_still_matched(monkeypatch):
    import collect_batch as batch
    monkeypatch.setattr(batch, "station_name", lambda code: {"ERS": "Ernakulam Jn Station Live Status of trains",
                                                             "HWH": "Howrah Jn Station Live Status of trains",
                                                             "MAQ": "Mangalore Central Station Live Status of trains"}[code])
    assert batch.station_matches("Kochi", "ERS")[0] is True
    assert batch.station_matches("Kolkata", "HWH")[0] is True
    assert batch.station_matches("Mangalore", "MAQ")[0] is True
    # A wrong code is still refused: the alias list widens the name, not the match.
    assert batch.station_matches("Kochi", "HWH")[0] is False
