# StaySense responsive test report

## Nine widths, live build, 16 December 2026

Measured by the **audit agent**, read-only, against the live alias `https://staysense-soumyadeep.vercel.app` on 16 December 2026. It did not change code; it measured the deployed build in a browser and reported the numbers below.

| Viewport | No horizontal overflow | Notes |
|---|---|---|
| 320 x 568 | yes | Bangkok destination page: header holds, heading wraps cleanly, filter and map panels stack, catalog line reads "3 stays found" under the Sample catalog chip with "Availability is not checked" visible |
| 360 x 800 | yes | |
| 375 x 812 | yes | |
| 390 x 844 | yes | |
| 414 x 896 | yes | |
| 768 x 1024 | yes | |
| 1024 x 768 | yes | |
| 1440 x 900 | yes | |
| 1920 x 1080 | yes | |

No horizontal overflow at any of the nine widths. An empty destination submit gives an inline "Enter a destination to search." rather than failing silently.

Caveat, unchanged from the rest of this file: these are automated geometry assertions in Chrome, not a physical device, iOS Safari, Firefox or assistive-technology run.

The sections below were measured earlier, on the previous production alias `staysense-ai-wheat.vercel.app`. That alias is no longer the production one; the current alias is `staysense-soumyadeep.vercel.app`. Their numbers are left as they were recorded.

Verified (earlier run) on the then-current production alias `https://staysense-ai-wheat.vercel.app`, deployment `b028f5a`, Chrome 159 / Playwright 1.66. Production command: `STAYSENSE_TEST_URL=https://staysense-ai-wheat.vercel.app STAYSENSE_SCREENSHOTS=/tmp/staysense-evidence npm test`.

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

**Deployment state:** the catalogue measurements below come from the live alias (`4d439e3bd24559c8fa31539727a221b648db0627`). The planner measurements come from a local server and are labelled as such; the planner is not public, because `/planner/cities.json` returns `404` on the alias.

## Real-place planner, local candidate (not live)

The `#plan` view was measured against the original adapter serving the production build locally, not on the public alias, which still serves the earlier sample catalog release.

| Viewport | Result |
|---|---|
| 320 × 568, 360 × 800, 375 × 812, 390 × 844, 430 × 932, 600 × 960 | PASS |
| 768 × 1024, 1024 × 768, 1280 × 800, 1366 × 768, 1440 × 900, 1920 × 1080 | PASS |

Command: `STAYSENSE_TEST_URL=http://127.0.0.1:4188 STAYSENSE_PLANNER_IMAGES=/tmp/staysense-evidence npm --prefix frontend test -- --timeout 12000` against the local adapter. Each size built the itinerary, asserted the five budget lines sum exactly to the entered cents, asserted no document horizontal overflow, and failed on any page error. The lodging comparison was checked at 390 px and 1366 px with a real browser screenshot inspected by eye, including card alignment after the layout fix. Not covered: physical devices, iOS Safari, Firefox, screen readers, and any measurement of the planner on the public alias.

The itinerary map was opened at 390 x 844 and 1366 x 768 with live OSM tiles: both loaded tiles, plotted six points (the lodging reference plus five distinct stops), kept the OSM attribution visible and stayed inside the viewport width. The screenshots were inspected by eye. A blocked-tile run is covered by the automated test above, which asserts the status message instead of a blank map.

## Featured destination card control, December 14, 2026

A target-size audit flagged the featured cards: `button.stretched` measured 12x2 inside a card of roughly 286x130. The code showed both halves of the problem were real. The button was `position: static; width: auto; height: auto`, with the visible 44 px circle drawn by an absolutely positioned child SVG, while a `.stretched::after` overlay made the whole card clickable. A touch user could hit the card, but the interactive element's own box was 12x2, which is what a target-size audit and some assistive technology measure.

Fix: the button is now the overlay itself (`position: absolute; inset: 0`), the `::after` is removed, and the visible circle remains the icon child. Measured control boxes after the change: 286x291 at 320 px, 356x330 at 390 px, 401x356 at 1366 px, each within 2 px of its card. The accessible name is `Explore <city>`, a click on the card's top-left corner navigates to `#destination/<city>`, and `:focus-within` still draws a 3 px outline.

A regression test now asserts the control is larger than 44x44, within 4 px of the card's own box, and that a corner click navigates. Browser suite: 34 passed in 30.4s.

## Touch targets at twelve viewports, live build, December 14, 2026

Measured on the deployed alias with a real browser: every `a[href]`, `button`, `input`, `select`, `textarea` and `[role=button]` on the home page, with the checkbox inside its label and the visually hidden skip link excluded because it is 1x1 only until focused.

| Viewport | Controls | Under 24x24 | Under 44x44 |
|---|---:|---:|---:|
| 320 x 568 | 19 | 0 | 0 |
| 360 x 800 | 19 | 0 | 0 |
| 375 x 812 | 19 | 0 | 0 |
| 390 x 844 | 19 | 0 | 0 |
| 430 x 932 | 19 | 0 | 0 |
| 600 x 960 | 19 | 0 | 0 |
| 768 x 1024 | 21 | 0 | 0 |
| 1024 x 768 | 21 | 0 | 0 |
| 1280 x 800 | 21 | 0 | 0 |
| 1366 x 768 | 21 | 0 | 0 |
| 1440 x 900 | 21 | 0 | 0 |
| 1920 x 1080 | 21 | 0 | 0 |

Two fixes got there. The hero search input was 35 px tall and is now 44 px (`min-height`), and the footer photo-credit links were 36 px tall and are now 44 px (`inline-flex` with `min-height`). The featured card control was the other: it measured 12x2 and is now the whole card. The results page measured 0 under 24 and 0 under 44 at 320 px; itinerary and planner routes were spot-checked at mobile width.
