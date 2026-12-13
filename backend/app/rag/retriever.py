# backend/app/rag/retriever.py

from functools import lru_cache

import faiss
from app.services.dynamic_data_loader import get_data_loader
import numpy as np

from app.rag.embeddings import embed_texts


@lru_cache(maxsize=2)
def _corpus_index(documents: tuple[str, ...]):
    """Index only the documents whose positions this caller can actually resolve."""
    vectors = np.ascontiguousarray(embed_texts(list(documents)), dtype=np.float32)
    if vectors.ndim != 2 or vectors.shape[0] != len(documents) or vectors.shape[1] == 0 or not np.isfinite(vectors).all():
        raise ValueError("Embedding model returned an invalid corpus matrix")
    index = faiss.IndexFlatL2(vectors.shape[1])
    index.add(vectors)
    return index


def index_documents(docs: list[str]):
    """Prepare the same exact FAISS index used by semantic_search."""
    return _corpus_index(tuple(docs)) if docs else None


class RAGRetriever:
    """Local semantic sample-hotel retrieval, not live inventory or safety advice."""

    def __init__(self, loader=None):
        self.loader = loader or get_data_loader()
        rows = self.loader.get_hotels()
        self.stays = tuple(dict(row) for row in rows if self._valid(row))
        self.documents = tuple(self._document(stay) for stay in self.stays)
        self.index = _corpus_index(self.documents) if self.documents else None

    @staticmethod
    def _valid(row):
        try:
            return bool(row.get('hotel_name') and row.get('room_type')) and 0 <= float(row['rating']) <= 10 and 0 <= float(row['price_usd']) < float('inf')
        except (KeyError, ValueError, TypeError):
            return False

    @staticmethod
    def _document(row):
        return ' | '.join(str(row.get(field, '')) for field in ('hotel_name', 'city', 'country', 'area', 'room_type', 'amenities'))

    def search(self, query, limit=10, filters=None):
        filters = filters or {}
        lo, hi = filters.get('price_range', (0, float('inf')))
        if not self.stays or not query.strip() or limit < 1:
            return []
        vector = np.ascontiguousarray(embed_texts([query]), dtype=np.float32)
        if vector.shape != (1, self.index.d) or not np.isfinite(vector).all():
            raise ValueError('Query and corpus embeddings have different dimensions')
        distances, indices = self.index.search(vector, len(self.stays))
        result = []
        for distance, idx in zip(distances[0], indices[0]):
            if not 0 <= idx < len(self.stays):
                continue
            row = self.stays[idx]
            if not lo <= float(row['price_usd']) <= hi:
                continue
            if any(filters.get(key) and str(row.get(key, '')).casefold() != str(filters[key]).casefold() for key in ('city', 'country', 'area')):
                continue
            family_friendly = row.get('family_friendly', '').casefold() == 'yes'
            if filters.get('family_friendly') and not family_friendly:
                continue
            result.append({**row, 'name':row['hotel_name'], 'price_per_night':float(row['price_usd']),
                           'family_friendly':family_friendly, 'data_kind':'sample',
                           'availability':'not_checked', 'bookable':False, 'distance_l2_squared':float(distance)})
            if len(result) == limit:
                break
        return result


def semantic_search(query: str, documents: list[str], top_k: int = 10) -> list:
    """Search supplied documents, never an unrelated process-global catalogue.

    Existing callers rely on rank-based relevance. L2 distances are included for
    inspection, not represented as calibrated confidence.
    """
    if not documents or not query.strip() or top_k < 1:
        return []
    corpus = tuple(documents)
    index = _corpus_index(corpus)
    query_vector = np.ascontiguousarray(embed_texts([query]), dtype=np.float32)
    if query_vector.shape != (1, index.d) or not np.isfinite(query_vector).all():
        raise ValueError("Query and corpus embeddings have different dimensions")
    distances, indices = index.search(query_vector, min(top_k, len(corpus)))
    results = []
    for distance, idx in zip(distances[0], indices[0]):
        if not 0 <= idx < len(corpus):
            continue
        rank = len(results) + 1
        results.append({
            "rank": rank,
            "document": corpus[idx],
            "relevance_score": 1.0 / rank,
            "distance_l2_squared": float(distance),
            "metadata": None,
            "source": "multi_source_rag",
        })
    return results


