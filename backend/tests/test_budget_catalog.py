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
    assert coverage['tier_one_cities'] == 10
    assert coverage['countries_with_a_price_index'] >= 150
    assert len(coverage['non_indian_sample']) == 20
    for city in coverage['non_indian_sample']:
        assert city['tier'] in (1, 2, 3)


def test_no_tier_two_row_claims_a_city_fare():
    for city in catalog.search('tokyo', limit=1) + catalog.search('paris', limit=1):
        assert city['evidence_tier'] in (2, 3)
        assert 'not a city fare' in city['evidence_note'] or 'provider' in city['evidence_note'].lower()
