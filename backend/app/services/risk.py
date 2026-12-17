from math import exp

def score_risk(features: dict) -> dict:
    """Deterministic illustrative signal; not a trained or validated credit model."""
    dti = float(features.get("back_dti", .4)); ltv = float(features.get("ltv", .8)); credit = float(features.get("credit_score", 700))
    logit = -2.0 + 4.0 * (dti - .35) + 2.0 * (ltv - .75) - .012 * (credit - 680)
    probability = 1 / (1 + exp(-max(-20, min(20, logit))))
    factors = [{"factor":"back_dti","contribution":round(4*(dti-.35),4)},{"factor":"ltv","contribution":round(2*(ltv-.75),4)},{"factor":"credit_score","contribution":round(-.012*(credit-680),4)}]
    factors.sort(key=lambda x: abs(x["contribution"]), reverse=True)
    return {"model_version":"rules-demo-1.0","risk_probability":round(probability,4),"top_factors":factors,"disclaimer":"Illustrative heuristic only; not a credit model."}
