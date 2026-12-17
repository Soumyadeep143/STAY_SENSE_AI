"""The collector's gates: refusal is the default and every line carries its page."""
from __future__ import annotations

import sys
from pathlib import Path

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


def test_transport_needs_a_fare_from_the_origin_with_a_duration():
    line, why = collector.transport_line(sections_of()["get in"], "bengaluru", "https://example/page")
    assert line and line["duration_hours"] == 6
    assert line["per_person_one_way"] == {"low": 25000, "high": 25000}
    assert line["source"]["url"] == "https://example/page"
    assert line["source"]["retrieved_at"]
    assert "₹250" in line["basis"]
    missing, why = collector.transport_line("Trains run from Bengaluru.", "bengaluru", "https://example/page")
    assert missing is None and "no published fare" in why


def test_transport_refuses_a_fare_with_no_duration_rather_than_inventing_one():
    line, why = collector.transport_line("Buses from Bengaluru cost ₹400.", "bengaluru", "https://example/page")
    assert line is None
    assert "no journey duration" in why


def test_food_band_needs_two_priced_listings():
    food, why = collector.food_line(sections_of()["eat"], "https://example/page")
    assert food and food["low"] == 24000  # two meals at the cheapest ₹120
    assert food["source"]["publisher"] == "Wikivoyage"
    assert "3 priced eat listings" in food["basis"]
    none, why = collector.food_line("* {{eat | name=Only | price=₹100}}", "https://example/page")
    assert none is None and "at least two" in why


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


def test_a_refused_city_carries_no_record_at_all(monkeypatch):
    monkeypatch.setattr(collector, "fetch", lambda page: ("== Get in ==\nNothing about fares.\n", "https://example/page"))
    record = collector.collect("Nowhere", "bengaluru")
    assert record["status"] == "refused"
    assert "record" not in record
    assert len(record["missing"]) == len(collector.REQUIRED)
    assert all(item.split(":")[0] in collector.REQUIRED for item in record["missing"])
