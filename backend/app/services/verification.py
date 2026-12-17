from difflib import SequenceMatcher

def verify_documents(stub: dict, bank: dict, application: dict, tolerance: float = .05) -> list[dict]:
    checks = []
    name_a, name_b = stub.get("borrower_name"), bank.get("borrower_name")
    if name_a and name_b:
        score = SequenceMatcher(None, name_a.casefold(), name_b.casefold()).ratio()
        checks.append({"rule_id": "name_match", "status": "pass" if score >= .9 else "warn", "observed": round(score, 3), "message": "Borrower names compared across documents."})
    pay, deposits = stub.get("gross_pay"), bank.get("payroll_deposits")
    if isinstance(pay, (int, float)) and isinstance(deposits, (int, float)) and pay > 0:
        delta = abs(pay - deposits) / pay
        checks.append({"rule_id": "payroll_match", "status": "pass" if delta <= tolerance else "warn", "observed": round(delta, 4), "threshold": tolerance, "message": "Gross pay and payroll deposit variance."})
    declared = application.get("declared_monthly_income")
    if isinstance(declared, (int, float)) and isinstance(pay, (int, float)) and pay > 0:
        monthly = pay * 26 / 12
        delta = abs(declared - monthly) / monthly
        checks.append({"rule_id": "income_match", "status": "pass" if delta <= .1 else "warn", "observed": round(delta, 4), "threshold": .1, "message": "Declared monthly income compared with biweekly gross pay annualized."})
    return checks
