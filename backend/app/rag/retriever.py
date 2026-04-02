# backend/app/rag/retriever.py

import json
import os
from app.rag.embeddings import embed_texts
from app.rag.vector_store import search

DOCUMENT_STORE = []
DOCUMENT_METADATA = []
IS_INDEX_BUILT = False


def load_document_metadata():
    """Load document metadata for multi-source RAG context."""
    global DOCUMENT_METADATA
    
    metadata_path = "backend/data/processed/document_metadata.json"
    if os.path.exists(metadata_path):
        try:
            with open(metadata_path, "r") as f:
                DOCUMENT_METADATA = json.load(f)
                return True
        except Exception as e:
            print(f"[Retriever] Warning: Could not load metadata: {e}")
    
    return False


def index_documents(docs: list[str]):
    """
    Index documents for multi-source semantic retrieval.
    
    This creates the FAISS index for semantic similarity search
    across the fused hotel, review, and safety data sources.
    """
    global DOCUMENT_STORE, IS_INDEX_BUILT

    if IS_INDEX_BUILT:
        return

    print(f"[Retriever] Indexing {len(docs)} documents for multi-source RAG...")
    
    embeddings = embed_texts(docs)
    DOCUMENT_STORE = docs

    from app.rag.vector_store import add_embeddings
    add_embeddings(embeddings)

    IS_INDEX_BUILT = True
    print(f"[Retriever] ✓ Index built with {len(docs)} documents")


def semantic_search(query: str, documents: list[str], top_k: int = 10) -> list:
    """
    Semantic search across multi-source RAG documents.
    
    Searches for hotels/locations that match the user's query considering:
    - Hotel characteristics (location, price, facilities)
    - Guest reviews and behavior patterns
    - Safety metrics and area security
    - Language considerations
    - Accessibility features
    
    Args:
        query: User's natural language query
        documents: List of enriched hotel documents
        top_k: Number of top results to return
    
    Returns:
        List of most relevant documents with relevance scores
    """
    
    if not documents:
        print("[Retriever] Warning: No documents to search")
        return []

    # Index documents for this session
    index_documents(documents)

    # Embed the query for semantic comparison
    try:
        query_vec = embed_texts([query])[0]
    except Exception as e:
        print(f"[Retriever] Error embedding query: {e}")
        return []

    # Search the FAISS index
    try:
        indices = search(query_vec, top_k=top_k)
    except Exception as e:
        print(f"[Retriever] Error searching index: {e}")
        return []

    # Retrieve relevant documents with metadata enrichment
    relevant_docs = []
    for i, idx in enumerate(indices):
        if idx < len(DOCUMENT_STORE):
            doc = DOCUMENT_STORE[idx]
            
            # Enrich with metadata if available
            metadata = None
            if idx < len(DOCUMENT_METADATA):
                metadata = DOCUMENT_METADATA[idx]
            
            result = {
                "rank": i + 1,
                "document": doc,
                "relevance_score": 1.0 / (i + 1),  # Higher score for better ranks
                "metadata": metadata,
                "source": "multi_source_rag"
            }
            relevant_docs.append(result)

    print(f"[Retriever] Found {len(relevant_docs)} relevant results for query: '{query[:50]}...'")
    
    return relevant_docs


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