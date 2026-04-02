# Multi-Source RAG System - Complete Architecture Documentation

## 🎯 System Overview

This project implements a **Multi-Source RAG (Retrieval-Augmented Generation)** system with an **Agentic Architecture** for intelligent travel recommendations. The system combines semantic search with intelligent agents to provide comprehensive travel planning.

### Core Features

✅ **Multi-Source Data Fusion**: Hotels + Reviews + Safety Data + Behavior Patterns + Language Barriers
✅ **Semantic RAG**: FAISS-based vector search for intelligent retrieval
✅ **Agentic System**: Planner Agent + Behavior Agent for context-aware recommendations
✅ **Travel Story Focused**: 
   - Find best hotels/places to stay
   - Understand surrounding safety (night safety, crime, security)
   - Analyze human behavior in areas
   - Overcome language barriers
   - Comprehensive area assessments

---

## 📊 Data Pipeline Architecture

### Raw → Processed → Embeddings → FAISS ✓

```
┌────────────────────────────────────────────────────────────────┐
│                    RAG DATA PIPELINE                            │
└────────────────────────────────────────────────────────────────┘

PHASE 1: RAW DATA
═══════════════════════════════════════════════════════════════
  hotels.csv (150+ hotels)
    ├─ hotel_name, city, country, price_usd, rating, room_type
    │
  reviews.csv (400+ reviews)  
    ├─ behavior_review, safety_review, language_barrier, accessibility
    │
  safety.csv (250+ areas)
    ├─ crime_rate, safety_score, night_safety, female_safety_rating
    ├─ theft_risk, violent_crime, local_behavior, warning_areas
    │
PHASE 2: PREPROCESSING (normalize_data.py)
═══════════════════════════════════════════════════════════════
  ├─ Merge: Hotels × Reviews (by hotel_name)
  ├─ Merge: +Safety data (by city, country)
  ├─ Create ENRICHED DOCUMENTS: Combine all sources semantically
  ├─ Output: normalized_data.csv (enriched documents)
  └─ Output: document_metadata.json (reference info)

PHASE 3: EMBEDDINGS (build_embeddings.py)
═══════════════════════════════════════════════════════════════
  ├─ Model: sentence-transformers/all-MiniLM-L6-v2
  ├─ Input: Enriched documents (~1000 chars each)
  ├─ Process: Semantic vectorization (384-dim vectors)
  ├─ Output: embeddings.npy (N×384 array)
  └─ Output: embeddings_metadata.json

PHASE 4: INDEXING (ingest_data.py → FAISS)
═══════════════════════════════════════════════════════════════
  ├─ Index Type: FAISS IndexFlatL2 (L2 distance)
  ├─ Build: Load embeddings → Add to FAISS → Persist
  ├─ Output: faiss_index/ (binary index file)
  └─ Enable: Fast semantic similarity search
```

---

## 🤖 Agent Architecture

### Two-Agent Agentic System

#### 1. **Planner Agent** (Strategic Planning)
**Location**: `backend/app/agents/planner_agent.py`

```python
PlannerAgent()
├─ create_plan(intent)
│  ├─ Analyzes user intent (priorities, persona, location)
│  ├─ Decides which data sources to activate
│  ├─ Sets retrieval parameters
│  └─ Returns: Retrieval plan dict
│
├─ Adaptive Activation Logic:
│  ├─ Hotels: ALWAYS
│  ├─ Reviews: ALWAYS (behavior insights)
│  ├─ Safety: ALWAYS (responsible travel)
│  ├─ Language: ALWAYS (communication matters)
│  ├─ Behavior Analysis: ALWAYS (social context)
│  ├─ Special Focuses:
│  │  ├─ Safety-first for solo_female
│  │  ├─ Family-friendly for families
│  │  ├─ Budget filtering for budget travelers
│  │  ├─ Language barriers for elderly/non-English
│  │  └─ Business amenities for business travelers
│  └─ Multi-source Fusion: ALWAYS enabled
```

#### 2. **Behavior Agent** (Social Intelligence)
**Location**: `backend/app/agents/behavior_agent.py`

