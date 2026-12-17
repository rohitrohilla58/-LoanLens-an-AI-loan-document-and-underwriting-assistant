import re
from decimal import Decimal

MONEY = re.compile(r"\$?\s*([0-9][0-9,]*(?:\.\d{2})?)")

def normalize_money(value: str) -> float | None:
    match = MONEY.search(value)
    return float(Decimal(match.group(1).replace(",", ""))) if match else None

def extract_fields(text: str) -> dict[str, dict]:
    labels = {
        "borrower_name": r"(?:Borrower|Employee|Account Holder)\s*:?\s*([A-Z][A-Za-z .'-]{2,80})",
        "employer": r"Employer\s*:?\s*([A-Za-z0-9 &.,'-]{2,80})",
        "gross_pay": r"Gross (?:Pay|Earnings)\s*:?\s*(\$?[0-9,.]+)",
        "net_pay": r"Net (?:Pay|Paycheck)\s*:?\s*(\$?[0-9,.]+)",
        "payroll_deposits": r"Payroll (?:Deposit|Deposits)\s*:?\s*(\$?[0-9,.]+)",
        "declared_monthly_income": r"Monthly Income\s*:?\s*(\$?[0-9,.]+)",
    }
    result = {}
    for key, pattern in labels.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            raw = match.group(1).strip()
            value = normalize_money(raw) if any(c.isdigit() for c in raw) else raw
            result[key] = {"value": value, "confidence": 0.82, "extractor": "heuristic", "page": 1}
    return result
