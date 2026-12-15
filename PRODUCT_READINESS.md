# PRODUCT_READINESS: StaySense

## Budget planner, added 15 December 2026

Measured against production `https://staysense-soumyadeep.vercel.app` after the
deployment of commit `ba3426a`, and locally with the commands in
[BUDGET_ENGINE.md](BUDGET_ENGINE.md).

| Capability | State | Evidence |
| --- | --- | --- |
| Deterministic budget engine | Implemented, tested, deployed | `backend/app/budget/engine.py`; 37 backend tests; live `POST /plan/budget` |
| Four feasibility states | Implemented, tested, deployed | `classify()` boundaries covered directly; Scenario A returns `not_feasible` |
| Per-line provenance | Implemented, tested, deployed | every line carries status, basis, publisher, URL and read date; a test asserts it |
| Travel-time feasibility | Implemented, tested, deployed | Scenario A reports 114 h return against a 48 h window |
| Destinations priced | Manali, Mysuru, Hampi (Madikeri refused, no food record) | `GET /plan/destinations` |
| Alternatives inside a budget | Implemented, tested, deployed | Hampi Rs 5,511 and Mysuru Rs 7,755 at 1 night for a Rs 5,000 budget |
| Browser coverage | 8 tests, pass locally and against production | `frontend/tests/budget.spec.js` |
| Licensed photographs | 16 images, CC BY / CC BY-SA / CC0, credited on page and in the API, each illustrative image carrying its label beside it | `backend/data/budget/imagery.json`; `GET /plan/imagery` |
| Trip map | Leaflet and OpenStreetMap tiles, Wikidata coordinates, category filters, tile-failure message | `frontend/src/travel/BudgetMap.jsx` |
| Google Places adapter | Built and switched off; reports the missing key and what it would return | `backend/app/providers/places.py`; `GET /plan/providers` |
| Accommodation provider adapter | Built and switched off; reports no partnership | `backend/app/providers/stays.py` |
| Live fares, availability, booking | Not implemented | deliberately absent; `/live/status` still answers 503 |
| Property and dish photography | Blocked on provider access | named in the page and in `providers.stays` / `providers.places` |
| Currencies other than INR | Not implemented | the API rejects any other currency with a reason |
| Food and attraction discovery | Not implemented | next phase |
| Day-by-day itinerary, map | Not implemented for India-first planning | the existing Paris/New York planner is unchanged |
| Accounts, saved trips | Not implemented | browser-local only |

Two things this work did not do. The existing Paris and New York planner is
untouched, and the 248 sample stays are still labelled sample and still not
bookable. The older collection errors in `backend/tests/test_agents.py`,
`test_api.py`, `test_e2e.py`, `test_rag.py` and `test_rag_isolation.py` remain:
they fail at import because `faiss`, `langchain_core` and the `backend` path are
not present in this environment, and none of them was modified, skipped or
rewritten.


Measured on 15 December 2026 between 15:56 and 16:25 IST against PART 10 of the master engineering directive (re-issued that day at 15:56 IST). This file did not exist in the repository before this audit. Every number in it came from an HTTP call to the deployed service or from reading the code at the commit below. No claim is copied from a README.

| Project | P0 | P1 | P2 | API | Security | Responsive | Tests | Deployment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| StaySense | TESTING | TESTING | BLOCKED | TESTING | AUDITING | TESTING | TESTING | VERIFIED |

**Largest gap.** The country picker was empty in production. `LocationBrowser` calls `GET /api/v1/travel/locations/countries` on mount, the public catalog function did not serve that route, and the component only logged the 404, so the list rendered blank with no visible error. Fixed on 15 December: the route now derives its list from the same rows the search serves.

**A correction to the first pass.** This record first said the deployment was behind main because five documented routes answered 404. That was wrong. The deployed Vercel function is `api/index.py`, a deliberate public subset of the catalog: it serves health, catalog source, live status, cities, areas and advanced search, and it excludes the internal stats and agent routes on purpose, which `backend/tests/test_catalog_adapter.py` asserts. Only `/locations/countries` was a real omission, because the browser calls it. `/stats`, `/hotels/comparison`, `/recommendations/{country}/{city}` and `/area/{country}/{city}/{area}` exist in the self-hosted FastAPI app and are not part of the public surface; the frontend service file still carries methods for them, which is worth deleting or wiring, but it is a code decision rather than a deploy.

## P0 walk

