"""A country estimate is an Indian documented figure times a published index."""

import pytest

from app.budget import estimate


def test_a_city_with_no_record_gets_a_labelled_country_estimate():
    result = estimate.estimate('Lisbon', travellers=2, days=3)
    assert result['status'] == 'ok'
    assert result['tier'] == 2
    assert result['tier_label'] == 'Country estimate'
    assert result['country_index'] > 0
    assert 'not a city fare' in result['label']
    assert len(result['lines']) == 4
    for line in result['lines']:
        assert line['status'] == 'country_estimate'
        assert line['evidence_tier'] == 2
        assert 'country index' in line['basis']
        assert line['amount_low_paise'] <= line['amount_high_paise']


def test_international_transport_is_excluded_rather_than_guessed():
    result = estimate.estimate('Lisbon')
    assert 'international_transport' in result['excluded']
    assert 'not estimated' in result['excluded']['international_transport']


def test_the_estimate_cites_the_index_and_its_method():
    result = estimate.estimate('Lisbon')
    source = result['index_source']
    assert 'PPP conversion factor' in source['indicators']['PA.NUS.PPP']
    assert 'not a city fare' in source['method']
    assert source['retrieved_at']


def test_the_indian_reference_is_the_same_documented_data_the_engine_uses():
    result = estimate.estimate('Lisbon')
    reference = result['india_reference']
    assert reference['from_destinations']
    assert reference['categories']['food']['low'] > 0
    assert reference['stay_per_room_night']['low'] > 0


def test_a_priced_destination_is_sent_to_the_india_engine_not_estimated():
    result = estimate.estimate('Manali')
    assert result['status'] == 'not_a_country_estimate'
    assert result['tier'] == 1
    assert 'India engine' in result['message']


def test_an_unknown_place_is_named():
    assert estimate.estimate('Nowhereville')['status'] == 'unknown_city'


def test_the_estimate_scales_with_travellers_and_days():
    short = estimate.estimate('Lisbon', travellers=2, days=3)
    long = estimate.estimate('Lisbon', travellers=4, days=6)
    food_short = next(line for line in short['lines'] if line['category'] == 'food')
    food_long = next(line for line in long['lines'] if line['category'] == 'food')
    # Twice the people and twice the days is four times the food, up to rounding.
    assert food_long['amount_low_paise'] == pytest.approx(food_short['amount_low_paise'] * 4, rel=0.001)
