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


@pytest.mark.parametrize("destination", priced_destinations())
@pytest.mark.parametrize("travellers,days", [(2, 2), (2, 3), (3, 5)])
def test_a_day_that_carries_a_journey_is_never_given_a_sightseeing_stop(destination, travellers, days):
    plan = plan_for(destination, travellers, days)
    for day in plan["sections"]["itinerary"]["days"]:
        kinds = [item["kind"] for item in day["items"]]
        if "travel" in kinds:
            assert day["kind"] == "travel"
            assert "sight" not in kinds, f"{destination} day {day['day']} holds a journey and a sight"
            assert day["travel_hours"] > 0
            assert day["travel_note"]
        else:
            assert day["kind"] == "in_city"
            assert day["travel_hours"] == 0


def test_a_two_day_trip_on_a_long_journey_says_no_sightseeing_fits():
    plan = plan_for("udaipur", 2, 2)
    itinerary = plan["sections"]["itinerary"]
    assert [day["kind"] for day in itinerary["days"]] == ["travel", "travel"]
    assert "no day without a journey" in itinerary["days"][0]["travel_note"]
    assert len(itinerary["not_fitting"]) == 2
    assert all("does not fit" in item["reason"] for item in itinerary["not_fitting"])


def test_the_sights_that_do_not_fit_come_with_the_cost_of_the_extra_day():
    plan = plan_for("udaipur", 2, 3)
    itinerary = plan["sections"]["itinerary"]
    assert [item["title"] for item in itinerary["not_fitting"]] == ["City Palace grounds and terraces"]
    extra = itinerary["extra_day"]
    assert extra["days"] == 4
    assert extra["added_floor_paise"] > 0
    assert extra["added_expected_paise"] > extra["added_floor_paise"]
    # The extra day is the engine's own price for one more day, not a made-up figure.
    assert extra["floor_paise"] == plan_for("udaipur", 2, 4)["totals"]["floor_paise"]


def test_the_reason_states_the_documented_journey_and_the_days_without_one():
    plan = plan_for("udaipur", 2, 3)
    itinerary = plan["sections"]["itinerary"]
    reason = itinerary["not_fitting"][0]["reason"]
    assert "39-hour journey" in reason
    assert "1 day without travel" in reason


def test_every_food_band_states_how_many_published_prices_it_rests_on():
    for destination in priced_destinations():
        plan = plan_for(destination, 2, 3)
        food = plan["sections"]["food"]
        count = food["priced_items"]
        assert count == len(food["published"]), f"{destination}: count does not match the prices cited"
        assert "separately published price" in food["basis"]
        assert f"{count} separately published" in food["basis"] or count == 1 and "1 separately published" in food["basis"]
        if count < 3:
            assert "fewer than three" in food["basis"] or "one listing rather than" in food["basis"]
        else:
            assert "fewer than three" not in food["basis"]


def test_the_food_line_in_the_cost_breakdown_carries_the_same_count():
    plan = plan_for("udaipur", 2, 3)
    line = next(entry for entry in plan["lines"] if entry["category"] == "food")
    assert "separately published price" in line["basis"]
    assert plan["sections"]["food"]["priced_items"] == len(plan["sections"]["food"]["published"])


def test_every_cost_line_carries_the_result_of_the_last_re_read():
    plan = plan_for("udaipur", 2, 3)
    for line in plan["lines"]:
        verification = line["verification"]
        assert verification["status"] in ("unchanged", "changed", "withdrawn", "unreadable", "not_checked")
        assert verification["label"]
    unchanged = [line for line in plan["lines"] if line["verification"]["status"] == "unchanged"]
    assert unchanged, "no line in the plan could be re-verified"


def test_a_changed_page_is_flagged_on_the_figure_and_does_not_rewrite_it(monkeypatch):
    from app.budget import verification as verification_provider
    fake = {
        "checked_at": "2026-12-18T00:00:00+00:00",
        "pages": {"https://example/page": {"status": "changed", "figures": [{"quote": "Rs 400", "status": "changed"}]}},
    }
    monkeypatch.setattr(verification_provider, "load", lambda: fake)
    result = verification_provider.for_url("https://example/page")
    assert result["status"] == "changed"
    assert result["label"] == "Source changed since we read it"
    assert result["changed_figures"] == ["Rs 400"]
    # The record itself is untouched: the engine reads the status, it never rewrites the figure.
    plan = plan_for("udaipur", 2, 3)
    assert plan["totals"]["floor_paise"] > 0


def test_a_line_with_no_published_figure_is_unpriced_never_unchanged():
    from app.budget.engine import _line_verification
    result = _line_verification({"source": {"url": "https://example/page"}, "published": []})
    assert result["status"] == "unpriced"
    assert result["label"] == "No published figure to re-read"


def test_a_destination_with_no_published_transport_fare_cannot_be_priced_and_says_why():
    result = engine.plan_trip({"origin": "bengaluru", "destination": "shimla",
                               "budget": {"amount": 20000, "scope": "total"}, "travellers": 2, "days": 3})
    assert result["status"] == "incomplete_data"
    assert "transport" in result["missing_data"]
    assert "Sankranti" in result["message"]
    assert result["plan"] is None


def test_the_remaining_destinations_still_price_and_carry_verification():
    for destination in ("amritsar", "munnar", "rishikesh", "udaipur"):
        plan = plan_for(destination, 2, 3)
        assert plan["totals"]["floor_paise"] > 0
        for line in plan["lines"]:
            assert line["verification"]["status"] in ("unchanged", "changed", "withdrawn", "unreadable", "unpriced", "not_checked")
