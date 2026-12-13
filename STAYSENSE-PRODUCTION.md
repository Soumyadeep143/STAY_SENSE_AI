# StaySense production workspace

Production: https://staysense-ai-wheat.vercel.app

The public workspace is a travel research demonstration, not a booking engine or travel safety service. Destination search and filters read the repository's sample hotel catalog. The same handler serves the self-hosted app and the Vercel Python adapter. Search history and the editable itinerary are saved in the current browser only. There is no account, cloud sync, quote or reservation. Map pins are reference points for Bangkok, Kyoto and Singapore, not addresses for sample hotels. Other cities offer a link to OpenStreetMap. The published app does not claim working Gemini, vector search or generated itineraries. The public adapter drops incomplete or malformed catalog rows; raw data and local backend behavior are unchanged. Catalog rows with a missing or invalid rating are never recommended.

## Public deployment

The Vercel project uses repo root `vercel.json`. Git pushes to `main` deploy production; a feature branch can be smoke-tested first. Vite builds `frontend/dist`. Python 3.12 serves `/api/v1/travel/health`, `/locations/cities`, `/locations/areas`, and `/search/advanced` (under `/api/v1/travel`). The frontend uses same-origin requests in production. No secrets or external database are required for this read-only catalog. The serverless adapter deliberately excludes internal stats, sample safety/review narratives, and AI endpoints. No new Render service is used.

- Browser verification: `npm ci --prefix frontend`, then `STAYSENSE_TEST_URL=https://staysense-ai-wheat.vercel.app npm test`. Set `STAYSENSE_SCREENSHOTS` to a writable directory to capture evidence. The default browser channel is Chrome; set `STAYSENSE_CHROME_CHANNEL` to an installed alternative.
- Build: `npm run build`. The map and itinerary are lazy-loaded and map tiles are only requested when the user opens the map.
- Adapter tests: from the repository root, install `-r requirements.txt` plus `pytest` and `httpx`, then run `python -m pytest backend/tests/test_catalog_adapter.py`.
- Standalone snapshot without a Python host: run `python frontend/scripts/export_catalog.py` to refresh the snapshot from `backend/data/raw/hotels.csv`, then `VITE_CATALOG_SNAPSHOT=true npm run build`. Serve `frontend/dist` over HTTP. For the local snapshot browser suite, run `VITE_CATALOG_SNAPSHOT=true npm test` after that build.
- Smoke test before promotion: GET health, GET Kyoto neighborhoods, POST a Bangkok price-filtered search, then run the browser suite against the branch URL. Verify the same checks at the production alias after promotion.

## Photo credits

Original destination photography was resized into local WebP variants and displayed with a responsive crop. Links to source/author and Creative Commons licenses are visible in the product footer. The map uses OpenStreetMap tiles with attribution through Leaflet. The app still offers a city map link if embedded tiles are inaccessible.
