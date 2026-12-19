"""The world catalogue, and the evidence tier behind every row it returns."""

from app.budget import catalog


def test_the_catalogue_carries_its_source_and_licence():
    source = catalog.catalogue()['source']
    assert source['name'] == 'GeoNames cities15000'
    assert source['licence'] == 'CC BY 4.0'
    assert source['licence_url'].startswith('https://')
    assert source['retrieved_at']


def test_the_country_price_index_carries_its_method():
    source = catalog.price_levels()['source']
    assert 'PPP conversion factor' in source['indicators']['PA.NUS.PPP']
    assert 'price_level = PPP' in source['method']
    assert 'not a city fare' in source['method']
    assert source['retrieved_at']


def test_a_destination_with_its_own_cost_record_is_tier_one():
    for name in ('Manali', 'Mysuru', 'Hampi', 'Madikeri (Coorg)'):
        city = catalog.get(name)
        assert city is not None, name
        assert city['evidence_tier'] == 1
        assert city['evidence_note'].startswith('Dated cost record')
    # Madikeri has a cost record but no food, local transport or sightseeing entry,
    # so it stays tier one and is refused a starting price rather than estimated.
    madikeri = catalog.get('Madikeri (Coorg)')
    assert madikeri['starting_price']['priced'] is False
    assert 'food' in madikeri['starting_price']['reason']
    assert catalog.get('Manali')['starting_price']['priced'] is True


def test_a_foreign_city_is_a_country_estimate_and_says_so():
    city = catalog.get('Lisbon')
    assert city['evidence_tier'] == 2
    assert city['evidence_label'] == 'Country estimate'
    assert city['country_price_index'] > 0
    assert 'not a city fare' in city['evidence_note']
    assert 'starting_price' not in city


def test_a_city_with_no_index_is_tier_three_and_names_the_gap():
    uncovered = [city for city in catalog._indexed() if catalog.tier_for(city) == 3]
    assert uncovered, 'expected at least one place with no country index'
    record = catalog._with_tier(uncovered[0])
    assert record['evidence_tier'] == 3
    assert 'provider' in record['evidence_note'].lower()


def test_search_finds_by_city_and_by_country_biggest_first():
    names = [city['name'] for city in catalog.search('nepal', limit=3)]
    assert 'Kathmandu' in names
    assert catalog.search('') == []


def test_coverage_reports_the_numbers_the_product_promises():
    coverage = catalog.coverage()
    assert coverage['searchable_destinations'] == coverage['tier_one_cities'] + coverage['tier_two_cities'] + coverage['tier_three_cities']
    # Fifteen destinations carry their own dated cost record; a same-named city abroad does not.
    assert coverage['tier_one_cities'] == 15
    assert coverage['countries_with_a_price_index'] >= 150
    assert len(coverage['non_indian_sample']) == 20
    for city in coverage['non_indian_sample']:
        assert city['tier'] in (1, 2, 3)


def test_no_tier_two_row_claims_a_city_fare():
    for city in catalog.search('tokyo', limit=1) + catalog.search('paris', limit=1):
        assert city['evidence_tier'] in (2, 3)
        assert 'not a city fare' in city['evidence_note'] or 'provider' in city['evidence_note'].lower()


def test_a_fragment_does_not_outrank_the_place_a_traveller_typed():
    # "goa" used to return Yenagoa in Nigeria first, because the name contains it.
    names = [city['name'] for city in catalog.search('goa', limit=5)]
    assert 'Yenagoa' not in names and 'Sete Lagoas' not in names

    # A whole name still comes first, and a word inside a name ranks above a fragment.
    assert catalog.search('delhi', limit=3)[0]['name'] in ('Delhi', 'New Delhi')
    assert catalog.search('jaipur', limit=1)[0]['name'] == 'Jaipur'


def test_an_indian_city_without_a_record_is_named_unpriced_rather_than_scaled_by_its_own_country():
    row = catalog.get('Ooty')
    assert row is not None
    assert row['evidence_label'] == 'Not priced yet'
    assert 'cannot stand in for a city inside the same country' in row['evidence_note']
    assert 'country_price_index' not in row


def test_a_same_named_city_abroad_never_inherits_an_indian_record():
    """GeoNames carries a Kochi in Japan as well as the one in Kerala."""
    rows = [city for city in catalog.search('kochi', limit=10)]
    assert rows, 'Kochi is searchable'
    for row in rows:
        if row['country_code'] != 'IN':
            assert row['evidence_tier'] != 1, row
            assert not row.get('starting_price', {}).get('priced'), row
    indian = [row for row in rows if row['country_code'] == 'IN']
    assert indian and indian[0]['evidence_tier'] == 1
