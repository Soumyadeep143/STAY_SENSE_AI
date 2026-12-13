# StaySense architecture

```
Browser (React + Vite) -> same-origin catalog API (FastAPI / api/index.py)
                     -> localStorage (itinerary, recent searches)
                     -> Leaflet + OSM tiles (optional, on user action)
Catalog API          -> existing DynamicDataLoader and FastAPI handlers
                     -> read-only sample CSV and checksum-bound provenance manifest
Live status route    -> explicit unconfigured result; no sample fallthrough
```

- `/api/v1/travel/catalog/source` returns sample attribution independent of bookings. Search returns the same source object and samples with `data_kind: sample`, `availability: not_checked`, `bookable: false`. Sample responses never claim provider availability. `GET /api/v1/travel/live/status` is a separate `503` readiness result, not a search simulation. Catalog health remains available independently and validates the packaged CSV hash on cold start.
- `backend/data/raw/catalog-source.json` names the immutable Git source. When authorized sample data changes, update the provenance to the verified source and checksum; `python frontend/scripts/export_catalog.py` copies the manifest and rejects inconsistent input. A bundled snapshot is opt-in for an offline build, not a production failure fallback.
- Requests have a bounded client timeout and abort on route switch. A catalog rate limit reads numeric or HTTP date `Retry-After`; the UI disables retry through that period and makes no automatic network retry. Map tiles are separate; the external city search link remains available if tiles are missing.
- No SQL schema, queue or worker in the public deployment. Browser storage is not a backup or sync system. Full legacy FastAPI code still exists but is not served by the adapter. The old FAISS and agent suite failures are documented, not routed through a placeholder.
- Vercel builds React and Python 3.12 from the same repo and release SHA. GitHub `main` pushes deploy automatically. Keep credentials server-side and separate from the sample API if a provider is ever contracted. Follow DEPLOYMENT_REPORT.md to verify a release or revert via Git.

## Local RAG integrity repair (not deployed)

The optional local RAG router remains separate from the public catalog. It rebuilds an exact L2 FAISS index in memory from the approved sample rows/ supplied documents using the existing MiniLM model. It uses no standalone binary of uncertain document lineage, limits the index cache to two exact document corpora and refuses malformed embedding matrices. The offline builder remains separate and writes atomically only after validation and read-back. An unconfigured Gemini recommendation request returns 503 instead of implying the agents ran; authenticated upstream success still needs real credentials and is not verified.
