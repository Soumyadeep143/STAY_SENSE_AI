# StaySense responsive test report

Verified on the public Vercel production alias `https://staysense-ai-wheat.vercel.app`, deployment `b028f5a`, Chrome 159 / Playwright 1.66. Production command: `STAYSENSE_TEST_URL=https://staysense-ai-wheat.vercel.app STAYSENSE_SCREENSHOTS=/tmp/staysense-evidence npm test`.

| Viewport | Explore, public HTTP 200 search, itinerary and overflow checks |
|---|---|
| 320 × 568 | PASS, plus touch workflow and blocked tile fallback |
| 360 × 800 | PASS |
| 375 × 812 | PASS |
| 390 × 844 | PASS, plus keyboard navigation, filters and persistence |
| 430 × 932 | PASS |
| 600 × 960 | PASS |
| 768 × 1024 | PASS |
| 1024 × 768 | PASS |
| 1280 × 800 | PASS |
| 1366 × 768 | PASS, plus real tile, zoom and map-marker popup |
| 1440 × 900 | PASS |
| 1920 × 1080 | PASS |
| 2560 × 1440 | PASS, extra ultrawide check |

Every size checked heading visibility, hero image loading, responsive menu or desktop navigation, real catalog response, record rendering, transition to itinerary, document horizontal overflow, and whether visible controls crossed the viewport's horizontal edges. Resize checks were paired with successful interactions; 320px also used an emulated touchscreen. No critical console errors or failed required requests in the clean viewport runs. There was no physical device, iOS Safari or Firefox lab run. Automated geometry assertions do not prove that every content permutation or keyboard/assistive-technology combination works.

## Before and after (production screenshots)

- Before rollout: [390px](docs/evidence/staysense-before-390.webp), [1366px](docs/evidence/staysense-before-1366.webp). The prior public build told users to start a localhost API.
- After rollout: [320px](docs/evidence/staysense-explore-320.webp), [390px](docs/evidence/staysense-explore-390.webp), [768px](docs/evidence/staysense-explore-768.webp), [1366px](docs/evidence/staysense-explore-1366.webp), [1920px](docs/evidence/staysense-explore-1920.webp).
- Main workflows: [390px catalog results](docs/evidence/staysense-results-390.webp), [390px itinerary](docs/evidence/staysense-itinerary-390.webp), [1366px interactive city map](docs/evidence/staysense-map-1366.webp).
