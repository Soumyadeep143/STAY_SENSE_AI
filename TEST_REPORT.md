# StaySense test report

| Check | Command / evidence | Outcome |
|---|---|---|
| Production browser tests | `STAYSENSE_TEST_URL=https://staysense-ai-wheat.vercel.app npm test` | 16 passed in 22.8s. Includes 12 requested sizes plus ultrawide, validation, actual catalog call, compare, save, move, delete, history, reload persistence, reduced motion, keyboard, touch, and delayed/failed search, neighborhood and tile recovery. |
| Public adapter plus existing core | `cd backend && python -m pytest -q tests/test_catalog_adapter.py tests/test_api.py tests/test_agents.py tests/test_services.py` | 9 passed. Four pre-existing tests and five new adapter tests. |
| Full legacy Python suite | `cd backend && HF_HUB_OFFLINE=1 python -m pytest -q tests` (after embedding model had been fetched) | Baseline `b641030`: 10 passed, 7 failed; redesigned tree: 15 passed, 7 failed. Same seven test names and failure types; no existing test deleted, skipped or weakened. |
| Frontend production build | `npm run build` | Vite 6.4.6, 40 modules, ~2.5s local. Main JS 161.73 kB / 53.03 kB gzip. Leaflet is separate (150.96 kB / 44.04 kB gzip, requested on opening map). |
| Lint and type checks | `npm run lint --prefix frontend`; `npm run typecheck --prefix frontend`; `ruff check api backend/tests/test_catalog_adapter.py` | PASS. JS checking covers redesigned files, not a migration of the legacy source. |
| Frontend dependency advisory check | `npm audit --prefix frontend` | Zero findings in resolved frontend dependency graph. |
| Public Python dependency advisory check | Resolve `requirements.txt` in clean Python 3.12 environment; audited all 13 resolved packages with `pip-audit --disable-pip --no-deps -r <resolved.txt>` | No known vulnerabilities reported. Does not cover the self-hosted legacy agent dependency set. |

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
