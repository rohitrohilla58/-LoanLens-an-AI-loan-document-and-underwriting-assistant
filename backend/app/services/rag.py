"""Hybrid sparse retrieval over source-linked Fannie Mae guide summaries."""
from __future__ import annotations
import json
import re
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_FALLBACK_GUIDELINES = [
 {"section_id":"B3-3.1-01","title":"General Income Information","page":None,"url":"https://selling-guide.fanniemae.com/sel/b3-3.1-01/general-income-information","text":"A stable and predictable flow of income is foundational. The lender must document that income is stable, has a documented history of receipt, and is reasonably expected to continue. The lender evaluates likelihood of continuance based on the nature of the income and supporting documentation."},
 {"section_id":"B3-6-02","title":"Debt-to-Income Ratios","page":None,"url":"https://selling-guide.fanniemae.com/sel/b3-6-02/debt-income-ratios","text":"The DTI ratio compares total monthly obligations, including the qualifying mortgage payment and other debts, with total monthly income used to qualify. For manually underwritten loans, the maximum total DTI is 36%, which may be exceeded up to 45% when the applicable credit score and reserve requirements are met. For Desktop Underwriter casefiles, the maximum allowable DTI is 50%. Eligibility and other requirements apply."},
 {"section_id":"B3-1-01","title":"Comprehensive Risk Assessment","page":None,"url":"https://selling-guide.fanniemae.com/sel/b3-1-01/comprehensive-risk-assessment","text":"A comprehensive risk assessment considers the borrower's equity investment, credit history, liquid reserves, reliable and recurring income, and the cumulative effect of risk factors. Lenders remain responsible for reviewing the accuracy and completeness of information and supporting the assessment with documentation."},
]

def _load_guidelines():
    path = Path("data/guidelines/fannie_mae_chunks.json")
    if path.exists():
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            valid = [row for row in rows if row.get("section_id") and row.get("text") and row.get("url")]
            if valid:
                return valid
        except (OSError, json.JSONDecodeError):
            pass
    return _FALLBACK_GUIDELINES

GUIDELINES = _load_guidelines()
_TOKEN = re.compile(r"[a-z0-9]+")
_VECTOR = TfidfVectorizer(ngram_range=(1,2), stop_words="english")
_CORPUS = [item["title"] + " " + item["text"] for item in GUIDELINES]
_MATRIX = _VECTOR.fit_transform(_CORPUS)

def _terms(text: str) -> set[str]:
    return set(_TOKEN.findall(text.lower()))

def retrieve_methods(query: str, limit: int = 3) -> dict[str, list[dict]]:
    terms = _terms(query)
    lexical = []
    for item, document in zip(GUIDELINES, _CORPUS):
        overlap = len(terms & _terms(document))
        score = overlap / max(len(terms), 1)
        if score > 0:
            lexical.append({**item, "score": score})
    lexical.sort(key=lambda item: item["score"], reverse=True)
    similarities = cosine_similarity(_VECTOR.transform([query]), _MATRIX).ravel()
    tfidf = [{**GUIDELINES[index], "score": float(similarities[index])} for index in similarities.argsort()[::-1] if similarities[index] > 0]
    ranks, lookup = {}, {}
    for item in [*lexical, *tfidf]:
        key = item["section_id"]
        if key not in lookup or item["score"] > lookup[key].get("score", 0):
            lookup[key] = item
    for ranking in (lexical, tfidf):
        for rank, item in enumerate(ranking, start=1):
            key = item["section_id"]
            ranks[key] = ranks.get(key, 0) + 1/(60+rank)
    hybrid = [{**lookup[key], "score": score} for key, score in sorted(ranks.items(), key=lambda pair: pair[1], reverse=True)]
    return {"sparse": lexical[:limit], "tfidf": tfidf[:limit], "hybrid": hybrid[:limit]}

def search_guidelines(query: str, limit: int = 3) -> list[dict]:
    return retrieve_methods(query, limit)["hybrid"]
