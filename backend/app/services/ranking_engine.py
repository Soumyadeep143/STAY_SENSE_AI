# backend/app/services/ranking_engine.py

def score_sentiment(text):
    positive = ["safe", "clean", "friendly", "crowded"]
    negative = ["unsafe", "scam", "isolated", "dark"]

    score = 0
    for w in positive:
        if w in text.lower():
            score += 1
    for w in negative:
        if w in text.lower():
            score -= 1

    return score


def rank_results(tool_data, reasoning, intent):
    hotels = tool_data.get("hotels", [])
    if isinstance(hotels, dict) and "error" in hotels:
        hotels = []
    reviews = tool_data.get("reviews", [])
    if isinstance(reviews, dict) and "error" in reviews:
        reviews = []

    results = []

    for hotel in hotels:
        if isinstance(hotel, str):
            # fallback convert to minimal hotel data
            hotel = {"name": hotel, "rating": 4, "price": 2000}
        hotel_name = hotel.get("name")

        related_reviews = [
            r["review"] for r in reviews if r.get("hotel") == hotel_name
        ]

        sentiment = sum([score_sentiment(r) for r in related_reviews]) / (len(related_reviews) or 1)

        safety = hotel.get("rating", 4)

        price_score = max(0, 10 - hotel.get("price", 2000) / 500)

        final_score = (
            0.35 * safety +
            0.30 * sentiment +
            0.20 * price_score
        )

        results.append({
            "hotel": hotel_name,
            "score": round(final_score, 2),
            "safety": safety,
            "price": hotel.get("price")
        })

    results.sort(key=lambda x: x["score"], reverse=True)

    return results[:5]