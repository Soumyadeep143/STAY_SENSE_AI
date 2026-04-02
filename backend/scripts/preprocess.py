# backend/scripts/preprocess.py

import pandas as pd
import numpy as np
import json
from datetime import datetime

def preprocess():
    """
    Multi-source RAG data preprocessing pipeline:
    Merges hotels, reviews, and safety data into enriched documents
    for semantic search and RAG retrieval.
    """
    
    print("[Preprocess] Starting data loading...")
    
    # Load all data sources
    try:
        hotels = pd.read_csv("backend/data/raw/hotels.csv")
        reviews = pd.read_csv("backend/data/raw/reviews.csv")
        safety = pd.read_csv("backend/data/raw/safety.csv")
        print(f"[Preprocess] Loaded: {len(hotels)} hotels, {len(reviews)} reviews, {len(safety)} safety areas")
    except Exception as e:
        print(f"[Preprocess] ERROR loading data: {e}")
        return
    
    # ============================================================================
    # 1. MULTI-SOURCE MERGE: Hotels + Reviews + Safety
    # ============================================================================
    print("[Preprocess] Merging hotels with reviews...")
    hotel_reviews = reviews.merge(
        hotels, 
        left_on="hotel_name", 
        right_on="hotel_name", 
        how="left"
    )
    
    print("[Preprocess] Merging with safety data...")
    # Merge safety by city
    hotel_reviews_safety = hotel_reviews.merge(
        safety[["city", "country", "crime_rate", "safety_score", "night_safety", "female_safety_rating", "theft_risk", "violent_crime", "local_behavior", "warning_areas"]],
        left_on=["city", "country"],
        right_on=["city", "country"],
        how="left"
    )
    
    # ============================================================================
    # 2. CREATE ENRICHED DOCUMENTS FOR SEMANTIC SEARCH
    # ============================================================================
    print("[Preprocess] Creating enriched documents...")
    
    documents = []
    document_metadata = []
    
    for idx, row in hotel_reviews_safety.iterrows():
        try:
            # Extract fields
            hotel_name = row.get("hotel_name", "Unknown")
            city = row.get("city", "Unknown")
            country = row.get("country", "Unknown")
            price = row.get("price_usd", "N/A")
            rating = row.get("rating", "N/A")
            room_type = row.get("room_type", "N/A")
            
            # Review data
            behavior_review = row.get("behavior_review", "")
            safety_review = row.get("safety_review", "")
            language_barrier = row.get("language_barrier", "")
            accessibility = row.get("accessibility", "")
            
            # Safety data
            crime_rate = row.get("crime_rate", "unknown")
            safety_score = row.get("safety_score", "N/A")
            night_safety = row.get("night_safety", "")
            female_safety = row.get("female_safety_rating", "N/A")
            theft_risk = row.get("theft_risk", "")
            violent_crime = row.get("violent_crime", "")
            local_behavior = row.get("local_behavior", "")
            warning_areas = row.get("warning_areas", "")
            
            # Create semantically rich document combining all sources
            combined_document = f"""
HOTEL: {hotel_name}
LOCATION: {city}, {country}
PRICE: ${price}/night ({room_type})
RATING: {rating}/10

HOTEL AMENITIES & EXPERIENCE:
{behavior_review if pd.notna(behavior_review) else "No specific behavior notes"}

SAFETY AT THIS PROPERTY & SURROUNDING AREA:
{safety_review if pd.notna(safety_review) else "Standard safety measures"}
Area Safety Score: {safety_score}/10
Crime Rate: {crime_rate}
Night Safety: {night_safety if pd.notna(night_safety) else "Standard"}
Female Solo Traveler Rating: {female_safety}/10

AREA INSIGHTS:
Local Behavior Patterns: {local_behavior if pd.notna(local_behavior) else "N/A"}
Theft Risk Level: {theft_risk if pd.notna(theft_risk) else "Low"}
Violent Crime Risk: {violent_crime if pd.notna(violent_crime) else "Minimal"}
Important Warnings: {warning_areas if pd.notna(warning_areas) else "None"}

ACCESSIBILITY & LANGUAGE:
Accessibility: {accessibility if pd.notna(accessibility) else "Limited"}
Language Barrier: {language_barrier if pd.notna(language_barrier) else "Standard tourist area"}

TRAVEL PROFILE MATCH:
- Budget travelers: {"Good" if price and price < 50 else "Premium"}
- Solo females: {"Safe" if female_safety and female_safety >= 7 else "Caution needed"}
- Families: {"Suitable" if safety_score and safety_score >= 7.5 else "Mixed"}
- Digital nomads: {"Good connectivity likely" if "urban" in city.lower() or "digital" in local_behavior.lower() else "Rural setting"}
- Budget conscious: {"${:.0f}/night".format(price) if price else "Variable pricing"}
""".strip()
            
            documents.append(combined_document)
            
            # Store metadata for reference
            metadata = {
                "hotel_name": hotel_name,
                "city": city,
                "country": country,
                "price_usd": price,
                "rating": rating,
                "room_type": room_type,
                "safety_score": safety_score,
                "crime_rate": crime_rate,
                "source": "hotel_review_safety_fusion"
            }
            document_metadata.append(metadata)
            
        except Exception as e:
            print(f"[Preprocess] Warning: Error processing row {idx}: {e}")
            continue
    
    print(f"[Preprocess] Created {len(documents)} enriched documents")
    
    # ============================================================================
    # 3. SAVE PROCESSED DATA
    # ============================================================================
    print("[Preprocess] Saving processed documents...")
    
    # Save combined normalized data
    processed_df = pd.DataFrame({
        "combined": documents,
    })
    processed_df.to_csv("backend/data/processed/normalized_data.csv", index=False)
    print(f"[Preprocess] Saved normalized_data.csv ({len(processed_df)} rows)")
    
    # Save metadata for later reference
    metadata_df = pd.DataFrame(document_metadata)
    metadata_df.to_csv("backend/data/processed/document_metadata.csv", index=False)
    print(f"[Preprocess] Saved document_metadata.csv")
    
    # Save metadata as JSON for easy access
    with open("backend/data/processed/document_metadata.json", "w") as f:
        json.dump(document_metadata, f, indent=2)
    print(f"[Preprocess] Saved document_metadata.json")
    
    print("[Preprocess] ✓ Multi-source RAG preprocessing complete!")
    print(f"[Preprocess] Pipeline: Raw CSV → Processed Enriched Documents ({len(documents)} documents)")
    print("[Preprocess] Next: Build embeddings for semantic search")
    
    return documents


if __name__ == "__main__":
    preprocess()