# StaySense test report

## Deployment state, December 14, 2026

Deployed and measured on the live alias: `4d439e3bd24559c8fa31539727a221b648db0627` (byte-matched to a local build of that commit). Production browser suite there: 18 passed in 21.8s. Python suite for the same tree: 28 passed.

Repository only on `main`, verified locally against the original adapter serving the production build: the real-place planner, its lodging comparison, its itinerary map and the share, save and export flow. Local browser suite: 33 passed in 30.2s. None of that is publicly reachable while the Vercel build is refused; `/planner/cities.json` is `404` on the alias.

| Check | Command / evidence | Outcome |
|---|---|---|
| Production browser tests | `STAYSENSE_TEST_URL=https://staysense-ai-wheat.vercel.app npm test` | 16 passed in 22.8s. Includes 12 requested sizes plus ultrawide, validation, actual catalog call, compare, save, move, delete, history, reload persistence, reduced motion, keyboard, touch, and delayed/failed search, neighborhood and tile recovery. |
| Public adapter plus existing core | `cd backend && python -m pytest -q tests/test_catalog_adapter.py tests/test_api.py tests/test_agents.py tests/test_services.py` | 9 passed. Four pre-existing tests and five new adapter tests. |
| Full legacy Python suite | `cd backend && HF_HUB_OFFLINE=1 python -m pytest -q tests` (after embedding model had been fetched) | Baseline `b641030`: 10 passed, 7 failed; redesigned tree: 15 passed, 7 failed. Same seven test names and failure types; no existing test deleted, skipped or weakened. |
| Local planner and comparison suite, December 14 | `STAYSENSE_TEST_URL=http://127.0.0.1:4188 npm --prefix frontend test -- --timeout 12000` against the original adapter serving the production build | 33 passed in 30.2s, including the 12 required viewport sizes, the catalog workflows, the lodging comparison test (`Not checked` / `Not sourced` fields, a selected reference reaching the itinerary) and the itinerary map test, which blocks OSM tiles and asserts the map region, more than three plotted points, the visible tile-failure message and no overflow at 390 px. The earlier comparison-only run was 32 passed in 28.4s. |
| Frontend production build | `npm run build` | Vite 6.4.6, 40 modules, ~2.5s local. Main JS 161.73 kB / 53.03 kB gzip. Leaflet is separate (150.96 kB / 44.04 kB gzip, requested on opening map). |
| Lint and type checks | `npm run lint --prefix frontend`; `npm run typecheck --prefix frontend`; `ruff check api backend/tests/test_catalog_adapter.py` | PASS. JS checking covers redesigned files, not a migration of the legacy source. |
| Frontend dependency advisory check | `npm audit --prefix frontend` | Zero findings in resolved frontend dependency graph. |
| Public Python dependency advisory check | Resolve `requirements.txt` in clean Python 3.12 environment; audited all 13 resolved packages with `pip-audit --disable-pip --no-deps -r <resolved.txt>` | No known vulnerabilities reported. Does not cover the self-hosted legacy agent dependency set. |

## Skip-link focus flake, diagnosed and fixed, December 14

The first run of the enlarged suite failed the skip-link focus assertion once, and it failed again later, so it was investigated rather than re-run. Reproduction: running the itinerary map test immediately before `search validation, filters, compare, save, history and persistent timeline` failed the assertion about one run in three, while the test passed eight times out of eight on its own.

Cause: not a product defect. `Tab` only reaches the document when the page owns keyboard focus. After a test that aborts OSM tile requests and closes a Leaflet map, the next page can come up without window focus, so the first `Tab` goes nowhere and the skip link never receives it. The component markup was checked: the skip link is a stable element outside the suspense boundary and is not remounted.

Fix: the test now calls `page.bringToFront()` and waits for `document.hasFocus()` before pressing `Tab`, so it asserts the skip link rather than the browser's focus state. Four consecutive paired runs passed after the change, and the full suite passed at 33 tests.

## Verification against the prebuilt deployment artifact, December 14

The full browser suite was run against the locally built Vercel artifact (`.vercel/output/static` served by the original adapter) rather than a dev server, because that is what would ship: 33 passed in 30.7s. Artifact smoke checks: `/` 200, `/planner/cities.json` 200, a planner photo 200, `/api/v1/travel/health` returns `ok`.

## Remaining test failures

Six legacy E2E tests reference `RAGRetriever`, which is not exported by the existing retriever module: `test_vector_db_initialization`, `test_vector_search`, `test_vector_filtering`, `test_planner_agent`, `test_crew_integration`, and `test_complete_pipeline`. `test_semantic_search` fails when FAISS attempts to read the checked-in binary. A deploy does not fix these or enable the separate Gemini-backed agent flow. The public catalog and browser tests do not mock those features or claim they work.

No coverage percentage was measured. The original E2E suite also has tests that return values rather than consistently asserting; a green result there does not prove a legacy agent works. The added tests use assertions and the production catalog for normal interaction coverage; outage tests inject failure only to check recovery.

## Master directive P0 baseline and classification

The immediately preceding production baseline (`1a8fa7f`) was re-run before editing: `STAYSENSE_TEST_URL=https://staysense-ai-wheat.vercel.app npm --prefix frontend test` gave 16 passes; `cd backend && HF_HUB_OFFLINE=1 python -m pytest -q tests` gave 15 passed and 7 failed.

| Legacy tests | Classification | Exact reason |
|---|---|---|
| `test_vector_db_initialization`, `test_vector_search`, `test_vector_filtering`, `test_planner_agent`, `test_crew_integration`, `test_complete_pipeline` | Existing failure; genuinely broken interface (not environment) | The committed retriever module does not export `RAGRetriever`. This repeats with the same installed dependencies on the original and current code. |
| `test_semantic_search` | Existing failure; genuinely broken repository artifact (not environment) | MiniLM loads. FAISS attempts to read the tracked `backend/data/processed/faiss_index/index.bin`, whose blob size is zero. No model credential or network error accounts for this failure. |

No legacy tests were changed or removed. The missing Gemini credential is a separate environment/configuration blocker, not a diagnosis of these seven tests.

## December 14 local RAG integrity repair (not deployed)

Baseline at `333e98f`: `cd backend && HF_HUB_OFFLINE=1 python -m pytest -q tests` produced 16 reported passes and seven failures. The old end-to-end test harness caught assertions and returned `False`, which pytest treated as passing. Once the six unresolved imports were restored, that harness produced a misleading green count while printing nine failure messages. All twelve named E2E tests are retained, now with real assertions against the actual local API or direct interfaces. The local Gemini test verifies only the honest unconfigured 503. It does not count as provider success. The complete sample pipeline uses the existing sample CSV, MiniLM embeddings and a real FAISS search. The product's public Vercel adapter still does not expose those legacy routes.

The configured tracked index was zero bytes from its first Git revision, alongside zero-byte normalized CSV and embeddings input. No evidence identifies why the original placeholders were committed. A second binary can be opened (290 vectors, dimension 384), but the matching input manifest/data could not be established, so it is not safe to use as a substitute. Retrieval now indexes the exact in-memory document corpus and queries FAISS directly with an explicit bounded top-k, excluding invalid IDs. Optional offline artifact generation validates input, builds to a temporary file, reads back the candidate and replaces the destination only when verified. It preserves any old artifact on failure. Regression tests cover cross-corpus isolation, strict result counts, empty index safety, input validation and the real geographic/price-filtered local catalog.
