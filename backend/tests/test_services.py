from backend.app.services.extraction import extract_fields, normalize_money
from backend.app.services.risk import score_risk
from backend.app.services.underwriting import evaluate_rules
from backend.app.services.verification import verify_documents
from backend.app.services.rag import search_guidelines

def test_money_normalization():
    assert normalize_money("USD $12,345.67")==12345.67
    assert normalize_money("no amount") is None

def test_extraction_normalizes_fields():
    fields=extract_fields("Borrower: Jane Synthetic\nEmployer: Example Co\nGross Pay: $4,200.00")
    assert fields["gross_pay"]["value"]==4200
    assert fields["borrower_name"]["value"]=="Jane Synthetic"

def test_rules_boundaries_and_zero_income():
    data={"declared_monthly_income":10000,"monthly_housing_payment":2500,"monthly_debts":2000,"loan_amount":400000,"property_value":500000,"credit_score":700,"monthly_reserves":5000}
    rules={item["rule_id"]:item for item in evaluate_rules(data)}
    assert rules["back_dti_screen"]["observed"]==.45
    assert rules["ltv_screen"]["observed"]==.8
    assert evaluate_rules({"declared_monthly_income":0})[0]["observed"] is None

def test_review_index_is_bounded_and_not_probability():
    result=score_risk({"back_dti":.4,"ltv":.8,"credit_score":700})
    assert 0<=result["risk_index"]<=100
    assert "risk_probability" not in result

def test_verification_flags_mismatch():
    checks=verify_documents({"gross_pay":1000,"borrower_name":"Jane Doe"},{"payroll_deposits":700,"borrower_name":"Jane D"},{"declared_monthly_income":5000})
    assert any(item["status"]=="warn" for item in checks)

def test_guideline_search_cites_official_source():
    results=search_guidelines("debt income ratio maximum")
    assert results and results[0]["section_id"]=="B3-6-02"
    assert results[0]["url"].startswith("https://selling-guide.fanniemae.com/")

def test_offline_llm_provider_is_deterministic():
    import asyncio
    from backend.app.services.llm import OfflineProvider
    source={"section_id":"B3-6-02","snippet":"The DTI ratio compares obligations with qualifying income."}
    provider=OfflineProvider()
    assert "DTI ratio compares" in asyncio.run(provider.answer("What is DTI?",[source]))
    assert asyncio.run(provider.answer("unrelated",[])).startswith("Not found")