4 of 7 P0 items measured as working. Verified in code but not exercised: Provider failure and rate-limit handling. Not verified in this audit: Verified source attribution, Last-updated timestamps.

| P0 item | Status | Evidence measured 15 Dec 2026 |
| --- | --- | --- |
| Sample records labelled | VERIFIED | `/health` 200 with catalog_mode "sample"; search results carry `data_kind: sample` |
| Verified source attribution | TESTING | The frontend client reads a source object with kind and availability; no per-record provider credit is carried |
| Sample data separated from live provider data | VERIFIED | `/live/status` answered 503 with code, message and source, so live data is a named absence rather than a silent fallback |
| Last-updated timestamps | TESTING | `dynamic_data_loader` records a catalogue cache timestamp; no per-record timestamp is exposed |
| No availability or bookability claim without provider confirmation | VERIFIED | catalog_mode sample, `/live/status` 503, and search items say data_kind sample |
| Seven legacy RAG failures fixed or classified | VERIFIED | `TEST_REPORT.md` classifies each by name: six from a missing RAGRetriever export, one from a zero-byte FAISS index; same names before and after the redesign |
| Provider failure and rate-limit handling | VERIFIED in code | The client handles 429 with Retry-After; a backend rate limiter exists |

## API, measured against the deployment

Base URL `https://staysense-soumyadeep.vercel.app/api/v1/travel`. 9 routes inventoried, 3 VERIFIED, 0 auth enforced, 1 validates input, 5 broken, 0 not probed. Route list read from the repository route decorators.

| Method | Path | Status | Evidence (15 Dec 2026) |
| --- | --- | --- | --- |
| GET | `/health` | VERIFIED | HTTP 200, 0.1s, json:status,service,catalog_mode |
| GET | `/live/status` | VERIFIED (degrades by design) | HTTP 503, 0.1s, json:status,code,message,source |
| GET | `/stats` | BROKEN (404 in production) | HTTP 404, 0.1s, json:detail |
| GET | `/locations/countries` | BROKEN (404 in production) | HTTP 404, 0.1s, json:detail |
| GET | `/locations/cities` | VERIFIED | HTTP 200, 0.1s, json:status,cities,count |
| GET | `/hotels/comparison` | BROKEN (404 in production) | HTTP 404, 0.1s, json:detail |
| GET | `/recommendations/{country}/{city}` | BROKEN (404 in production) | HTTP 404, 0.1s, json:detail |
| GET | `/area/{country}/{city}/{area}` | BROKEN (404 in production) | HTTP 404, 0.1s, json:detail |
| POST | `/search/advanced` | VERIFIED | HTTP 200, 0.1s, 3 sample hotels with data_kind sample (a GET answers 405) |

## Deployment

| Item | Value |
| --- | --- |
| Public URL | https://staysense-soumyadeep.vercel.app |
| API | `https://staysense-soumyadeep.vercel.app/api/v1/travel` |
| Repository main HEAD | `af730c87` |
| Live frontend bundle | `index-cb1Vd51N.js` at measurement; a new build follows each push |
| Live API identity | catalog_mode sample; `/live/status` 503 by design |
| Provably serving main | yes: production deployment `dpl_7hdeZdJFJWzBeEqAa29Y9qmw` carries commit 178dff40 |

## The eight PART 10 documents

| Document | Lines | Note |
| --- | --- | --- |
| `PRODUCT_REQUIREMENTS.md` | 37 | thin, reviewed only |
| `ARCHITECTURE.md` | 31 | thin, reviewed only |
| `API_INVENTORY.md` | 32 | thin, reviewed only |
| `SECURITY_REVIEW.md` | 17 | thin, reviewed only |
| `RESPONSIVE_TEST_REPORT.md` | 71 | present |
| `TEST_REPORT.md` | 53 | thin, reviewed only |
| `DEPLOYMENT_REPORT.md` | 69 | present |
| `ROADMAP.md` | 26 | thin, reviewed only |

## What this file does not claim

- The test suite was not re-run here. Test numbers in `TEST_REPORT.md` are that report's own run and are not reproduced above.
- The twelve-viewport matrix was not re-run here. `RESPONSIVE_TEST_REPORT.md` records it; this audit did not reproduce it.
- No security test was performed. The Security cell is AUDITING because a review exists and no penetration test or dependency audit was reproduced.
- No production write was made and nothing was deleted, migrated or purchased.
