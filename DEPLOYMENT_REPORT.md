# StaySense deployment report

## Current release readiness, December 14, 2026 IST

| Project | Status | Git main candidate | Live deployment | Verified blocker |
|---|---|---|---|---|
| StaySense | BLOCKED | `adfc9853a7d81331263eb7b16e8eac8ace116267`, real-place itinerary planner for Paris and New York City | [`4d439e3`](https://staysense-5klk1t0mu-soumyadeep143s-projects.vercel.app), public sample catalogue and repair commit; planner not live | GitHub commit status: `Vercel`, `failure`, “Deployment rate limited — retry in 24 hours.” The [target URL](https://vercel.com/soumyadeep143s-projects?upgradeToPro=build-rate-limit) reports the account build rate limit, not a disconnected Git link. |

**Operational lesson:** The deployment list is not a health check; inspect the GitHub commit status on the pushed SHA. Verify the public bundle and run the end-to-end suite after a build lands. Use Git pushes for genuine changes, not empty retries or manual deployments.

The real-place candidate passed 31 browser tests locally across all 12 required viewport sizes and preserves the separate, non-bookable sample catalogue. The previous public release passed 18 production browser tests; the local RAG repair ran 28 passing Python tests and does not expose the legacy endpoints publicly. Gemini is not configured; it is not required for the new deterministic planner. [Dataset and photo evidence](PLANNER_DATA.md). The historical baseline below is retained for comparison.

## Historical baseline: responsive catalogue release `b028f5a`

- **Overall project status: BLOCKED**. Public catalog, local itinerary and the responsive redesign are deployed and verified. Legacy RAG and Gemini-backed workflows are not verified, and seven existing tests remain failing.
- **Production:** https://staysense-ai-wheat.vercel.app. Verified code deployment `b028f5a`: https://staysense-eoizj99nf-soumyadeep143s-projects.vercel.app. Repository: https://github.com/Soumyadeep143/STAY_SENSE_AI.
- **Deploy path:** GitHub `main` push automatically triggered the Vercel build. Production deploy logs show Vite transformed 40 modules, Python 3.12 installed dependencies, and the release became READY with alias assigned. No new Render service, no manual deploy, no external database, no payment or inventory provider. Development uses a localhost adapter; the production client uses the Vercel origin and has no private API key.
- **Verified network:** alias serves the new Vite bundle and `GET /api/v1/travel/health` returns JSON status `ok`. Cities lists 68 curated catalog cities. Kyoto returns three neighborhoods. A sample Bangkok `min_rating:8` search returns one example at rating `8.2`. The browser used the public API successfully at every recorded viewport. Public search filters out 42 malformed rows in the original 290-row CSV, leaving 248 valid demo listings. Rates and inventory are not live.
- **Production Lighthouse 13.8.0, homepage only:** mobile Performance / Accessibility / Best Practices / SEO = **100 / 100 / 100 / 100**, LCP 1.8 s, CLS 0.017. Desktop **100 / 100 / 100 / 100**, LCP 0.4 s, CLS 0.019. Lab results are from Chrome, not real-user field measurements or audits of all deep views. No manual full screen-reader or physical-device test.
- **Frontend files:** Vite entry, `frontend/src/travel/`, responsive stylesheet, WebP images, offline export script and Playwright regressions. **Backend/deploy files:** `api/index.py`, `requirements.txt`, `.python-version`, `vercel.json`, and `backend/tests/test_catalog_adapter.py`. The original FastAPI app, raw data, original deployment assets and existing tests were not rewritten.
- **Blockers/limits:** Legacy FAISS/retriever needs repair and a valid server-only Gemini key is needed before agents can be verified. Map tiles are external best-effort; documented and tested fallback uses the city map link. Itineraries and recent searches persist only on the current browser; no auth, cross-device sync or booking is offered. App-level distributed rate limiting, external alerting, browser engine coverage and physical device verification are not implemented in this pass.
