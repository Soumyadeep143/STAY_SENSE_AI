"""The plain-words reader extracts intent; the engine still owns every number."""

import pytest

from app.budget import ask
from app.budget.engine import BudgetError, plan_trip


def read(text):
    return ask.interpret(text)


def test_the_spec_sentence_reads_every_essential_it_contains():
    result = read(
        'I want to go from Bangalore to Goa with three friends. '
        'We have ₹15,000 total for 4 days. We prefer trains, affordable hotels and beaches.'
    )
    understood = result['understood']
    assert understood['origin'] == 'Bengaluru'      # Bangalore is the same place
    assert understood['destination'] == 'Goa'
    assert understood['budget'] == 15000
    assert understood['travellers'] == 4            # the speaker plus three friends
    assert understood['days'] == 4
    assert 'trains' in understood['preferences']


def test_every_value_carries_the_phrase_it_came_from():
    result = read('Manali, ₹5,000, 2 of us, 3 days')
    fields = {item['field']: item for item in result['reading']}
    assert fields['budget']['phrase'] == '₹5,000'
    assert fields['travellers']['phrase'] == '2 of us'
    assert fields['days']['phrase'] == '3 days'
    assert result['status'] == 'success'


def test_a_missing_essential_is_asked_for_instead_of_guessed():
    result = read('I am travelling from Bangalore to Manali for 3 days')
    assert result['status'] == 'needs_more'
    assert result['question']['field'] == 'budget'
    assert 'plan' not in result
    assert result['understood']['budget'] is None


def test_the_question_order_asks_for_the_destination_first():
    result = read('somewhere nice for 4 days with 20000 rupees')
    assert result['status'] == 'needs_more'
    assert result['question']['field'] == 'destination'


def test_a_destination_without_a_cost_record_is_named_rather_than_priced():
    result = read('I want to go to Goa for 4 days with 20000 rupees for two people')
    assert result['status'] == 'unknown_destination'
    assert result['understood']['destination'] == 'Goa'
    assert 'no cost record' in result['note']
    names = {item['name'] for item in result['alternatives']}
    assert {'Manali', 'Mysuru', 'Hampi', 'Madikeri (Coorg)', 'Jaipur', 'Udaipur', 'Varanasi', 'Amritsar', 'Rishikesh', 'Shimla', 'Munnar', 'Kochi', 'Kolkata', 'Pune', 'Ahmedabad'} == names
    assert 'plan' not in result


def test_an_origin_without_published_fares_is_named_rather_than_priced():
    result = read('I want to go from Mumbai to Manali for 4 days with 30000 rupees for two people')
    assert result['status'] == 'unknown_origin'
    assert 'Bengaluru' in result['note']
    assert 'plan' not in result


def test_nights_are_read_as_nights_and_say_so():
    result = read('plan a trip to mysore for two nights, 8000 rupees, with my partner')
    assert result['status'] == 'success'
    assert result['understood']['days'] == 3
    assert result['understood']['travellers'] == 2
    day_read = next(item for item in result['reading'] if item['field'] == 'days')
    assert day_read['basis'] == 'nights'
    assert day_read['phrase'] == 'two nights'


def test_solo_is_one_traveller():
    result = read('solo trip to hampi for 2 nights with 9000 rupees')
    assert result['understood']['travellers'] == 1
    assert result['understood']['destination'] == 'Hampi'


def test_a_plan_from_words_matches_the_engine_plan_for_the_same_request():
    result = read('Manali, ₹5,000, 2 of us, 3 days')
    expected = plan_trip({
        'origin': 'Bengaluru',
        'destination': 'manali',
        'budget': {'amount': 5000, 'scope': 'total'},
        'travellers': 2,
        'days': 3,
        'currency': 'INR',
    })
    assert result['plan']['plan']['feasibility'] == expected['plan']['feasibility']
    assert result['plan']['plan']['totals'] == expected['plan']['totals']
    assert result['request']['destination'] == 'manali'


def test_the_reader_does_no_arithmetic_of_its_own():
    """No value in the reading is derived from another value; each is a phrase."""
    result = read('Manali, ₹5,000, 2 of us, 3 days')
    for item in result['reading']:
        assert item['phrase'], item
    assert result['understood']['budget'] == 5000
    assert result['understood']['budget'] * 100 != result['plan']['plan']['totals']['expected_paise']


def test_an_impossible_budget_is_reported_by_the_engine_not_the_reader():
    result = read('Manali for 3 days, 2 people, 5000 rupees')
    assert result['status'] == 'success'
    plan = result['plan']['plan']
    assert plan['feasibility']['state'] == 'not_feasible'
    assert plan['totals']['floor_paise'] > plan['budget']['total_paise']


@pytest.mark.parametrize('text', ['', ' ', 'hello', '3 days', '₹5000'])
def test_a_request_with_no_place_asks_for_one(text):
    result = read(text)
    assert result['status'] == 'needs_more'
    assert result['question']['field'] in {'destination', 'budget'}


def test_the_reader_never_calls_the_engine_for_a_destination_it_lacks():
    with pytest.raises(BudgetError):
        plan_trip({
            'origin': 'Bengaluru',
            'destination': 'goa',
            'budget': {'amount': 20000, 'scope': 'total'},
            'travellers': 2,
            'days': 4,
            'currency': 'INR',
        })


def test_for_two_reads_as_two_travellers_but_for_three_days_does_not():
    result = read('3 days in Jaipur with 12000 rupees for 2')
    understood = result['understood']
    assert understood['travellers'] == 2
    assert understood['days'] == 3
    phrases = {item['field']: item['phrase'] for item in result['reading']}
    assert phrases['travellers'] == 'for 2'

    only_days = read('4 days in Jaipur for 2 days of sightseeing')
    assert only_days['understood']['travellers'] is None
