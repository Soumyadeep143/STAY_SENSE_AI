"""Tests for the deterministic budget engine.

These tests exist to keep four promises: the arithmetic is integer and exact,
every figure carries provenance, the feasibility state follows the numbers
rather than the other way round, and no language model or network call is
involved anywhere.
"""

import json
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.budget import engine  # noqa: E402
from app.budget.engine import (  # noqa: E402
    BudgetError,
    classify,
    cost_sources,
    destinations,
    load_costs,
    plan_trip,
    trip_lines,
)


def request(**overrides):
    payload = {
        "origin": "bengaluru",
        "destination": "manali",
        "budget": {"amount": 5000, "scope": "total"},
        "travellers": 2,
        "days": 3,
    }
    for key, value in overrides.items():
        if key == "budget":
            payload["budget"] = value
        else:
            payload[key] = value
    return payload


# ---------------------------------------------------------------- scenario A


def test_scenario_a_is_not_feasible_and_states_the_shortfall():
    result = plan_trip(request())
    plan = result["plan"]
    assert result["feasibility"]["state"] == "not_feasible"
    assert plan["totals"]["floor_paise"] == 1_749_000  # Rs 17,490 for two, three days
    assert plan["budget"]["deficit_vs_floor_paise"] == 1_249_000  # Rs 12,490 short
    assert plan["budget"]["total_paise"] == 500_000


def test_scenario_a_reports_that_the_cheapest_journey_does_not_fit_three_days():
    plan = plan_trip(request())["plan"]
    assert plan["duration"]["cheapest_round_trip_hours"] == 114
    assert plan["duration"]["trip_window_hours"] == 48
    assert plan["duration"]["cheapest_fits_window"] is False
    assert plan["transport"]["any_option_fits_window"] is True  # the flight does fit the window


def test_scenario_a_never_returns_a_feasible_trip_for_a_budget_it_cannot_meet():
    for amount in (1000, 3000, 5000, 9000, 12000):
        result = plan_trip(request(budget={"amount": amount, "scope": "total"}))
        assert result["plan"]["totals"]["floor_paise"] > amount * 100
        assert result["feasibility"]["state"] in ("over_budget", "not_feasible")


# ---------------------------------------------------------------- budget scope


def test_per_person_budget_is_multiplied_before_any_comparison():
    per_person = plan_trip(request(budget={"amount": 2500, "scope": "per_person"}))
    total = plan_trip(request(budget={"amount": 5000, "scope": "total"}))
    assert per_person["plan"]["budget"]["total_paise"] == total["plan"]["budget"]["total_paise"] == 500_000
    assert per_person["plan"]["totals"] == total["plan"]["totals"]
    assert per_person["plan"]["budget"]["scope"] == "per_person"


def test_a_per_person_budget_for_one_traveller_is_not_a_group_budget():
    one = plan_trip(request(travellers=1, budget={"amount": 5000, "scope": "per_person"}))
    two = plan_trip(request(travellers=2, budget={"amount": 5000, "scope": "per_person"}))
    assert one["plan"]["budget"]["total_paise"] == 500_000
    assert two["plan"]["budget"]["total_paise"] == 1_000_000
    assert two["plan"]["totals"]["floor_paise"] > one["plan"]["totals"]["floor_paise"]


# ---------------------------------------------------------------- four states


def test_all_four_states_are_reachable_from_the_numbers():
    assert plan_trip(request(budget={"amount": 5000, "scope": "total"}))["feasibility"]["state"] == "not_feasible"
    assert plan_trip(request(budget={"amount": 20000, "scope": "total"}))["feasibility"]["state"] == "tight"
    assert plan_trip(request(budget={"amount": 30000, "scope": "total"}))["feasibility"]["state"] == "within_budget"
    over = plan_trip(request(destination="mysore", budget={"amount": 5000, "scope": "total"}))
    assert over["feasibility"]["state"] == "over_budget"


