# Budget engine

The budget engine is the spine of StaySense. It answers one question with
arithmetic rather than prose: **can this person actually afford this trip, and if
not, how far off are they?**

Code: `backend/app/budget/engine.py` (engine version 1.0.0).
Data: `backend/data/budget/india-trip-costs.json`.
Public routes: `POST /api/v1/travel/plan/budget`, `GET /api/v1/travel/plan/destinations`,
`GET /api/v1/travel/plan/sources`, served by the existing Vercel function `api/index.py`.

## What it refuses to do

* No language model performs or checks a calculation. The engine imports no model
  client, no HTTP library and no clock, and a test fails if any of them appear.
* No figure is presented as a live fare, a live room rate or availability. Every
  line carries a status: `official_published` (a government or operator tariff),
  `third_party_listed` (a dated public page quoting a price) or `indicative`
  (computed from a record named in its basis).
* Nothing is estimated for a destination with a missing record. Madikeri currently
  has no food or local transport record, so it is refused with that gap named.
* Money is integer paise. There is no floating point in the engine.

## Cost lines

Each plan line carries an amount range, a currency, a basis sentence, a status, a
publisher, a source URL and the date that source was read.

| Line | Calculation |
| --- | --- |
| Transport | cheapest documented option: per-person one-way low and high x travellers x 2 journeys |
| Accommodation | cheapest documented room x rooms x nights, two travellers to a room |
| Food | per person per day x travellers x days |
| Local transport | per person per day x travellers x days |
| Sightseeing | each documented entry fee x travellers |
| Contingency | 10 per cent of the subtotal, added to both the floor and the expected total |

Three totals come out of those lines:

* **floor** — every line at its documented low, plus contingency. The cheapest plan
  the dataset can defend.
* **expected** — every line at its documented high, plus contingency. What the same
  plan costs if the upper end of each range lands.
* **bare** — the smallest trip the dataset can price: two days, one night, no paid
  sightseeing, everything else at the low end.

## The four states

Classification is a pure function of the budget and those three totals, in this
order:

1. **Within budget** — the budget covers the expected total.
2. **Tight budget** — the budget covers the floor but not the expected total.
3. **Over budget, possible with adjustments** — the budget covers the bare plan, so
   a shorter or plainer version of this trip fits.
4. **Not feasible** — the budget does not even cover the bare plan.

A trip is never upgraded to a better state to make a destination look attractive.
`classify()` is tested directly against its boundaries.

Separately from money, the response reports travel time: each transport option's
round-trip hours against the hours a trip of that length leaves
(`(days - 1) x 24`). A three-day trip to Manali cannot be done by the cheapest
train-and-bus route, which takes 114 hours of travel, and the response says so
while showing that the flight fits the window.

## Dataset

| Destination | Transport | Stay | Food | Local transport | Sightseeing |
| --- | --- | --- | --- | --- | --- |
| Manali | train+bus, flight+bus | budget guesthouse | yes | yes | Hadimba (free), Rohtang permit |
| Mysuru | train | KSTDC tariff, simple room | yes | yes | Mysuru Palace ticket |
| Hampi | Hampi Express | guesthouse | derived | derived | ASI ticket |
| Madikeri | KSRTC bus | homestay | missing | missing | missing |

Nine public pages back the dataset, all read on 2026-12-15 and listed in
`GET /api/v1/travel/plan/sources`. Two figures are derived rather than quoted and
say so in their basis: Hampi's food and local transport, computed from the listed
shoestring day cost.

### Adding a destination

Add a record with the same keys, give every entry a `status`, a `basis` and a
`source` with a `publisher`, a `url` and a `retrieved_at` date, and the existing
tests will hold it to the same rules. A record missing food or local transport is
served as incomplete rather than estimated.

## Scenario A, measured

`POST /api/v1/travel/plan/budget` with Bengaluru to Manali, Rs 5,000 total, two
travellers, three days, against the production deployment on 15 December 2026:

```
state            not feasible
floor            Rs 17,490
expected         Rs 26,950
deficit vs floor  Rs 12,490
per person        Rs 8,745
travel           cheapest 114 h return against a 48 h window
alternatives     Hampi Rs 5,511 (fits at 1 night), Mysuru Rs 7,755 (fits at 1 night)
```


## Photographs, the map and the provider adapters

**Photographs.** Sixteen images, all from Wikimedia Commons under CC BY, CC BY-SA or
CC0, downloaded, resized to 480 and 960 wide, centre-cropped and stored in
`frontend/public/places/`. `backend/data/budget/imagery.json` holds the author, the
licence name, the licence URL and the Commons file page for each one, and the
loader refuses an entry missing any of them. The page shows a credit line under
every photograph, and the API repeats the same credit in `images` and `licences`.

