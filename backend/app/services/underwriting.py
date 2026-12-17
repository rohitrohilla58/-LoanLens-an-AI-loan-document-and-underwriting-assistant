"""Pure underwriting screening rules with explicitly illustrative thresholds."""
from dataclasses import asdict, dataclass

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
    reserve_months = reserves / housing if housing else None
    rules = [
        RuleResult("front_dti_screen", "pass" if front is not None and front <= .28 else "warn", front, .28, "Housing-only DTI screening threshold is illustrative; it is not represented as a universal agency limit."),
        RuleResult("back_dti_screen", "pass" if back is not None and back <= .45 else "warn", back, .45, "45% is a configurable demo review threshold. Fannie Mae B3-6-02 describes 36% for manual underwriting, up to 45% with specified eligibility requirements, and up to 50% for DU casefiles; actual eligibility rules apply.", "B3-6-02"),
        RuleResult("ltv_screen", "pass" if ltv is not None and ltv <= .80 else "warn", ltv, .80, "Above 80% LTV can affect mortgage-insurance requirements; this simplified screen does not determine eligibility."),
        RuleResult("credit_score_screen", "pass" if credit >= 620 else "warn", float(credit), 620, "620 is an illustrative demo flag, not a Fannie Mae universal minimum."),
        RuleResult("reserve_months_screen", "pass" if reserve_months is not None and reserve_months >= 2 else "warn", reserve_months, 2, "Two months of housing-payment reserves is an illustrative screening assumption."),
    ]
    return [asdict(rule) for rule in rules]
