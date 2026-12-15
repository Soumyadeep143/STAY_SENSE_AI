# 🌍 StaySense AI - Travel Intelligence Platform

**Intelligent travel recommendations powered by Multi-Agent LLM, RAG, and Gemini AI**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Node.js 18+](https://img.shields.io/badge/Node.js-18%2B-green.svg)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104%2B-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18%2B-blue.svg)](https://react.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Table of Contents

- [Features](#-features)
- [Quick Start](#-quick-start)
- [Architecture](#-architecture)
- [API Endpoints](#-api-endpoints)
- [Frontend Integration](#-frontend-integration)
- [Configuration](#-configuration)
- [Development](#-development)
- [Testing](#-testing)
- [Deployment](#-deployment)
- [Troubleshooting](#-troubleshooting)

---

## ✨ Features

### 💰 Budget-first planning (deterministic, shipped)
- **Budget engine**: transport, stay, food, local travel and entry fees added up in
  integer paise, with a 10 per cent contingency, on the server. No language model
  touches the arithmetic.
- **Four feasibility states**: within budget, tight, over budget with adjustments,
  not feasible, decided by the numbers and never softened.
- **Provenance on every line**: amount, currency, basis, source URL, the date the
  source was read, and a status of published tariff, dated listing or estimate.
- **Scenario A**: Bengaluru to Manali on Rs 5,000 for two over three days is
  answered as not feasible, Rs 12,490 short, with alternatives that do fit. See
  [BUDGET_ENGINE.md](BUDGET_ENGINE.md).

### 🤖 Multi-Agent Intelligence
- **Planner Agent**: Strategic planning, intent analysis & tool orchestration
- **Behavior Agent**: Human behavior analysis & compatibility matching
- **Tool Router**: Dynamic tool selection based on query intent

### 📚 Advanced RAG Pipeline
- **FAISS Vector Search**: Semantic search across 400+ documents (<100ms)
- **Multi-Source Fusion**: Combines hotels, reviews, and safety data
- **Dynamic Data Loading**: Auto-refresh from CSV files when updated
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2 (384-dim vectors)

### 🌐 Comprehensive Travel Data
- **290 Hotels** across 34 countries
- **385 Reviews** with behavioral insights
- **267 Safety Records** with crime rates and female safety ratings
- **Real-time Filtering**: By price, rating, amenities, safety, language

### 💾 Caching & Performance
- **Redis Integration**: 1-hour cache for search results
- **In-Memory Processing**: <35ms average response time
- **Optimized Indexing**: FAISS for fast vector similarity

### 🔐 Security & Reliability
- **CORS Support**: Multi-origin configuration
- **Error Handling**: Graceful degradation when Gemini unavailable
- **Input Validation**: Pydantic models for all requests
- **Structured Logging**: Centralized logging to backend/logs/

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Redis (local or cloud)
- Google API Key (for Gemini access)
- 5-10 minutes

### Backend Setup

```bash
# 1. Clone repository
git clone <repo-url>
cd stay-sense-ai

# 2. Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows
source .venv/bin/activate      # macOS/Linux

# 3. Install dependencies
pip install -r backend/requirements.txt

# 4. Configure environment
copy .env.example .env
# Edit .env with your credentials:
# - GOOGLE_API_KEY=<your-key>
# - GEMINI_MODEL=gemini-2.5-flash
# - REDIS_URL=redis://localhost:6379

# 5. Start backend
cd backend
python run_complete_system.py
```

**Backend starts at:** http://localhost:8000

### Frontend Setup

```bash
# 1. Open new terminal
cd frontend

# 2. Install dependencies
npm install

# 3. Start development server
npm run dev
```

**Frontend starts at:** http://localhost:5173

### Run Full System

```bash
# From root directory
./start-complete-system.sh      # macOS/Linux
.\start-complete-system.bat     # Windows
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                          FRONTEND (React/Vite)                  │
│                  - Location-aware search interface              │
│                  - Real-time hotel recommendations              │
│                  - Interactive map integration                  │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTP/CORS
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI/Uvicorn)                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ API Router v1                                            │   │
│  │ - /agents/* (LangChain agents)                           │   │
│  │ - /travel/* (Travel recommendations)                     │   │
│  │ - /health, / (status endpoints)                          │   │
│  └──────────────────────┬───────────────────────────────────┘   │
│                         │                                        │
│  ┌──────────────────────▼───────────────────────────────────┐   │
│  │ Multi-Agent System                                       │   │
│  │ ┌─────────────────┐  ┌──────────────────────────────┐   │   │
│  │ │ Planner Agent   │  │ Behavior Agent              │   │   │
│  │ │ - Tool Calling  │  │ - Compatibility Analysis    │   │   │
│  │ │ - Intent Parse  │  │ - Profile Mapping           │   │   │
│  │ └─────────────────┘  └──────────────────────────────┘   │   │
│  └──────────────────────┬───────────────────────────────────┘   │
│                         │                                        │
│  ┌──────────────────────▼───────────────────────────────────┐   │
│  │ RAG Pipeline                                             │   │
│  │ ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │   │
│  │ │ FAISS Index  │  │ Embeddings   │  │ Retriever    │   │   │
│  │ │ (290 vectors)│  │ (384-dim)    │  │ (Top-K)      │   │   │
│  │ └──────────────┘  └──────────────┘  └──────────────┘   │   │
│  └──────────────────────┬───────────────────────────────────┘   │
│                         │                                        │
│  ┌──────────────────────▼───────────────────────────────────┐   │
│  │ Data Services                                            │   │
│  │ ┌──────────────────┐  ┌──────────────────────────────┐   │   │
│  │ │ Dynamic Loader   │  │ Cache Service (Redis)       │   │   │
│  │ │ - 290 Hotels     │  │ - 1-hour TTL                │   │   │
│  │ │ - 385 Reviews    │  │ - <35ms response            │   │   │
│  │ │ - 267 Safety     │  │                              │   │   │
│  │ └──────────────────┘  └──────────────────────────────┘   │   │
│  └──────────────────┬──────────────────────────────────────┘   │
└─────────────────────┼──────────────────────────────────────────┘
                      │
        ┌─────────────┼─────────────┐
        ▼             ▼             ▼
    ┌────────┐  ┌──────────┐  ┌──────────┐
    │Redis   │  │CSV Data  │  │Gemini AI │
    │Cache   │  │Files     │  │API       │
    └────────┘  └──────────┘  └──────────┘
```

---

## 📡 API Endpoints

### Base URL
- **Development**: `http://localhost:8000`
- **Production**: `https://api.staysense.ai`

### System Endpoints

#### GET `/`
Returns system information and operational status
```bash
curl http://localhost:8000/
```
**Response:**
```json
{
  "message": "StaySense AI - Travel Intelligence Platform",
  "status": "operational",
  "version": "1.0.0",
  "agents": ["PlannerAgent", "BehaviorAgent"],
  "features": [
    "Multi-source RAG (Hotels + Reviews + Safety)",
    "LangChain tool-calling agents",
    "Semantic vector search (FAISS)",
    "Gemini AI integration",
    "Dynamic data loading",
    "Redis caching"
  ]
}
```

#### GET `/health`
Health check endpoint
```bash
curl http://localhost:8000/health
```

---

### Agent Endpoints

#### POST `/api/v1/agents/query`
Query agents with natural language
```bash
curl -X POST "http://localhost:8000/api/v1/agents/query?query=Safe+hotel+in+Bangkok&persona=solo_female&use_behavior=true"
```
**Query Parameters:**
- `query` (string, required): Natural language travel query
- `persona` (string): Traveler type - solo, solo_female, family, business, backpacker
- `use_behavior` (boolean): Include behavior analysis

**Response:**
```json
{
  "status": "success",
  "query_result": {...},
  "behavior_analysis": {...}
}
```

---

#### GET `/api/v1/agents/status`
Check agent system status
```bash
curl http://localhost:8000/api/v1/agents/status
```

---

#### POST `/api/v1/agents/planner/analyze`
Get planner agent analysis
```bash
curl -X POST "http://localhost:8000/api/v1/agents/planner/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "safe stay near MG Road",
    "persona": "family",
    "budget": "medium",
    "city": "Bangalore"
  }'
```

**Request Body:**
```json
{
  "query": "string",
  "persona": "string",
  "budget": "budget|medium|luxury",
  "country": "string (optional)",
  "city": "string (optional)",
  "area": "string (optional)"
}
```

---

#### POST `/api/v1/agents/behavior/analyze`
Get behavior compatibility analysis
```bash
curl -X POST "http://localhost:8000/api/v1/agents/behavior/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "location": "Mumbai",
    "persona": "solo_female"
  }'
```

**Request Body:**
```json
{
  "location": "string",
  "hotel": "string (optional)",
  "persona": "string"
}
```

---

#### POST `/api/v1/agents/recommendations/advanced`
Get advanced recommendations with all filters
```bash
curl -X POST "http://localhost:8000/api/v1/agents/recommendations/advanced" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "luxury stay safe for solo female",
    "persona": "solo_female",
    "budget": "luxury",
    "priority_safety": true,
    "city": "Mumbai"
  }'
```

---

### Travel Endpoints

#### GET `/api/v1/travel/stats`
Get system statistics
```bash
curl http://localhost:8000/api/v1/travel/stats
```

**Response:**
```json
{
  "status": "ok",
  "data_stats": {
    "hotels": {"count": 290, "last_updated": 1712079543, "filepath": "..."},
    "reviews": {"count": 385, "last_updated": 1712079543, "filepath": "..."},
    "safety": {"count": 267, "last_updated": 1712079543, "filepath": "..."},
    "countries": 34,
    "cities": 25,
    "areas": 50
  }
}
```

---

#### POST `/api/v1/travel/search/advanced`
Advanced hotel search with comprehensive filters
```bash
curl -X POST "http://localhost:8000/api/v1/travel/search/advanced" \
  -H "Content-Type: application/json" \
  -d '{
    "country": "Thailand",
    "city": "Bangkok",
    "min_price": 20,
    "max_price": 100,
    "min_rating": 7.0,
    "room_type": "mid-range",
    "english_friendly": true,
    "solo_female_safe": true,
    "family_friendly": true
  }'
```

**Request Body:**
```json
{
  "country": "string (optional)",
  "city": "string (optional)",
  "area": "string (optional)",
  "min_price": "number (optional)",
  "max_price": "number (optional)",
  "min_rating": "number (optional)",
  "room_type": "string (optional)",
  "english_friendly": "boolean (optional)",
  "solo_female_safe": "boolean (optional)",
  "family_friendly": "boolean (optional)"
}
```

**Response:**
```json
{
  "status": "success",
  "total_results": 12,
  "returned": 12,
  "filters": {...},
  "hotels": [
    {
      "hotel_name": "The Grand Plaza",
      "city": "Bangkok",
      "country": "Thailand",
      "price_usd": 45,
      "rating": 8.2,
      "area_safety": {...},
      "reviews_count": 5,
      "amenities": "Pool WiFi Restaurant"
    }
  ]
}
```

---

#### GET `/api/v1/travel/recommendations/{country}/{city}`
Get city-specific recommendations
```bash
curl "http://localhost:8000/api/v1/travel/recommendations/Thailand/Bangkok?min_price=20&max_price=100&solo_female=true"
```

**Path Parameters:**
- `country` (string): Country name
- `city` (string): City name

**Query Parameters:**
- `min_price` (number): Minimum price
- `max_price` (number): Maximum price
- `solo_female` (boolean): Filter for solo female travelers
- `family` (boolean): Filter for families

**Response:**
```json
{
  "status": "success",
  "city": "Bangkok",
  "country": "Thailand",
  "hotels_found": 5,
  "hotels": [...],
  "city_safety_overview": {
    "areas": 3,
    "average_safety": 7.5,
    "areas_data": [...]
  }
}
```

---

#### GET `/api/v1/travel/area/{country}/{city}/{area}`
Get specific area details
```bash
curl "http://localhost:8000/api/v1/travel/area/Thailand/Bangkok/Sukhumvit"
```

**Response:**
```json
{
  "status": "success",
  "location": {
    "area": "Sukhumvit",
    "city": "Bangkok",
    "country": "Thailand"
  },
  "hotels": [...],
  "safety_info": {
    "crime_rate": "moderate",
    "safety_score": 7.2,
    "night_safety": "moderate",
    "female_safety_rating": 6
  }
}
```

---

#### GET `/api/v1/travel/locations/countries`
Get all available countries
```bash
curl http://localhost:8000/api/v1/travel/locations/countries
```

---

#### GET `/api/v1/travel/locations/cities`
Get all available cities (optionally filtered by country)
```bash
curl "http://localhost:8000/api/v1/travel/locations/cities?country=Thailand"
```

---

#### GET `/api/v1/travel/locations/areas`
Get all available areas (optionally filtered)
```bash
curl "http://localhost:8000/api/v1/travel/locations/areas?country=Thailand&city=Bangkok"
```

---

#### GET `/api/v1/travel/hotels/comparison`
Compare multiple hotels
```bash
curl "http://localhost:8000/api/v1/travel/hotels/comparison?hotel_ids=The+Grand+Plaza,Tropical+Inn,Le+Marais+Boutique"
```

**Query Parameters:**
- `hotel_ids` (array of strings): Hotel names to compare

**Response:**
```json
{
  "status": "success",
  "comparison": [...],
  "comparison_metrics": {
    "price_range": "$12-$200",
    "avg_rating": 7.8,
    "best_for_families": "Le Marais Boutique"
  }
}
```

---

#### POST `/api/v1/travel/analyze`
Travel query analysis with fallback search
```bash
curl -X POST "http://localhost:8000/api/v1/travel/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "safe stay for family near MG Road",
    "parameters": {
      "city": "Bangalore",
      "travel_type": "family",
      "safety_priority": 8
    }
  }'
```

---

## 🎨 Frontend Integration

### Technology Stack
- **Framework**: React 18+ with Vite
- **Styling**: CSS/Tailwind CSS
- **State Management**: React Hooks
- **HTTP Client**: Fetch API
- **Build Tool**: Vite

### Key Components

#### SearchInterface
Main search component with location autocomplete
```jsx
<SearchInterface
  onSearch={(query, filters) => fetchHotels(query, filters)}
  personas={['solo', 'solo_female', 'family', 'business']}
  budgets={['budget', 'medium', 'luxury']}
/>
```

#### HotelCard
Individual hotel display with details
```jsx
<HotelCard
  hotel={hotel}
  onSelect={(hotel) => showDetails(hotel)}
  showSafety={true}
  showReviews={true}
/>
```

#### Map Integration
Interactive map with hotel markers (Google Maps)
```jsx
<HotelMap
  hotels={hotels}
  onMarkerClick={(hotel) => showDetails(hotel)}
  center={{lat: 13.0827, lng: 80.2707}}
/>
```

#### Filters Panel
Advanced filtering options
```jsx
<FiltersPanel
  filters={{
    minPrice: 20,
    maxPrice: 200,
    rating: 7.0,
    amenities: ['WiFi', 'Pool'],
    languages: ['English'],
    safety: true
  }}
  onChange={(filters) => applyFilters(filters)}
/>
```

### API Integration Example

```javascript
// Fetch hotels with filters
async function fetchHotels(query, filters) {
  const response = await fetch('http://localhost:8000/api/v1/travel/search/advanced', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*'
    },
    body: JSON.stringify({
      country: filters.country,
      city: filters.city,
      min_price: filters.minPrice,
      max_price: filters.maxPrice,
      min_rating: filters.rating,
      english_friendly: filters.english,
      solo_female_safe: filters.soloFemale,
      family_friendly: filters.family
    })
  });
  
  const data = await response.json();
  return data.hotels;
}

// Query agents
async function queryAgents(query, persona) {
  const response = await fetch(
    `http://localhost:8000/api/v1/agents/query?query=${query}&persona=${persona}`,
    { method: 'POST' }
  );
  
  const data = await response.json();
  return data;
}
```

### Frontend Features
- 🔍 Real-time search suggestions
- 📍 Location autocomplete
- 🗺️ Interactive hotel map
- ⭐ Rating filters
- 💰 Price range selection
- 🏠 Amenity filters
- 👥 Traveler type selection
- 🔒 Safety information display
- 📱 Responsive design
- ⚡ Progressive loading

---

## ⚙️ Configuration

### Environment Variables

Create `.env` file from `.env.example`:

```bash
# App
DEBUG=True

# Google API
GOOGLE_API_KEY=<your-api-key>
GEMINI_API_KEY=<your-gemini-key>  # Optional, defaults to GOOGLE_API_KEY
GOOGLE_APPLICATION_CREDENTIALS=<path-to-json>

# Gemini Model Selection (important!)
# Options: gemini-2.5-flash (recommended), gemini-pro, gemini-1.5-pro
GEMINI_MODEL=gemini-2.5-flash

# Redis
REDIS_URL=redis://localhost:6379

# Embeddings
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# CORS
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Frontend
VITE_API_URL=http://localhost:8000
```

### Database Configuration
- **Type**: CSV-based (no SQL setup needed)
- **Data Location**: `backend/data/raw/`
- **Files**:
  - `hotels.csv`: 290 hotels
  - `reviews.csv`: 385 reviews/insights
  - `safety.csv`: 267 safety records

### Cache Configuration
- **Type**: Redis (optional, works with in-memory fallback)
- **Default**: `redis://localhost:6379`
- **TTL**: 1 hour for search results

---

## 👨‍💻 Development

### Backend Development

```bash
# Install dev dependencies
pip install -r backend/requirements.txt[dev]

# Run tests
pytest backend/tests/

# Run with auto-reload
uvicorn app.main:app --reload --port 8000

# Check code quality
pylint backend/app/
black --check backend/app/
```

### Frontend Development

```bash
# Install dependencies
cd frontend && npm install

# Development server with HMR
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint and format
npm run lint
npm run format
```

### Project Structure

```
stay-sense-ai/
├── backend/
│   ├── app/
│   │   ├── agents/           # LangChain agents
│   │   ├── api/v1/           # API endpoints
│   │   ├── core/             # Config, logger, constants
│   │   ├── db/               # Cache, session, redis
│   │   ├── middleware/       # Error handling, logging
│   │   ├── models/           # Pydantic models
│   │   ├── rag/              # RAG pipeline (embeddings, retriever)
│   │   ├── services/         # Business logic
│   │   ├── tools/            # Agent tools
│   │   └── main.py           # FastAPI app
│   ├── data/
│   │   ├── raw/              # CSV data files
│   │   └── processed/        # FAISS indices, embeddings
│   ├── logs/                 # Application logs
│   ├── tests/                # Unit & integration tests
│   ├── requirements.txt      # Python dependencies
│   └── run_complete_system.py
│
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── services/         # API clients
│   │   ├── styles/           # CSS files
│   │   ├── utils/            # Utility functions
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── public/               # Static assets
│   ├── package.json
│   └── vite.config.js
│
├── infra/
│   ├── docker-compose.yml
│   ├── docker/               # Dockerfiles
│   └── terraform/            # IaC templates
│
├── .env.example
├── .gitignore
└── README.md
```

---

## 🧪 Testing

### Run Backend Tests

```bash
# All tests
cd backend && pytest

# Specific test file
pytest tests/test_api.py -v

# With coverage
pytest --cov=app tests/

# E2E tests
pytest tests/test_e2e.py -v
```

### Run API Tests

```bash
# Using the test endpoint script
cd backend && .\test_endpoint.bat    # Windows
cd backend && ./test_endpoint.sh      # macOS/Linux

# Expected result: 16/16 tests passing
```

### Test Metrics
- **Total Tests**: 16 API endpoints
- **Success Rate**: 100% (all passing)
- **Average Response Time**: ~35ms
- **Coverage**: All CRUD operations

---

## 🚢 Deployment

### Docker Deployment

```bash
# Build backend image
docker build -f infra/docker/backend.Dockerfile -t staysense-backend .

# Build frontend image
docker build -f infra/docker/frontend.Dockerfile -t staysense-frontend .

# Run both with compose
docker-compose -f infra/docker-compose.yml up -d
```

### Production Checklist

- [ ] Set `DEBUG=False` in `.env`
- [ ] Configure `GEMINI_MODEL` to available model for your API key
- [ ] Set `CORS_ORIGINS` to your production domain
- [ ] Configure Redis for production
- [ ] Set up SSL/TLS certificates
- [ ] Configure logging to persistent storage
- [ ] Run full test suite (16/16 passing)
- [ ] Set up monitoring and alerting
- [ ] Document API for external users

### Environment: Production

```bash
ENVIRONMENT=production
DEBUG=False
LOG_LEVEL=INFO
GEMINI_MODEL=gemini-2.5-flash
REDIS_URL=redis://<production-redis>:6379
CORS_ORIGINS=https://yourdomain.com
```

---

## 🐛 Troubleshooting

### Issue: Backend won't start

**Error**: `'await' outside async function` or `TypeError: object NoneType can't be used in 'await' expression`

**Solution**:
```bash
# Update code to latest version (already fixed)
git pull origin main
pip install -r backend/requirements.txt

# Restart backend
python run_complete_system.py
```

---

### Issue: Gemini API returns 404

**Error**: `models/gemini-1.5-flash is not found for API version v1beta`

**Solution**:
```bash
# Update .env
GEMINI_MODEL=gemini-2.5-flash

# Restart backend
python run_complete_system.py
```

---

### Issue: Redis connection refused

**Error**: `ConnectionRefusedError: [Errno 111] Connection refused`

**Solution**:
```bash
# Start Redis (if local)
redis-server

# Or update configuration
REDIS_URL=redis://localhost:6380  # If different port
```

---

### Issue: Frontend can't reach backend

**Error**: `CORS error` or `Failed to fetch`

**Solution**:
```javascript
// frontend/vite.config.js
export default {
  server: {
    proxy: {
      '/api': 'http://localhost:8000'
    }
  }
}

// Or update CORS_ORIGINS in backend/.env
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

---

### Issue: Slow searches

**Cause**: FAISS index not built or Redis not connected

**Solution**:
```bash
# Rebuild FAISS index
cd backend && python scripts/setup_rag_pipeline.py

# Check Redis connection
redis-cli ping  # Should return PONG
```

---

## 📊 Performance Benchmarks

| Operation | Time | Notes |
|-----------|------|-------|
| Hotel Search | 6-10ms | FAISS semantic search |
| Agent Query | 150-300ms | LLM inference included |
| City Recommendations | 8ms | Pre-indexed data |
| Area Details | 0-2ms | In-memory retrieval |
| Hotel Comparison | 9ms | Multi-object merge |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m 'Add feature: my-feature'`
4. Push to branch: `git push origin feature/my-feature`
5. Open a Pull Request

### Code Style
- Backend: PEP 8, Black formatter
- Frontend: Prettier, ESLint
- Commit messages: Conventional Commits

---


---

## 🙏 Acknowledgments

- **LangChain**: Multi-agent orchestration
- **Google Gemini**: AI reasoning and insights
- **FAISS**: Vector similarity search
- **React/Vite**: Frontend development
- **FastAPI**: Backend framework

---

## 📈 Roadmap

- [x] Multi-agent system
- [x] RAG pipeline
- [x] Gemini AI integration
- [x] Frontend React/Vite
- [ ] Mobile app (React Native)
- [ ] Multi-language support
- [ ] User preferences learning
- [ ] Real-time price tracking
- [ ] Social review integration
- [ ] Weather/Climate data

---

**Last Updated**: April 2, 2026  
**Version**: 1.0.0  
**Status**: Production Ready ✅