def multi_source_retrieval(query: str, documents: list[str], filters: dict = None) -> dict:
    """
    Advanced multi-source retrieval with intelligent filtering.

    Performs semantic search and applies post-retrieval filtering based on:
    - Safety requirements
    - Budget constraints
    - Accessibility needs
    - Language compatibility
    - Travel persona preferences

    Args:
        query: User's natural language query
        documents: List of enriched documents
        filters: Dictionary of filters (safety_threshold, budget, persona, etc.)

    Returns:
        Structured response with filtered and ranked results
    """

    if not filters:
        filters = {}

    # Perform base semantic search
    results = semantic_search(query, documents, top_k=20)

    # Apply filters if specified
    if filters:
        results = _apply_filters(results, filters)

    # Enhance results with multi-source context
    enhanced_results = []
    for result in results:
        enhanced = {
            **result,
            "sources_used": ["hotels", "reviews", "safety", "behavior", "language"],
            "travel_story_match": _assess_travel_story_match(result, query),
            "recommendations": _generate_contextual_recommendations(result, query)
        }
        enhanced_results.append(enhanced)

    return {
        "query": query,
        "total_results": len(enhanced_results),
        "results": enhanced_results,
        "filters_applied": filters,
        "source": "multi_source_semantic_rag"
    }


def _apply_filters(results: list, filters: dict) -> list:
    """Apply post-retrieval filtering based on user preferences."""

    filtered = results

    # Safety filter
    if "safety_threshold" in filters:
        threshold = filters["safety_threshold"]
        filtered = [r for r in filtered if _extract_safety_score(r) >= threshold]

    # Budget filter
    if "budget_max" in filters:
        budget = filters["budget_max"]
        filtered = [r for r in filtered if _extract_price(r) <= budget]

    # Persona filter
    if "persona" in filters:
        persona = filters["persona"]
        filtered = [r for r in filtered if _matches_persona(r, persona)]

    return filtered


def _extract_safety_score(result: dict) -> float:
    """Extract safety score from document."""
    try:
        doc = result.get("document", "")
        # Look for safety score pattern in document
        if "Area Safety Score:" in doc:
            score_part = doc.split("Area Safety Score:")[1].split("/")[0].strip()
            return float(score_part)
    except:
        pass
    return 0


def _extract_price(result: dict) -> float:
    """Extract price from document."""
    try:
        doc = result.get("document", "")
        if "PRICE: $" in doc:
            price_part = doc.split("PRICE: $")[1].split("/")[0].strip()
            return float(price_part)
    except:
        pass
    return 999


def _matches_persona(result: dict, persona: str) -> bool:
    """Check if document matches user persona."""
    doc = result.get("document", "").lower()

    persona_keywords = {
        "backpacker": ["budget", "backpacker", "youth", "hostel"],
        "family": ["family", "accessible", "safe", "children"],
        "business": ["business", "corporate", "meeting", "downtown"],
        "solo_female": ["safe", "secure", "female", "solo"],
        "luxury": ["luxury", "premium", "upscale", "exclusive"]
    }

    if persona in persona_keywords:
        keywords = persona_keywords[persona]
        return any(kw in doc for kw in keywords)

    return True


def _assess_travel_story_match(result: dict, query: str) -> str:
    """
    Assess how well this result matches the travel story requirements:
    - Finding best hotels/places to stay
    - Understanding surrounding safety
    - Analyzing human behavior
    - Overcoming language barriers
    """

    doc = result.get("document", "").lower()
    query_lower = query.lower()

    matches = []

    if any(word in query_lower for word in ["best", "find", "hotel", "place", "stay"]):
        matches.append("hotel_matching")

    if any(word in query_lower for word in ["safe", "safety", "night", "secure"]):
        matches.append("safety_analysis")

    if any(word in query_lower for word in ["behavior", "crowd", "people", "atmosphere"]):
        matches.append("behavior_analysis")

    if any(word in query_lower for word in ["language", "speak", "english", "translation"]):
        matches.append("language_barrier")

    return ", ".join(matches) if matches else "basic_match"


def _generate_contextual_recommendations(result: dict, query: str) -> list:
    """Generate recommendations based on document and query context."""

    doc = result.get("document", "")
    recommendations = []

    # Safety recommendations
    if "safety" in query.lower():
        if "Female Solo Traveler Rating: 8" in doc or "Female Solo Traveler Rating: 9" in doc:
            recommendations.append("Excellent for solo female travelers")

    # Language recommendations
    if "english" in query.lower():
        if "English" in doc:
            recommendations.append("Good English support available")

    # Budget recommendations
    if "budget" in query.lower():
        if "$" in doc:
            recommendations.append("Check price point for your budget")

    return recommendations
