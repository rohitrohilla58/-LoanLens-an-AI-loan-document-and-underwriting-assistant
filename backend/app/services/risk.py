"""Transparent review-priority indicator; deliberately not a credit probability."""
from __future__ import annotations

def score_risk(features: dict) -> dict:
    dti = float(features.get("back_dti", 0.0))
    ltv = float(features.get("ltv", 0.0))
    credit = int(features.get("credit_score", 700))
    reserves = float(features.get("reserve_months", 0.0))
    contributions = [
        {"factor": "back_dti", "points": max(0.0, (dti - 0.36) * 100)},
        {"factor": "ltv", "points": max(0.0, (ltv - 0.80) * 60)},
        {"factor": "credit_score", "points": max(0.0, (680 - credit) * 0.12)},
        {"factor": "reserves", "points": max(0.0, (2 - reserves) * 5)},
    ]
    contributions.sort(key=lambda item: item["points"], reverse=True)
    index = min(100, round(sum(item["points"] for item in contributions), 1))
    band = "routine_review" if index < 15 else "enhanced_review" if index < 35 else "priority_review"
    return {"model_version": "transparent-review-index-1.0", "risk_index": index, "review_band": band, "top_factors": contributions[:3], "disclaimer": "A transparent prioritization aid, not a probability of default, credit score, or lending recommendation."}
