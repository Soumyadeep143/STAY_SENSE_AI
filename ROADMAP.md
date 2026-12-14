# StaySense roadmap

## P0: trustworthy data and failure handling

- Label each record, result list, compare section and itinerary as sample and not bookable. Tie data to immutable source revision, verified timestamp and checksum. Last-updated time means repository file revision, not live availability.
- Separate live readiness from the sample API and never fall back to examples pretending they are live. Test catalog 429, catalog 503, and OSM failure. Classify, do not hide, the seven known legacy RAG failures.
- **Live provider verification: BLOCKED.** No authorized accommodation API, contract or production key. No scraping, enrollment, purchase, paid-tier activation or credential write took place. No cost estimate will be presented as a quote.

| Provider | Requirements verified from provider | Key price | Fit if authorized |
|---|---|---|---|
| [Booking.com Demand API](https://developers.booking.com/demand/docs/getting-started/prerequisites) | Managed Affiliate Partner, signed agreement and Account Manager-provided Partner Centre access, token and affiliate ID | No public key price verified in provider materials; obtain written commercial terms for region, usage and display rights | Server-side accommodation search and availability; explicit dates/guests/currency, provider timestamps and authorized redirect links. |
| [Expedia Rapid Lodging](https://developers.expediagroup.com/rapid/setup?locale=en_US) | Approved Expedia partnership, key and shared secret, launch review and production activation | No public key price verified in provider materials; request approved commercial terms, quotas and service commitments | Separate server-side shopping integration using approved inventory, per-offer recheck and provider cancellation fields. No need to collect payment in StaySense unless separately wanted and authorized. |
| [Amadeus Enterprise](https://developers.amadeus.com/) | The official portal is Enterprise; the former self-service portal is no longer the current offered entry route | No public self-service key price available under current portal; Enterprise terms require provider confirmation | Not a current self-service option for this project; reconsider only if existing authorized access and suitable location coverage are documented. |
| [Duffel Stays](https://duffel.com/stays) | Account activation/verification and server-only live access token; test tokens do not prove production data | [Published pricing](https://duffel.com/pricing) says no upfront fees for pay-as-you-go and Stays profit-sharing on completed stays. No binding search-only Stays cost or allowance established; obtain written confirmation before live activation. | [Location/accommodation search](https://duffel.com/docs/api/v2/search) can provide prices and rates for dates, guests and rooms. Verify detailed rates again before showing checkout. |

The next decision for live data is approval and credentials from a provider with a written commercial quote and explicit display rights. A production provider adapter will have an allowlisted base URL, request validation, bounded timeouts, quotas, and provider-specific 429/503 handling. Its search failures will never be replaced with sample rows. No upstream hotel calls are possible until that blocker clears.

## P1: independently useful local trip planning

Date/guest inputs, richer filters and comparison, saved trips, mobile-first event editing, clearly labeled budget estimates and exports. Plan export should work before share links; any externally readable link needs a privacy decision. Do not imply checked availability if these capabilities are added ahead of an authorized provider.

Status on `main`, December 14, 2026: repository only. This work is implemented and verified locally, and is not deployed. The planner covers the two destinations with enough measured data (Paris, New York City), takes dates and travelers, allocates a USD budget to the cent with an explicit shortfall, compares lodging references with price, amenities and cancellation marked not checked or not sourced, maps the lodging reference and scheduled stops, and supports saved trips, fragment-only share links, stop editing and reordering, and JSON export. Local browser suite: 33 passed; Python suite: 28 passed. The live alias still runs the P0 sample catalogue release (`4d439e3`), where `/planner/cities.json` is `404`.

## P2: authorized commerce and collaboration

Production provider, live availability, verified redirect/checkout, attributable reviews, supported price tracking, transparent FX, collaborative planning. No proposal implies provider rights or a feature shipping before approval and tests.
