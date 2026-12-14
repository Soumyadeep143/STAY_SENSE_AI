# StaySense architecture

**Deployment state, December 14, 2026:** the public alias runs `4d439e3bd24559c8fa31539727a221b648db0627` and serves only the sample catalogue, its API, the browser-local itinerary and the city map. Everything described under "Real-place itinerary planner" exists on `main` and is verified locally but is not publicly reachable: `/planner/cities.json` returns `404` on the alias because the Vercel build is refused (see DEPLOYMENT_REPORT.md).

```
Browser (React + Vite) -> same-origin catalog API (FastAPI / api/index.py)
                     -> localStorage (itinerary, recent searches)
                     -> Leaflet + OSM tiles (optional, on user action)
Catalog API          -> existing DynamicDataLoader and FastAPI handlers
                     -> read-only sample CSV and checksum-bound provenance manifest
Live status route    -> explicit unconfigured result; no sample fallthrough
```

- `/api/v1/travel/catalog/source` returns sample attribution independent of bookings. Search returns the same source object and samples with `data_kind: sample`, `availability: not_checked`, `bookable: false`. Sample responses never claim provider availability. `GET /api/v1/travel/live/status` is a separate `503` readiness result, not a search simulation. Catalog health remains available independently and validates the packaged CSV hash on cold start.
- `backend/data/raw/catalog-source.json` names the immutable Git source. When authorized sample data changes, update the provenance to the verified source and checksum; `python frontend/scripts/export_catalog.py` copies the manifest and rejects inconsistent input. A bundled snapshot is opt-in for an offline build, not a production failure fallback.
- Requests have a bounded client timeout and abort on route switch. A catalog rate limit reads numeric or HTTP date `Retry-After`; the UI disables retry through that period and makes no automatic network retry. Map tiles are separate; the external city search link remains available if tiles are missing.
- No SQL schema, queue or worker in the public deployment. Browser storage is not a backup or sync system. Full legacy FastAPI code still exists but is not served by the adapter. The old FAISS and agent suite failures are documented, not routed through a placeholder.
- Vercel builds React and Python 3.12 from the same repo and release SHA. GitHub `main` pushes deploy automatically. Keep credentials server-side and separate from the sample API if a provider is ever contracted. Follow DEPLOYMENT_REPORT.md to verify a release or revert via Git.

## Real-place itinerary planner (candidate on `main`, not yet live)

`#plan` is a separate view from the sample catalog. On load it fetches the static `frontend/public/planner/cities.json` (16 KB, same origin) and renders from that file alone: no catalog API call, no provider request, no geocoder and no routing service. `frontend/src/travel/plan.js` is a pure function that turns the entered city, dates, travelers, USD budget and optional nightly estimate into integer cents, allocates lodging, food, local travel, admission and buffer, orders stops by straight-line distance from the chosen lodging reference, and returns an explicit shortfall instead of a plan when the lodging allowance exceeds the budget. `Planner.jsx` renders the inputs, a lodging reference comparison, the day-by-day stops, the budget table and per-place attribution.

- Data: `frontend/public/planner/cities.json` holds 9 selectable records for Paris and 9 for New York, with the historical coverage totals kept beside them and labelled as not all selectable. 17 WebP photos live in `frontend/public/planner/photos`, each with its own source file URL, author, licence and resize/crop disclosure. `frontend/scripts/refresh_planner_places.py` rebuilds the file from Wikidata and Commons and rejects records without usable licence metadata.
- Storage: saved trips and the working draft are `localStorage` keys `staysense-real-plans-v1` and `staysense-real-plans-v1-draft`. Sharing encodes the trip into the URL fragment (8,000-character cap, validated schema), so nothing is uploaded. Export writes a JSON file on the device.
- Map: the itinerary map is a separate lazily imported chunk (`PlannerMap.jsx`, with Leaflet in its own 149.65 kB chunk) that loads only when the reader opens it, so the planner's first load does not pay for it. It plots the published coordinates of the lodging reference and the scheduled stops, with OSM attribution. If tiles fail, a status message appears and every stop keeps its own location link. The points are source coordinates: no street entrance, route, distance or travel time is implied.
- Separation: the sample catalog API, its records and its provenance manifest are untouched, and the planner never reads sample rows. Distances are straight-line, not travel times; OSM and map links are outgoing user actions.

## Local RAG integrity repair (not deployed)

The optional local RAG router remains separate from the public catalog. It rebuilds an exact L2 FAISS index in memory from the approved sample rows/ supplied documents using the existing MiniLM model. It uses no standalone binary of uncertain document lineage, limits the index cache to two exact document corpora and refuses malformed embedding matrices. The offline builder remains separate and writes atomically only after validation and read-back. An unconfigured Gemini recommendation request returns 503 instead of implying the agents ran; authenticated upstream success still needs real credentials and is not verified.
