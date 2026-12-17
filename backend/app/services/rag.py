GUIDELINES = [
 {"section_id":"B3-3.1-01","title":"General Income Information","page":303,"url":"https://selling-guide.fanniemae.com/sel/b3-3.1-01/general-income-information","text":"A stable and predictable flow of income is foundational. The lender must document income is stable, has a documented history of receipt, and is reasonably expected to continue."},
 {"section_id":"B3-6-02","title":"Debt-to-Income Ratios","page":None,"url":"https://selling-guide.fanniemae.com/sel/b3-6-02/debt-income-ratios","text":"The DTI ratio compares total monthly obligations, including the qualifying mortgage payment and other debts, with total monthly income used to qualify. The maximum depends on underwriting method and eligibility factors."},
]
def search_guidelines(query: str, limit: int = 3) -> list[dict]:
    terms = set(query.lower().split()); scored = []
    for item in GUIDELINES:
        words = set((item["title"] + " " + item["text"]).lower().split())
        score = len(terms & words) / max(len(terms), 1)
        if score: scored.append((score, item))
    return [{**item, "score": round(score, 3)} for score, item in sorted(scored, reverse=True, key=lambda x: x[0])[:limit]]
