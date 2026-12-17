from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    status: str
    observed: float | None
    threshold: float | str
    message: str
    guideline_ref: str | None = None

def evaluate_rules(data: dict) -> list[dict]:
    income = float(data.get("declared_monthly_income") or 0)
    housing = float(data.get("monthly_housing_payment") or 0)
    debts = float(data.get("monthly_debts") or 0)
    loan = float(data.get("loan_amount") or 0)
    value = float(data.get("property_value") or 0)
    credit = int(data.get("credit_score") or 0)
    reserves = float(data.get("monthly_reserves") or 0)
    front = housing / income if income else None
    back = (housing + debts) / income if income else None
    ltv = loan / value if value else None
    rules = [
        RuleResult("front_dti", "pass" if front is not None and front <= .28 else "warn", front, .28, "Housing payment divided by gross monthly income; 28% is illustrative."),
        RuleResult("back_dti", "pass" if back is not None and back <= .45 else "fail", back, .45, "Total monthly obligations divided by gross monthly income; 45% is illustrative.", "B3-6-02"),
        RuleResult("ltv", "pass" if ltv is not None and ltv <= .80 else "warn", ltv, .80, "Loan amount divided by property value; above 80% may require mortgage insurance."),
        RuleResult("credit_score", "pass" if credit >= 620 else "warn", float(credit), 620, "620 is an illustrative demo threshold."),
        RuleResult("reserves", "pass" if income > 0 and reserves / max(housing, 1) >= 2 else "warn", reserves / max(housing, 1), 2, "Reserves expressed as months of housing payment; illustrative."),
    ]
    return [asdict(rule) for rule in rules]
