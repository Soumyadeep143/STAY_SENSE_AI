# PRODUCT_READINESS: StaySense

Measured on 15 December 2026 between 15:56 and 16:25 IST against PART 10 of the master engineering directive (re-issued that day at 15:56 IST). This file did not exist in the repository before this audit. Every number in it came from an HTTP call to the deployed service or from reading the code at the commit below. No claim is copied from a README.

| Project | P0 | P1 | P2 | API | Security | Responsive | Tests | Deployment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| StaySense | TESTING | TESTING | BLOCKED | TESTING | AUDITING | TESTING | TESTING | TESTING |

**Largest gap.** The deployed function is behind main: `/stats`, `/locations/countries`, `/hotels/comparison`, `/recommendations/{country}/{city}` and `/area/{country}/{city}/{area}` all answer 404 in production.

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
| Live frontend bundle | `index-cb1Vd51N.js` |
| Live API identity | catalog_mode sample; `/live/status` 503 by design |
| Provably serving main | no, 5 documented routes 404 |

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
