# Testing POST /api/v1/travel/analyze Endpoint

This document explains how to test the StaySense AI travel analysis API endpoint.

## Prerequisites

1. **Backend running**: Start the backend server from `backend/` directory
   ```powershell
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```

2. **Logs location**: Check `backend/logs/app.log` for execution logs

## API Endpoint Details

- **URL**: `http://127.0.0.1:8000/api/v1/travel/analyze`
- **Method**: POST
- **Content-Type**: application/json
- **Optional Header**: `x-api-key` (string)

### Request Body Schema

```json
{
  "query": "string (required) - Natural language travel query",
  "location": "string or null (optional) - Override detected location"
}
```

### Response Schema

```json
{
  "source": "fresh" or "cache",
  "data": {
    "area": "location name",
    "persona": "general|family|solo_female",
    "top_stays": [
      {
        "hotel": "hotel name",
        "score": "number",
        "safety": "number",
        "price": "number"
      }
    ],
    "insight": "AI-generated recommendation",
    "verdict": "Best option: ...",
    "details": {
      "hotels": [...],
      "reviews": [...],
      "safety": {...},
      "language": [...],
      "geo": {...}
    }
  }
}
```

---

## Testing Methods

### Method 1: Python Test Script (Recommended)

Run the comprehensive test suite:

```powershell
cd c:\Users\dell\stay-sense-ai\backend
python test_endpoint.py
```

**Output**:
- Console output with results
- Full test log saved to `backend/logs/test_results.log`
- Tests 5 different query scenarios

---

### Method 2: PowerShell (Single Request)

```powershell
$body = @{
    query = "safe stay for family near MG Road"
    location = "Bangalore"
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/travel/analyze" `
  -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body $body

$response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

---

### Method 3: CURL Commands (Windows PowerShell)

**Basic request:**
```powershell
curl -X POST http://127.0.0.1:8000/api/v1/travel/analyze `
  -H "Content-Type: application/json" `
  -d '{"query":"safe stay for family near MG Road","location":"Bangalore"}'
```

**With optional API key:**
```powershell
curl -X POST http://127.0.0.1:8000/api/v1/travel/analyze `
  -H "Content-Type: application/json" `
  -H "x-api-key: your-api-key" `
  -d '{"query":"safe stay for family near MG Road","location":"Bangalore"}'
```

---

### Method 4: Frontend Form

1. Start frontend: `npm run dev` in `frontend/` directory
2. Open `http://127.0.0.1:5173`
3. Enter query: "safe stay for family near MG Road"
4. Enter location: "Bangalore" (optional)
5. Click "Search"
6. Check `backend/logs/app.log` for backend logs

---

### Method 5: Batch Test Script (Windows)

Run all tests with curl:

```powershell
cd c:\Users\dell\stay-sense-ai\backend
.\test_endpoint.bat
```

---

## Query Examples

Try these queries to test different scenarios:

### Safe Stay (Family)
```json
{"query": "safe stay for family near MG Road", "location": "Bangalore"}
```

### Budget Traveler
```json
{"query": "cheap hotels in Delhi", "location": "Delhi"}
```

### Solo Female Traveler
```json
{"query": "safe stay for solo female in Mumbai", "location": "Mumbai"}
```

### Luxury Travel
```json
{"query": "luxury hotels with beach access in Goa", "location": "Goa"}
```

### No Location Override
```json
{"query": "best hotels in Kolkata", "location": null}
```

---

## Logs & Monitoring

### Backend Logs
- **Location**: `backend/logs/app.log`
- **Format**: JSON lines (one log per line)
- **Sample log entry**:
  ```json
  {"time":"2026-03-31 18:56:27,635","level":"INFO","message":"Processing query: safe stay for family|Bangalore"}
  ```

### Test Results Log
- **Location**: `backend/logs/test_results.log`
- **Created by**: `python test_endpoint.py`
- **Contains**: All test execution details

### Real-time Monitoring
```powershell
# Follow logs live (PowerShell)
Get-Content backend/logs/app.log -Wait
```

---

## Status Codes & Errors

| Status | Meaning |
|--------|---------|
| 200 | Success - insights returned |
| 400 | Bad request - query is empty or invalid |
| 401 | Unauthorized - invalid API key |
| 500 | Server error - check backend logs |

### Common Errors

1. **Connection refused**
   - Backend is not running
   - Fix: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`

2. **Empty query error**
   - Request body missing or has empty `query` field
   - Fix: Ensure `query` is not empty string

3. **Internal Server Error**
   - Check `backend/logs/app.log` for details
   - May indicate data file path issues

---

## Testing Checklist

- [ ] Backend running on port 8000
- [ ] Python test script runs without connection errors
- [ ] Test responses have status 200
- [ ] Response contains `data.top_stays` array (≥1 items)
- [ ] Log file created at `backend/logs/app.log`
- [ ] Frontend can send queries successfully
- [ ] API accepts optional `location` override
- [ ] Cache logs appear on second identical request

---

## Performance Notes

- First request: ~20-30s (loads AI models)
- Subsequent requests: <2s (from cache if available)
- Redis cache: Gracefully skipped if not available (runs in non-cache mode)

---
