"""Deterministic, explainable extraction for common loan-document labels."""
from __future__ import annotations
import re
from decimal import Decimal, InvalidOperation

_MONEY = re.compile(r"\(?\s*\$?\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s*\)?")
_PATTERNS: dict[str, tuple[str, ...]] = {
    "borrower_name": (r"(?:borrower|employee|account holder|applicant name|applicant)\s*:?\s*([^\n|]{3,90})",),
    "employer": (r"employer\s*:?\s*([^\n|]{2,90})", r"company\s*:?\s*([^\n|]{2,90})"),
    "gross_pay": (r"gross\s+(?:pay|earnings|income)\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "ytd_gross": (r"(?:ytd|year.to.date)\s+(?:gross|earnings|pay)\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "net_pay": (r"net\s+(?:pay|paycheck|earnings)\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "payroll_deposits": (r"payroll\s+deposits?\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "declared_monthly_income": (r"(?:monthly\s+income|income\s+per\s+month)\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "monthly_housing_payment": (r"(?:monthly\s+housing|housing\s+payment|mortgage\s+payment)\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "monthly_debts": (r"(?:monthly\s+debts|other\s+monthly\s+debts)\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "loan_amount": (r"loan\s+amount\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "property_value": (r"(?:property\s+value|purchase\s+price)\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "credit_score": (r"credit\s+score\s*:?\s*([0-9]{3})",),
    "opening_balance": (r"opening\s+balance\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "closing_balance": (r"closing\s+balance\s*:?\s*\$?\s*([0-9,]+(?:\.\d{1,2})?)",),
    "overdraft_count": (r"(?:overdrafts?|nsf\s+fees?)\s*:?\s*([0-9]+)",),
    "pay_frequency": (r"pay\s+frequency\s*:?\s*(weekly|biweekly|semi.monthly|monthly)",),
    "pay_period_start": (r"pay\s+period\s+start\s*:?\s*([0-9]{4}-[0-9]{2}-[0-9]{2})",),
    "pay_period_end": (r"pay\s+period\s+end\s*:?\s*([0-9]{4}-[0-9]{2}-[0-9]{2})",),
}

def normalize_money(value: str) -> float | None:
    match = _MONEY.search(value)
    if not match:
        return None
    try:
        number = Decimal(match.group(1).replace(",", ""))
    except InvalidOperation:
        return None
    if value.strip().startswith("(") and value.strip().endswith(")"):
        number = -number
    return float(number)

def extract_fields(text: str) -> dict[str, dict]:
    normalized = text.replace("\u00a0", " ")
    result: dict[str, dict] = {}
    for field_name, patterns in _PATTERNS.items():
        for pattern in patterns:
            match = re.search(pattern, normalized, re.IGNORECASE | re.MULTILINE)
            if not match:
                continue
            raw = match.group(1).strip().strip("| ")
            if field_name in {"borrower_name", "employer", "pay_frequency", "pay_period_start", "pay_period_end"}:
                value = re.sub(r"\s{2,}", " ", raw).strip(" .|-")
                confidence = 0.78
            elif field_name in {"credit_score", "overdraft_count"}:
                value = int(raw)
                confidence = 0.95
            else:
                value = normalize_money(raw)
                confidence = 0.92 if value is not None else 0.0
            if value is not None:
                result[field_name] = {"value": value, "confidence": confidence, "extractor": "heuristic_regex", "page": 1}
            break
    return result
