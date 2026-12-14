# StaySense API inventory

Production origin: https://staysense-ai-wheat.vercel.app. Requests on that origin are same-origin, no stored secret or user identity required. Catalog data originates in the repo's example CSV, not a current external inventory provider.

**Deployment state:** rows marked `PASS` were verified on the alias, which runs `4d439e3bd24559c8fa31539727a221b648db0627`. Rows marked `PASS locally, not live` are implemented and tested in the repository only; the alias returns `404` for `/planner/cities.json`, so no planner asset or endpoint is public.

| Feature | Required API | Method | Endpoint/provider | Backend implementation | Frontend integration | Status |
|---|---|---|---|---|---|---|
| Catalog readiness | Yes | GET | `/api/v1/travel/health` | Public ASGI adapter | Deployment smoke check, not a decorative UI metric | PASS |
| City options | Yes | GET | `/api/v1/travel/locations/cities` | Calls `get_cities` and filters invalid rows | Destination datalist | PASS |
| Neighborhood options | Yes | GET | `/api/v1/travel/locations/areas?city=…&country=…` | Calls `get_areas`, validates query scope and removes malformed areas | Filter sidebar | PASS |
| Filtered hotel samples | Yes | POST | `/api/v1/travel/search/advanced` | Calls existing `advanced_search`, validates scope, projects safe fields and filters malformed records | Destination result list | PASS |
| Compare selected samples | No | Local | In-memory results | No request required | Comparison cards use returned rows | PASS |
| Itinerary and recent searches | No | Local | `localStorage` | No mutable server endpoint | User edits and reload persistence | PASS |
| Interactive city map | Yes | GET | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` | Public OSM raster tiles, no proxy or key | Leaflet map only upon open; attribution and external alternative | PASS for load, zoom, popup and outage fallback |
| Hotel-level coordinates | No provider currently | None | N/A | Source CSV does not contain coordinates | Neighborhood map search only; never invented pins | NOT APPLICABLE |
| Planner place records | Yes, static asset | GET | `/planner/cities.json` | Static file from `frontend/public`; no Python handler | Fetched once on `#plan` load; a failed load shows an explicit error instead of an empty planner | PASS locally, not live |
| Planner trip planning | No | Local | In-browser `frontend/src/travel/plan.js` | No request | Dates, travelers, budget allocation, itinerary, comparison, share, save, export | PASS locally |
| Planner map tiles | Yes, on user action | GET | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` | Public OSM raster tiles, no proxy or key | Leaflet chunk loaded only when the itinerary map is opened; attribution shown; a tile failure shows a status message and each stop keeps its location link | PASS locally |
| Booking or live inventory | Would need provider | None | None used | No calendar, quote, reservation, or booking APIs | Clearly not offered | NOT APPLICABLE |
| Agentic/Gemini recommendations | Yes for original AI workflow | POST | Legacy `/api/v1/agents/*`, no public adapter routing | Requires working tool integrations and server-only Gemini key | No placeholder AI control on public catalog | BLOCKED |
| Vector retrieval | Yes for original RAG workflow | Internal | FAISS + embedding model | Legacy missing class and unreadable index | Not represented as live | FAIL |

The public fetch client uses a 30-second timeout, cancels outgoing search requests on route/filter changes, handles non-2xx responses, and retries only when requested by the user. Search has a loading skeleton, explicit error, and clear-filters action on empty results. The server applies typed query/body checks and returns only catalog fields. The regression suite checks invalid filters, server errors, failed neighborhood requests and external tile fallback. No sessions or public state changes are present. No provider is silently substituted for a failed production search.

## P0 sample/availability API contract

| Method and path | Auth | Request | Response and storage | Failure / tests |
|---|---|---|---|---|
| GET `/api/v1/travel/catalog/source` | None | No inputs | Sample source name, immutable Git revision, UTC revision timestamp, URL, file SHA-256, unavailable provider flag; reads packaged manifest | `503` if provenance does not match actual CSV; adapter asserts hash and timestamp |
| POST `/api/v1/travel/search/advanced` | None | Bounded existing filter schema | Catalog result and immutable source object. Every returned record carries `data_kind`, `availability` and `bookable`; read-only CSV; no provider query | Validation 422; UI handles 429 Retry-After, 503, cancellation and explicit retry. Browser tests exercise actual catalog and injected failure. |
| GET `/api/v1/travel/live/status` | None | No inputs | Intentional `503 live_provider_not_configured`, no hotel records, no cache. Does not connect to a live provider. | Adapter and browser contract tests confirm that sample data is never returned from this endpoint. Real provider authorization and rate-limit testing remain blocked. |
