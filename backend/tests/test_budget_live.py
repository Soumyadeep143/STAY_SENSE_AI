"""Tier 3: a live price supersedes a published figure, and the swap is auditable."""

import pytest

from app.budget import engine, estimate, live
from app.providers import live_prices


@pytest.fixture(autouse=True)
def clean_feed():
    live_prices.reset()
    yield
    live_prices.reset()


def fake_feed(city, category):
    if category != 'food':
        return None
    return {
        'amount_low_paise': 900_000,
        'amount_high_paise': 1_100_000,
        'provider': 'test_feed',
        'retrieved_at': '2026-12-15T22:00:00+05:30',
    }


def test_without_a_feed_nothing_is_superseded_and_the_reason_is_given():
    result = live.merge_plan(estimate.estimate('Lisbon'), 'Lisbon')
    assert result['live']['status'] == 'unavailable'
    assert result['live']['code'] == 'no_provider_agreement'
    assert result['live']['applied'] is False
    assert 'dated public listing' in result['live']['note']
    assert all(line['status'] == 'country_estimate' for line in result['lines'])


def test_a_live_price_replaces_the_published_figure_and_is_marked_live():
    live_prices.configure(fake_feed)
    result = live.merge_plan(estimate.estimate('Lisbon'), 'Lisbon')
    food = next(line for line in result['lines'] if line['category'] == 'food')
    assert food['status'] == 'live'
    assert food['evidence_tier'] == 3
    assert food['amount_low_paise'] == 900_000
    assert food['provider'] == 'test_feed'
    assert food['retrieved_at'].startswith('2026-12-15')
    assert result['live']['applied'] is True
    assert result['live']['categories'] == ['food']
    assert 3 in result['tiers_used']


def test_the_replaced_figure_is_kept_for_audit():
    live_prices.configure(fake_feed)
    result = live.merge_plan(estimate.estimate('Lisbon'), 'Lisbon')
    food = next(line for line in result['lines'] if line['category'] == 'food')
    superseded = food['superseded']
    assert superseded['status'] == 'country_estimate'
    assert superseded['evidence_tier'] == 2
    assert superseded['amount_low_paise'] > 0
    assert superseded['amount_low_paise'] != food['amount_low_paise']


def test_other_lines_keep_their_published_tier():
    live_prices.configure(fake_feed)
    result = live.merge_plan(estimate.estimate('Lisbon'), 'Lisbon')
    others = [line for line in result['lines'] if line['category'] != 'food']
    assert others and all(line['status'] == 'country_estimate' for line in others)
    assert all(line['evidence_tier'] == 2 for line in others)


def test_a_nonsense_quote_is_ignored_rather_than_applied():
    live_prices.configure(lambda city, category: {'amount_low_paise': 500, 'amount_high_paise': 100})
    result = live.merge_plan(estimate.estimate('Lisbon'), 'Lisbon')
    assert result['live']['applied'] is False
    assert all(line['status'] == 'country_estimate' for line in result['lines'])


def test_the_india_plan_can_also_be_superseded():
    plan = engine.plan_trip({
        'origin': 'bengaluru', 'destination': 'manali',
        'budget': {'amount': 5000, 'scope': 'total'}, 'travellers': 2, 'days': 3, 'currency': 'INR',
    })['plan']
    live_prices.configure(lambda city, category: {
        'amount_low_paise': 700_000, 'amount_high_paise': 800_000,
        'provider': 'test_feed', 'retrieved_at': '2026-12-15T22:00:00+05:30',
    } if category == 'accommodation' else None)
    merged = live.merge_plan(plan, 'Manali')
    accommodation = next(line for line in merged['lines'] if line['category'] == 'accommodation')
    assert accommodation['status'] == 'live'
    assert accommodation['evidence_tier'] == 3
    assert merged['live']['applied'] is True