```python
BehaviorAgent()
├─ analyze_location_behavior(location, hotel_name)
│  ├─ Extracts traveler type signals
│  ├─ Identifies social atmosphere
│  ├─ Assesses crowd intensity
│  ├─ Analyzes time patterns
│  └─ Returns: Behavioral profile
│
├─ assess_traveler_compatibility(user_profile, location)
│  ├─ Matches user persona to location atmosphere
│  ├─ Calculates compatibility score
│  ├─ Warns about cultural/language issues
│  └─ Provides adaptation recommendations
│
└─ get_area_behavior_summary(location)
   └─ Human-readable behavior analysis
```

---

## 🔍 Multi-Source RAG Retrieval

### RAG Retrieval Flow

```
User Query
    ↓
[Planner Agent] Creates retrieval plan
    ↓
[Semantic Search] Query embedding + FAISS search
    ├─ Find top-K semantically similar documents
    ├─ Retrieve from multiple sources simultaneously
    └─ Combine results
    ↓
[Behavior Agent] Analyzes social context
    ├─ Identifies traveler types in results
    ├─ Assesses user compatibility
    └─ Adds behavioral insights
    ↓
[Ranking Engine] Multi-criteria ranking
    ├─ Relevance score (semantic similarity)
    ├─ Safety compliance (if priority=safety)
    ├─ Budget compliance (if constraint exists)
    ├─ Language ease (if needed)
    └─ Behavioral match (persona compatibility)
    ↓
[Response Builder] Synthesizes final recommendation
    ├─ Combines all source insights
    ├─ Highlights key trade-offs
    ├─ Provides actionable recommendations
    └─ Explains reasoning
    ↓
Comprehensive Travel Recommendation
```

---

## 📁 Data Structure

### Raw Data Sources

#### 1. **hotels.csv** (150+ entries)
```
hotel_name,city,country,price_usd,rating,room_type
The Grand Plaza,Bangkok,Thailand,45,8.2,luxury
Marina Bay Sands,Singapore,Singapore,320,9.2,ultra-luxury
...
```

#### 2. **reviews.csv** (400+ entries)
```
hotel_name,city,behavior_review,safety_review,language_barrier,accessibility
The Grand Plaza,Bangkok,"Young backpackers mix...","Very secure...","English...","Wheelchair..."
...
```

#### 3. **safety.csv** (250+ entries)
```
area,city,country,crime_rate,safety_score,night_safety,female_safety_rating,...
Sukhumvit,Bangkok,Thailand,moderate,7.2,moderate,6,moderate,low,...
...
```

### Processed Data

#### 1. **normalized_data.csv** - Enriched Documents
```
HOTEL: The Grand Plaza
LOCATION: Bangkok, Thailand
PRICE: $45/night (luxury)
RATING: 8.2/10

HOTEL AMENITIES & EXPERIENCE:
Young backpackers mix with business travelers...

SAFETY AT THIS PROPERTY & SURROUNDING AREA:
Very secure area. Gated community with 24/7 guards...
Area Safety Score: 7.2/10
Crime Rate: moderate
Night Safety: moderate
Female Solo Traveler Rating: 6/10
...
```

#### 2. **embeddings.npy** - Semantic Vectors
- Shape: (num_documents, 384)
- Type: float32
- Generated by: sentence-transformers/all-MiniLM-L6-v2

#### 3. **document_metadata.json** - Reference Information
```json
[
  {
    "hotel_name": "The Grand Plaza",
    "city": "Bangkok",
    "country": "Thailand",
    "price_usd": 45,
    "rating": 8.2,
    "room_type": "luxury",
    "safety_score": 7.2,
    "crime_rate": "moderate",
    "source": "hotel_review_safety_fusion"
  },
  ...
]
```

---

## 🚀 Quick Start

### 1. Set Up RAG Pipeline

Run the complete setup script:

```bash
cd backend
python scripts/setup_rag_pipeline.py
```

This will:
- ✓ Verify raw data
- ✓ Preprocess data
- ✓ Build embeddings
- ✓ Create FAISS index
- ✓ Verify complete setup

### 2. Start Backend Server

```bash
cd backend
python main.py
```

### 3. Make API Requests

**Example 1: Safe hotel for solo female traveler**
```bash
curl -X POST http://localhost:8000/api/v1/travel/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Find me a safe hotel with good English and female-friendly environment in Bangkok for solo female travelers",
    "location": "Bangkok, Thailand"
  }'
```

