# Itinerary planner data, December 14, 2026 IST

The real-place planner supports Paris and New York City first. The prior example hotel catalogue and browser-local itinerary route continue to work, clearly separated; example records never populate a real-place plan. There are no hotel price quotes, opening-hour, room-availability, fare, booking or personal safety claims.

| 3 km center sample | Hotels with reusable photo / total | Restaurants | Attractions/museums |
| --- | ---: | ---: | ---: |
| Paris | 75/418 | 79/108 | 50/61 |
| New York City | 144/262 | 88/246 | 20/29 |
| Singapore | 29/282 | 3/65 | 5/12 |
| Bengaluru | 2/131 | 2/2 | 3/4 |
| Nairobi | 3/7 | 0/0 | 1/1 |
| St Andrews | 12/13 | 0/0 | 5/7 |
| Kyoto (extra check) | 33/170 | 0/2 | 3/4 |

Scope: named geocoded entities with an English label and direct Wikidata type hotel, restaurant, tourist attraction or museum. This is not a business registry. The query ran on the public Wikidata SPARQL service. Commons metadata requests checked 577 files for source, author and reusable licence; 566 met the minimum metadata screen. The planner lists a selected set separately from these historical coverage totals. Data record revisions are retained in `frontend/public/planner/cities.json`; each downloaded image has its own file URL, author, terms and resizing disclosure on its card. Text-only records never receive a replacement photo.

- Core: [Wikidata CC0 data](https://www.wikidata.org/wiki/Wikidata:Data_access/en), [Commons reuse rules](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia), [API request policies](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits). Build-time snapshot; no runtime polling. Refresh with `python frontend/scripts/refresh_planner_places.py` and re-review row identities, photos and permission metadata before committing. Coverage counts are historical measured inputs and require a new measurement to update.
- Not used to seed: OpenTripMap free plan is non-commercial and required a key (test received 401); TravelMindsAI requires a key, free quota is a trial (production probe 502); TableJourney anonymous query returned Kyoto food rows but reuse terms restrict bulk copying. OpenStreetMap is ODbL, but tested Overpass endpoints timed out or returned capacity/database errors. It is not used as planner infrastructure. OSM coordinate/directions links are outgoing user actions; no live routing assurance.
- Budget basis: if not overridden, lodging reserves 55% of total USD budget across all nights and estimated rooms (assumes 2 people per room; no hotel occupancy verified). Remaining cents split 55% food, 20% local travel, 15% admissions and the balance buffer. These are intentionally simple spending envelopes, not claims about actual local costs or adequacy. User-supplied estimates are never labeled property rates.
- Destination choice: the planner's destination control lists only Paris and New York City, the two places with enough measured records to plan, and there is no free-text destination entry, so no unsupported city can be selected. Adding a city requires the same measurement and licence review first.
- Lodging comparison: the planner can list the lodging references it can select for the chosen city with the straight-line distance from the coverage center. The source has no room prices, amenities or cancellation terms, so those fields read `Not checked` or `Not sourced` rather than being inferred, and choosing a reference only sets the itinerary's lodging allowance. Coverage totals and selectable counts are stated separately so the larger source numbers are not read as planner inventory.
- Sharing: user creates a fragment-only link with selected city, dates, party size, budget, hotel reference and ordered curated place IDs. No network upload or stored history. Anyone with the link can view that snapshot; no indexable server data. Saving uses browser storage; export produces a JSON file on the device.
