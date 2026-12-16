"""The day plan: sourced hours or a named gap, every documented service, and days that add up."""
from __future__ import annotations

import pytest

from app.budget import engine, hours as hours_module

PARTIES = [(1, 2), (2, 3), (3, 5), (4, 7)]


def priced_destinations() -> list[str]:
    """Destinations the engine will actually price: a record with no missing section."""
    return sorted(record_id for record_id, destination in engine.destinations().items() if not destination.missing)


def plan_for(destination: str, travellers: int, days: int) -> dict:
    return engine.plan_trip(
        {
            "origin": "bengaluru",
            "destination": destination,
            "budget": {"amount": 1_00_000, "scope": "total"},
            "travellers": travellers,
            "days": days,
        }
    )["plan"]


@pytest.mark.parametrize("destination", priced_destinations())
@pytest.mark.parametrize("travellers,days", PARTIES)
def test_the_days_add_up_to_the_total_the_plan_states(destination, travellers, days):
    plan = plan_for(destination, travellers, days)
    itinerary = plan["sections"]["itinerary"]
    assert len(itinerary["days"]) == days
    assert sum(day["cost"]["total_low_paise"] for day in itinerary["days"]) == plan["totals"]["floor_paise"]
    assert sum(day["cost"]["total_high_paise"] for day in itinerary["days"]) == plan["totals"]["expected_paise"]
    assert sum(day["cost"]["contingency_low_paise"] for day in itinerary["days"]) == plan["totals"]["contingency_low_paise"]
    for day in itinerary["days"]:
        assert day["cost"]["total_low_paise"] <= day["cost"]["total_high_paise"]
        assert day["cost"]["total_low_paise"] >= 0


@pytest.mark.parametrize("destination", priced_destinations())
def test_a_sight_claims_hours_only_when_the_source_publishes_them(destination):
    plan = plan_for(destination, 2, 3)
    for day in plan["sections"]["itinerary"]["days"]:
        for item in day["items"]:
            if item["kind"] != "sight":
                continue
            if item["hours_status"] == "published":
                assert item["hours"], "a published hours line must carry the listed text"
                assert item["hours_source"]["url"].startswith("https://en.wikivoyage.org/wiki/")
                assert item["hours_source"]["retrieved_at"]
            else:
                assert item["hours"] is None
                assert "not published" in (item["hours_note"] or "")


def test_a_destination_with_one_documented_service_says_so_instead_of_implying_choice():
    record = engine.load_costs()["destinations"]["udaipur"]
    assert len(record["transport"]) == 1
    day_one = plan_for("udaipur", 2, 3)["sections"]["itinerary"]["days"][0]
    travel = day_one["items"][0]
    assert travel["kind"] == "travel"
    assert travel["alternatives"] == []
    assert "only service the dataset documents" in travel["alternatives_note"]


def test_a_destination_with_two_documented_services_lists_the_other_one_with_its_fare():
    record = engine.load_costs()["destinations"]["manali"]
    assert len(record["transport"]) == 2
    travel = plan_for("manali", 2, 3)["sections"]["itinerary"]["days"][0]["items"][0]
    assert len(travel["alternatives"]) == 1
    other = travel["alternatives"][0]
    assert other["per_person_one_way_low_paise"] > 0
    assert other["duration_hours"] > 0
    assert other["source"]["url"].startswith("http")


def test_every_hours_record_names_the_listing_it_was_read_from():
    for key, entry in hours_module.load_hours().items():
        assert ":" in key
        assert entry["source"]["publisher"] == "Wikivoyage"
        assert entry["source"]["retrieved_at"]
        if entry["hours_status"] == "published":
            assert entry["hours"]
            assert entry["listed_as"]
        else:
            assert entry["hours"] is None