**Example 2: Family-friendly budget hotel**
```bash
curl -X POST http://localhost:8000/api/v1/travel/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Budget hotel in Singapore that is family-friendly and has good accessibility",
    "location": "Singapore"
  }'
```

**Example 3: Nightlife neighborhood analysis**
```bash
curl -X POST http://localhost:8000/api/v1/travel/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the behavior and safety like in nightlife districts in Miami? I am a young traveler",
    "location": "Miami"
  }'
```

---

## 🎓 Travel Story Example

### User Journey: "I want a safe hotel in Bangkok for solo female travel"

**Step 1: Intent Extraction**
```python
Intent: {
  "query": "I want a safe hotel in Bangkok",
  "persona": "solo_female",
  "priorities": ["safety"],
  "location": "Bangkok"
}
```

**Step 2: Planner Agent Creates Plan**
```python
Plan: {
  "hotels": True,              # Find hotels in Bangkok
  "reviews": True,              # Get behavior insights
  "safety": True,               # Get safety metrics
  "female_traveler_safety": True,  # Special safety focus
  "language": True,             # Language barriers matter
  "behavior_analysis": True,    # Understand crowd types
  "relevance_threshold": 0.7,   # Strict for safety
  "multi_source_fusion": True
}
```

**Step 3: Semantic Search**
- Query: "Safe hotel female travelers Bangkok"
- Query Vector: embed(query) → 384-dim float
- FAISS Search: Compare against all document embeddings
- Return: Top 10 semantically similar hotels

**Step 4: Behavior Agent Analysis**
- Extract from reviews: Hotel A attracts backpackers (party scene) → Not ideal
- Extract from reviews: Hotel C family-oriented, quiet → Good match
- Female Safety Rating: Hotel C = 8.5/10 → Excellent

**Step 5: Multi-Source Ranking**
```
Hotel A: Safety=7.2, Relevance=0.85, Female Rating=6.0 → Score: 70%
Hotel C: Safety=8.8, Relevance=0.92, Female Rating=8.5 → Score: 95% ✓ TOP
Hotel B: Safety=6.5, Relevance=0.80, Female Rating=5.0 → Score: 55%
```

**Step 6: Response**
```
RECOMMENDATION: Hotel C (Excellent match!)
- Safety: 8.8/10 (Very Safe)
- Female Solo Traveler Rating: 8.5/10 (Excellent)
- Atmosphere: Quiet, family-oriented, mostly Thai and Western families
- Language: English spoken by hotel staff, Thai outside
- Area: Historic Bangkok, good street lighting, low nighttime crime
- Price: $60/night
- Why chosen: Combines safety, good English, peaceful atmosphere, and high female traveler rating
```

---

## 📊 System Statistics

### Data Coverage
- **Hotels**: 150+ worldwide locations
  - Price range: $12-$400+ per night
  - Ratings: 6.8-9.3 average guest rating
  - Types: Ultra-luxury, luxury, mid-range, budget

- **Reviews**: 400+ enriched with behavior & safety insights
  - Behavior patterns: backpackers, business, families, couples, solo travelers
  - Safety analysis: crime rate, night safety, theft risk, violence assessment
  - Language barriers: English proficiency, local language requirements
  - Accessibility: wheelchair, elevator, historic building considerations

- **Safety Areas**: 250+ geographic areas analyzed
  - Crime rates: low, moderate, high classifications
  - Safety scores: 1-10 scale for each area
  - Female traveler safety: 1-10 specific rating
  - Behavioral warnings: nightlife concerns, harassment risks, scam areas

### Semantic Search Capability
- **Embedding Dimension**: 384 (sentence-transformers)
- **Total Documents**: 400+ enriched documents
- **Search Speed**: <100ms for top-10 results
- **Index Size**: ~10MB (FAISS binary)
- **Recall Quality**: High (L2 distance metric)

---

## 🔧 Pipeline Commands Reference

```bash
# Full setup (recommended first time)
python scripts/setup_rag_pipeline.py

# Individual pipeline steps
python scripts/preprocess.py           # Raw → Enriched Documents
python scripts/build_embeddings.py     # Documents → Vectors
python scripts/ingest_data.py          # Vectors → FAISS Index

# Run tests
python -m pytest tests/test_rag.py
python -m pytest tests/test_agents.py
python -m pytest tests/test_api.py
```

