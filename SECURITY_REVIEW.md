# StaySense security and privacy review

Scope: source and production behavior of the public Vercel catalog, itinerary, and map, not a penetration test or assessment of future providers. See TEST_REPORT.md for commands and executed results.

| Area | Result | Control or gap |
|---|---|---|
| Public data boundary | Implemented | Public API exposes sample catalog only, no app internals or agent endpoints. Source manifest validates the demo CSV SHA-256, and provider status returns no hotel rows. Booking actions are absent. |
| User data | Implemented | Itinerary and search history stored on this browser only, no accounts, server upload, payment information or private provider identifiers. Clearing site storage erases local items. Browser device sharing is not private sharing. |
| Public HTTP | Implemented | HTTPS, nosniff, deny framing, restrictive permissions policy and browser same-origin calls. Expected failures use generic messages. Static read-only endpoints do not require user auth. |
| Input and output | Implemented | Typed and bounded city, area, rating and price filters. React escapes public fields. Source URL is validated against an immutable repository path in the browser before rendering. No SQL or file upload in the public flow. |
| Rate limiting | Partial | Client honors response Retry-After and does not auto-repeat. No distributed application limiter is configured. Provider quotas, upstream 429 response contracts and operational alerts cannot be verified before credentialed access. |
| Third-party exposure | Limited | OSM tile requests occur after opening a city map and may disclose IP, origin and requested tile region to OSM. No property identity or travel dates sent. External map link remains explicit. |
| Dependencies and secrets | Reviewed | JS and public Python advisory audits returned no findings on resolved versions in the preceding release. Legacy dev auth placeholder not imported by public adapter; no credential inserted. A future provider requires secure server-only keys, scoped rotation, and redacted application logs. |
| Recovery | Documented | Public dataset lives in Git. Revert a release via Git with no destructive database migration. Browser-local plans cannot be restored remotely. No new alerting service operated. |