| Key | Subject | Author | Licence |
| --- | --- | --- | --- |
| coorg-hero | Coorg, Karnataka | Reshmamohamed | CC0 |
| dish-coorg | Pandi curry, the Kodava pork dish of Coorg | Rupak76 | CC BY-SA 4.0 |
| dish-hampi | A Kannada oota served on a banana leaf | Bhachitrak | CC BY-SA 4.0 |
| dish-manali | Siddu, a steamed Himachali bread, served with ghee | Jagriti Zinta | CC BY-SA 4.0 |
| dish-mysore | Masala dosa with chutney on a banana leaf | ideowl | CC BY 2.0 |
| hampi-hero | Hampi, Karnataka | Ingo Mehling | CC BY-SA 4.0 |
| hampi-vittala | Vittala Temple, Hampi | Ingo Mehling | CC BY-SA 4.0 |
| manali-hadimba | Hadimba Devi Temple, Manali | Itsarti | CC BY-SA 4.0 |
| manali-hero | Manali, Himachal Pradesh | Ganesh Mohan T | CC BY-SA 4.0 |
| manali-rohtang | Rohtang Pass road | Yann Forget | CC BY-SA 3.0 |
| mode-bus | A state-run coach on a mountain road | Gannu03 | CC BY-SA 4.0 |
| mode-flight | A narrow-body airliner | Md Shaifuzzaman | CC BY-SA 4.0 |
| mode-train | A train on the approach to a junction | Ravi Dwivedi | CC BY-SA 4.0 |
| mysuru-palace | Mysuru Palace, Karnataka | Rubina Vincy | CC BY-SA 4.0 |
| mysuru-palace-card | Mysuru Palace, Karnataka | Rubina Vincy | CC BY-SA 4.0 |
| stay-budget | A simple budget room, of the kind the nightly rate pays for | McKay Savage from London, UK | CC BY 2.0 |


Every image that stands in for something the product cannot verify carries a label
rendered next to it, not in a footnote:

| Where | Image | Label shown beside it |
| --- | --- | --- |
| Transport option | a train, a coach or an airliner | "Illustrative of the mode, not this service" |
| Food line | the destination's regional dish | "Illustrative of the dish, not a restaurant plate" |
| Stay card | a typical budget room | "Illustrative of the category, not this property" |
| Stay card | the destination area | "Area photograph, not the property" |
| Destination hero, attraction line, alternative card | the place itself | no caveat label; the subject is the place |

Transport keeps its mode icons as a secondary mark. A food line still names the
missing provider key, because restaurant names, menus and prices need one.

**The map.** Leaflet with OpenStreetMap tiles and their attribution. Coordinates
come from Wikidata and every pin names its Q-id in the page and in the API.
Categories with real coordinates (area, attraction) get filter checkboxes;
categories without them (stay, food) are named as unavailable rather than filled
with invented pins. Tile failure shows a message and keeps the coordinate list
usable.

**Provider adapters, switched off.** `backend/app/providers/places.py` reads
`GOOGLE_PLACES_API_KEY` and, when it is absent, reports `provider_not_configured`
with the fields it would return (photo references, opening hours, rating and
review count). With a key it calls the Places API (New) text search and tags every
result with the provider as its source; that network path has not been exercised
against a live key, because there is no key for this deployment.
`backend/app/providers/stays.py` reports `no_provider_partnership` until an
approved accommodation agreement exists. Both statuses are published at
`GET /api/v1/travel/plan/providers` and inside every plan response.

The rendering rule is enforced twice: the imagery loader will not produce an image
record without a complete credit, and the page renders a provider-supplied image
only from an adapter that has a key.

## Request and response

```json
POST /api/v1/travel/plan/budget
{"origin":"bengaluru","destination":"manali",
 "budget":{"amount":5000,"scope":"total"},
 "travellers":2,"days":3}
```

`scope` is `total` or `per_person`; a per-person budget is multiplied by the party
before any comparison. `destination` may be `null`, which returns the same budget
applied to every destination the dataset can price.

The response carries `plan.lines`, `plan.totals`, `plan.per_person`,
`plan.budget` (remaining and both deficits), `plan.feasibility`,
`plan.transport.options`, `plan.duration`, `adjustments`, `alternatives` and the
`sources` the plan actually used. `status` is `ok`, or `incomplete_data` with a
`missing_data` list when the named destination cannot be priced.

## Tests

```bash
python -m pytest backend/tests/test_budget_engine.py backend/tests/test_budget_api.py -q
cd frontend && npx playwright test tests/budget.spec.js
```

37 backend tests cover the four states, the boundaries between them, group versus
per-person budgets, rooms for odd parties, exact integer arithmetic, contingency,
determinism, provenance on every line, alternatives staying inside the budget they
claim, the incomplete-data refusal, input refusals, and the absence of a model
client, network library or clock in the engine. Five browser tests cover Scenario A
at 390px and 1440px, the per-person case, the no-destination case and the
incomplete-data case, and run against production as well as locally.

## Not built yet

Live fares and availability, bookings, currencies other than INR, accounts and
saved trips, food and attraction discovery, the day-by-day itinerary, the map, and
the conversational intent layer. The engine's contract is designed so the
conversational layer calls it rather than replaces it.
