def build_response(ranked, reasoning, intent, tool_data=None):
    if not ranked:
        return {"message": "No recommendations found"}

    return {
        "area": intent["location"],
        "persona": intent["persona"],
        "top_stays": ranked[:3],
        "insight": reasoning,
        "verdict": f"Best option: {ranked[0]['hotel']}",
        "details": tool_data or {}
    }
