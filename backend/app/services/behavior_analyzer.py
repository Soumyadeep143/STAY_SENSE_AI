# backend/app/services/behavior_analyzer.py

def analyze_behavior(reviews):
    text = " ".join(reviews).lower()

    if "friendly" in text:
        return "tourist-friendly"
    elif "scam" in text:
        return "risky"
    elif "crowded" in text:
        return "busy area"

    return "neutral"