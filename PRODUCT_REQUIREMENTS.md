# StaySense product requirements

**Target users.** Independent travelers researching neighborhoods and comparing accommodation options before committing money, initially solo travelers planning in a single browser. A travel agency, hotel booking engine, and personal safety assessment service are out of scope for the current release.

**Problem and journey.** Find a catalog city → set nightly budget, neighborhood and sample rating filters → compare up to three stays → view the city map or the external fallback → save an option, add and reorder itinerary stops → reload to confirm the plan persists. Avoid treating unchecked examples as bookable properties. No action contacts a property, changes availability or reserves inventory.

| Requirement | Current implementation | Acceptance |
|---|---|---|
| P0: Truthful provenance and no implied booking | API source manifest binds verified Git source revision and SHA-256 checksum, per-row sample/availability/bookable fields, visible labels and timestamp. No inference of current rates or real-world identity. | Catalog API, cards, comparison, itinerary and empty results preserve sample context. No availability inference; separate live status returns `503` and no sample rows. |
| P0: Safe provider failure/no access | Catalog 429 cooldown honors Retry-After with an explicit user retry; map shows external fallback. | Test failed catalog, failed neighborhoods, map tile failure and 429. Live hotel upstream recovery remains untestable until a provider is authorized. |
| P0: Legacy failures classified | Seven historical failures reproduced; see TEST_REPORT.md. | Disclose exact test names, code/data causes, no skipped tests, no suggestion that the current catalog is Gemini/RAG backed. |
| P1: Practical trip planning | Basic edits, reordering, saved stays and comparison already present. | Date/guest controls must not imply live prices; saved trips should have clear local storage behavior and share/export without accidental publication. Budget estimates must identify example versus verified prices. |
| P2: Actual accommodation shopping | No authorized provider; see ROADMAP.md for options. | Provider terms, production credentials, verified availability requiring dates, guests and currency, price/freshness display, attributable reviews only, verified booking links, protection against stale quotes. |

**API and storage.** FastAPI reads versioned demo CSV. User itinerary is stored locally in the current browser; no multi-user accounts or cloud sync required for P0. Account/workspace isolation would be required if cross-device private plans are added later. Use provider cancellation policies only when present and do not fill missing terms.

**Security and operations.** Same-origin HTTPS; no credential in browser or code; public endpoint types and bounds; log and surface generic failures; no booking or payment. Deploy by GitHub push and use documented rollback. Product is not fully VERIFIED while authorized live accommodation or applicable legacy capabilities remain unavailable.
