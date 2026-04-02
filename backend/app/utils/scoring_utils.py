# backend/app/utils/scoring_utils.py

def normalize_score(value, min_val=0, max_val=10):
    return max(min(value, max_val), min_val)


def weighted_score(scores: dict, weights: dict):
    total = 0
    for key in scores:
        total += scores[key] * weights.get(key, 0)
    return round(total, 2)