from datetime import date, datetime
from difflib import SequenceMatcher

def verify_documents(stub: dict, bank: dict, application: dict, tolerance: float = 0.05) -> list[dict]:
    checks = []
    for label, left, right in (
        ("name_match", stub.get("borrower_name"), bank.get("borrower_name")),
        ("employer_match", stub.get("employer"), bank.get("employer")),
    ):
        if left and right:
            similarity = SequenceMatcher(None, str(left).casefold(), str(right).casefold()).ratio()
            checks.append({"rule_id": label, "status": "pass" if similarity >= .90 else "warn", "observed": round(similarity, 3), "threshold": .90, "message": f"{label.replace('_', ' ').capitalize()} compared across pay stub and bank statement."})
    pay, deposits = stub.get("net_pay"), bank.get("payroll_deposits")
    if not isinstance(pay, (int, float)):
        pay = stub.get("gross_pay")
    if isinstance(pay, (int, float)) and isinstance(deposits, (int, float)) and pay > 0:
        variance = abs(pay-deposits)/pay
        checks.append({"rule_id": "payroll_deposit_match", "status": "pass" if variance <= tolerance else "warn", "observed": round(variance, 4), "threshold": tolerance, "message": "Pay-stub net pay compared with payroll deposits when available; confirm statement coverage and split deposits."})
    declared, gross = application.get("declared_monthly_income"), stub.get("gross_pay")
    frequency = str(stub.get("pay_frequency", "biweekly")).lower()
    periods_per_year = {"weekly": 52, "biweekly": 26, "semi-monthly": 24, "semimonthly": 24, "monthly": 12}.get(frequency, 26)
    monthly = gross*periods_per_year/12 if isinstance(gross, (int, float)) else None
    if isinstance(declared, (int, float)) and monthly and monthly > 0:
        variance = abs(declared-monthly)/monthly
        checks.append({"rule_id": "declared_income_match", "status": "pass" if variance <= .10 else "warn", "observed": round(variance, 4), "threshold": .10, "message": f"Declared monthly income compared with a {frequency} gross-pay annualization."})
    period_end = stub.get("pay_period_end")
    if period_end:
        try:
            parsed = datetime.strptime(str(period_end), "%Y-%m-%d").date()
            age = (date.today()-parsed).days
            checks.append({"rule_id": "pay_period_recency", "status": "pass" if -7 <= age <= 90 else "warn", "observed": age, "threshold": "0 to 90 days old", "message": "Pay-period end date recency screen; confirm document requirements and application timing."})
        except ValueError:
            checks.append({"rule_id": "pay_period_date_valid", "status": "warn", "observed": str(period_end), "threshold": "ISO date", "message": "Pay-period end date could not be parsed."})
    overdrafts = bank.get("overdraft_count")
    if isinstance(overdrafts, (int, float)):
        checks.append({"rule_id": "overdraft_activity", "status": "pass" if overdrafts == 0 else "warn", "observed": int(overdrafts), "threshold": 0, "message": "Overdraft/NSF count found in the extracted bank statement; verify the complete statement and context."})
    return checks
