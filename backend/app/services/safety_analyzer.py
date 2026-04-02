# backend/app/services/safety_analyzer.py

def analyze_safety(safety_data):
    score = safety_data.get("safety_score", 7)

    if score >= 8:
        return "Safe"
    elif score >= 6:
        return "Moderate"
    else:
        return "Risky"