def test_classify_uses_the_documented_boundaries():
    assert classify(2000, 1500, 1800, 900) == "within_budget"
    assert classify(1600, 1500, 1800, 900) == "tight"
    assert classify(1200, 1500, 1800, 900) == "over_budget"
    assert classify(800, 1500, 1800, 900) == "not_feasible"


def test_state_never_improves_as_the_budget_falls():
    order = {"within_budget": 0, "tight": 1, "over_budget": 2, "not_feasible": 3}
    previous = 0
    for amount in (40000, 30000, 20000, 15000, 10000, 5000, 1000):
        state = plan_trip(request(budget={"amount": amount, "scope": "total"}))["feasibility"]["state"]
        assert order[state] >= previous
        previous = order[state]


def test_over_budget_offers_documented_adjustments_with_savings():
    result = plan_trip(request(destination="mysore", budget={"amount": 5000, "scope": "total"}))
    assert result["adjustments"]
    for idea in result["adjustments"]:
        assert idea["saves_paise"] > 0
        assert isinstance(idea["covers_deficit"], bool)


# ---------------------------------------------------------------- provenance


def test_every_cost_line_carries_amount_basis_source_status_and_date():
    plan = plan_trip(request())["plan"]
    allowed = {"official_published", "third_party_listed", "indicative"}
    assert plan["lines"]
    for line in plan["lines"]:
        assert isinstance(line["amount_low_paise"], int) and isinstance(line["amount_high_paise"], int)
        assert line["amount_high_paise"] >= line["amount_low_paise"]
        assert line["currency"] == "INR"
        assert line["basis"].strip()
        assert line["status"] in allowed
        assert line["source"]["url"].startswith("https://")
        date.fromisoformat(line["source"]["retrieved_at"])  # a real, dated read


def test_estimates_are_never_labelled_as_confirmed():
    plan = plan_trip(request())["plan"]
    statuses = {line["status"] for line in plan["lines"]}
    assert "confirmed" not in statuses
    assert all("confirm" not in line["basis"].lower() for line in plan["lines"])


def test_cost_sources_lists_each_public_page_once():
    sources = cost_sources()
    urls = [source["url"] for source in sources]
    assert len(urls) == len(set(urls))
    assert all(url.startswith("https://") for url in urls)
    assert len(sources) == 22


# ---------------------------------------------------------------- arithmetic


def test_money_is_integer_paise_and_contingency_is_exactly_ten_percent():
    plan = plan_trip(request())["plan"]
    totals = plan["totals"]
    assert isinstance(totals["floor_paise"], int)
    assert totals["contingency_low_paise"] == totals["subtotal_low_paise"] * 10 // 100
    assert totals["floor_paise"] == totals["subtotal_low_paise"] + totals["contingency_low_paise"]
    assert totals["floor_paise"] == sum(line["amount_low_paise"] for line in plan["lines"]) + totals["contingency_low_paise"]


def test_rooms_round_up_for_an_odd_party():
    plan = plan_trip(request(travellers=3))["plan"]
    assert plan["rooms"] == 2
    stay = next(line for line in plan["lines"] if line["category"] == "accommodation")
    assert stay["amount_low_paise"] == 50_000 * 2 * 2  # cheapest room x rooms x nights


def test_three_travellers_cost_more_than_two_for_the_same_trip():
    two = plan_trip(request(travellers=2))["plan"]["totals"]["floor_paise"]
    three = plan_trip(request(travellers=3))["plan"]["totals"]["floor_paise"]
    assert three > two


def test_the_cheapest_transport_option_is_the_one_used_in_the_plan():
    plan = plan_trip(request())["plan"]
    assert plan["transport"]["cheapest_option_id"] == "manali-train-bus"
    chosen = next(option for option in plan["transport"]["options"] if option["id"] == "manali-train-bus")
    assert all(
        chosen["per_person_one_way_low_paise"] <= option["per_person_one_way_low_paise"]
        for option in plan["transport"]["options"]
    )


def test_plan_is_deterministic():
    first = json.dumps(plan_trip(request()), sort_keys=True)
    second = json.dumps(plan_trip(request()), sort_keys=True)
    assert first == second


