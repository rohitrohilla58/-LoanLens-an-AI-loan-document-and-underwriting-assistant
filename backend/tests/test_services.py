from backend.app.services.extraction import normalize_money, extract_fields
from backend.app.services.underwriting import evaluate_rules
from backend.app.services.risk import score_risk
from backend.app.services.verification import verify_documents
from backend.app.services.rag import search_guidelines

def test_money_normalization():
    assert normalize_money("USD $12,345.67") == 12345.67
    assert normalize_money("no amount") is None

def test_extraction():
    fields = extract_fields("Borrower: Jane Synthetic\nGross Pay: $4,200.00")
    assert fields["gross_pay"]["value"] == 4200
    assert fields["borrower_name"]["value"].startswith("Jane")

def test_rules_boundary():
    data = {"declared_monthly_income":10000,"monthly_housing_payment":2500,"monthly_debts":2000,"loan_amount":400000,"property_value":500000,"credit_score":700,"monthly_reserves":5000}
    rules = {item["rule_id"]:item for item in evaluate_rules(data)}
    assert rules["back_dti"]["observed"] == .45 and rules["back_dti"]["status"] == "pass"
    assert rules["ltv"]["observed"] == .8

def test_risk_is_bounded_and_explainable():
    result = score_risk({"back_dti":.4,"ltv":.8,"credit_score":700})
    assert 0 <= result["risk_probability"] <= 1 and result["top_factors"]

def test_verification_flags_mismatch():
    checks = verify_documents({"gross_pay":1000,"borrower_name":"Jane Doe"},{"payroll_deposits":700,"borrower_name":"Jane D"},{"declared_monthly_income":5000})
    assert any(item["status"] == "warn" for item in checks)

def test_guideline_search_cites_source():
    results = search_guidelines("debt income ratio")
    assert results and results[0]["section_id"] == "B3-6-02" and results[0]["url"].startswith("https://")