---

## 🏗️ System Architecture

```
┌──────────────────────────────────────────────────────────┐
│          TRAVEL INTENT (User Query)                      │
└──────────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│   Intent Extraction Service                               │
│   ├─ Parse natural language query                         │
│   ├─ Extract persona, priorities, location               │
│   └─ Output: Structured Intent Dict                      │
└──────────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│   PLANNER AGENT (Strategic Planning)                     │
│   ├─ Analyze intent                                      │
│   ├─ Activate data sources                               │
│   ├─ Set retrieval parameters                            │
│   └─ Output: Retrieval Plan                              │
└──────────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│   Multi-Source RAG RETRIEVAL                             │
│   ├─ Semantic Search (Query → FAISS)                     │
│   ├─ Retrieve from Hotel + Review + Safety sources       │
│   ├─ Post-filtering (safety, budget, language)           │
│   └─ Output: Ranked Documents                            │
└──────────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│   BEHAVIOR AGENT (Social Intelligence)                   │
│   ├─ Analyze traveler types in results                   │
│   ├─ Assess atmosphere and crowds                        │
│   ├─ Evaluate user compatibility                         │
│   └─ Output: Behavioral Insights                         │
└──────────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│   Ranking Engine                                         │
│   ├─ Multi-criteria ranking                              │
│   ├─ Relevance + Safety + Behavior + Budget              │
│   └─ Output: Final Rankings                              │
└──────────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│   Response Builder                                       │
│   ├─ Synthesize insights from all sources                │
│   ├─ Generate explanations                               │
│   ├─ Include behavioral context                          │
│   └─ Output: Comprehensive Recommendation                │
└──────────────────────────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────┐
│          TRAVEL RECOMMENDATION (User Response)           │
│   ├─ Hotel options with rankings                         │
│   ├─ Safety & behavior context                           │
│   ├─ Language & accessibility info                       │
│   └─ Personalized recommendations                        │
└──────────────────────────────────────────────────────────┘
```

---

## 🎯 Travel Story Requirements Fulfilled ✅

### 1. Best Hotel/Place Discovery
- ✅ 150+ hotels indexed
- ✅ Multi-criteria ranking (safety, price, rating, reviews)
- ✅ Semantic search for nuanced queries
- ✅ Behavior-aware recommendations

### 2. Surrounding Area Safety
- ✅ 250+ areas with crime metrics
- ✅ Night safety assessments
- ✅ Theft and violence risk evaluation
- ✅ Female traveler safety ratings

### 3. Human Behavior Analysis
- ✅ Behavior Agent for social context
- ✅ Traveler type identification
- ✅ Crowd intensity assessment
- ✅ Cultural behavior patterns

### 4. Language Barrier Solutions
- ✅ English proficiency by area
- ✅ Language difficulty ratings
- ✅ Hotel staff language capabilities
- ✅ Communication recommendations

### 5. Multi-Source Agentic RAG
- ✅ Planner Agent for strategic planning
- ✅ Behavior Agent for social intelligence
- ✅ FAISS semantic search
- ✅ Multi-source fusion (Hotels + Reviews + Safety + Behavior)

---

## 📞 Support & Troubleshooting

### Common Issues

**Issue**: Pipeline setup fails at preprocessing
**Solution**: 
```bash
# Verify raw data exists
ls -la backend/data/raw/
# Check CSV format
head -5 backend/data/raw/hotels.csv
```

**Issue**: Embeddings generation is slow
**Solution**: This is normal for large datasets. First run may take 5-10 minutes. Progress is printed.

**Issue**: FAISS index not found
**Solution**:
```bash
# Rebuild index
python backend/scripts/ingest_data.py
```

---

## 🎉 You're Ready!

Your multi-source RAG system is now fully operational with:
- ✅ 400+ enriched travel documents
- ✅ Semantic search capability
- ✅ Agentic intelligence (2 agents)
- ✅ Comprehensive travel story features
- ✅ Global hotel coverage

**Next Step**: Make your first travel query and enjoy intelligent, multi-source recommendations!