# ---------------------------------------------------------------- alternatives


def test_alternatives_exclude_the_named_destination_and_stay_within_budget_when_they_claim_to():
    result = plan_trip(request())
    ids = [row["id"] for row in result["alternatives"]]
    assert "manali" not in ids
    budget = result["plan"]["budget"]["total_paise"]
    for row in result["alternatives"]:
        assert row["state"] in ("within_budget", "tight", "over_budget", "not_feasible")
        if row["max_nights_that_fit"]:
            stay_nights = row["max_nights_that_fit"]
            cheaper = engine._totals(
                trip_lines(destinations()[row["id"]], 2, stay_nights + 1, stay_nights)
            )
            assert cheaper["floor_paise"] <= budget
        else:
            assert row["floor_paise"] > budget


def test_destination_with_missing_data_is_refused_rather_than_estimated():
    result = plan_trip(request(destination="coorg"))
    assert result["status"] == "incomplete_data"
    assert result["plan"] is None
    assert "food" in result["missing_data"]
    assert "no food" in result["message"]


def test_budget_only_request_ranks_destinations():
    result = plan_trip(request(destination=None))
    assert result["plan"] is None
    assert result["alternatives"]
    assert result["feasibility"]["state"] == "not_estimated"


# ---------------------------------------------------------------- refusals


@pytest.mark.parametrize(
    "payload",
    [
        {"origin": "atlantis", "budget": {"amount": 5000, "scope": "total"}},
        {"origin": "bengaluru", "budget": {"amount": 0, "scope": "total"}},
        {"origin": "bengaluru", "budget": {"amount": 5000, "scope": "group"}},
        {"origin": "bengaluru", "budget": {"amount": 5000, "scope": "total"}, "days": 1},
        {"origin": "bengaluru", "budget": {"amount": 5000, "scope": "total"}, "days": 30},
        {"origin": "bengaluru", "budget": {"amount": 5000, "scope": "total"}, "travellers": 13},
        {"origin": "bengaluru", "budget": {"amount": 5000, "scope": "total"}, "currency": "USD"},
        {"origin": "bengaluru", "destination": "shangri-la", "budget": {"amount": 5000, "scope": "total"}},
    ],
)
def test_invalid_requests_are_refused_with_a_reason(payload):
    with pytest.raises(BudgetError):
        plan_trip(payload)


def test_the_engine_has_no_model_client_network_or_clock():
    source = Path(engine.__file__).read_text(encoding="utf-8")
    for forbidden in ("import requests", "httpx", "openai", "google.generativeai", "import random", "datetime.now", "time.time"):
        assert forbidden not in source


def test_dataset_records_all_declare_a_status_and_a_source():
    data = load_costs()
    for name, destination in data["destinations"].items():
        for record in list(destination["transport"]) + list(destination["stays"]) + list(destination["sightseeing"]):
            assert record["status"] in {"official_published", "third_party_listed", "indicative", "not_published"}, name
            assert record["source"]["url"].startswith("https://"), name
        for key in ("food_per_person_day", "local_transport_per_person_day"):
            record = destination.get(key)
            if record is not None:
                assert record["source"]["url"].startswith("https://"), name


def test_every_line_shows_the_published_figure_verbatim_beside_the_modelled_range():
    plan = plan_trip(request())["plan"]
    for line in plan["lines"]:
        assert line["published"], line["category"]
        for item in line["published"]:
            assert item["text"].strip(), line["category"]
            assert item["source_url"].startswith("https://")
            assert item["retrieved_at"]
    transport = next(line for line in plan["lines"] if line["category"] == "transport")
    assert [item["text"] for item in transport["published"]] == ["Rs 950 to 1,050", "Rs 700 to 1,500"]
    assert transport["amount_low_paise"] == 660_000  # the modelled figure is separate from the published one


def test_a_published_figure_is_never_rewritten_into_the_modelled_amount():
    plan = plan_trip(request())["plan"]
    for line in plan["lines"]:
        for item in line["published"]:
            assert "₹" not in item["text"], (line["category"], item["text"])
