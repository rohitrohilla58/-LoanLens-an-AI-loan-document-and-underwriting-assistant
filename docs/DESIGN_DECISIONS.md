# Design decisions

## ADR-001 — SQLite for local durability
Use SQLite with WAL, foreign keys, constraints, indexes and a schema version marker so the project runs without a separate database service. Trade-off: SQLite is not PostgreSQL for a horizontally scaled deployment; Alembic and Postgres integration are not included.

## ADR-002 — Atomic local token bucket
Use BEGIN IMMEDIATE transactions for atomic token debits across local processes. The limiter is testable without Redis. Trade-off: write contention and local wall-clock time; failures are logged and fail open. Distributed production should use Redis server time and Lua.

## ADR-003 — Sparse hybrid retrieval
Combine term overlap and TF-IDF cosine ranking with reciprocal-rank fusion. This is offline and explainable. It is not dense retrieval, and measured RRF did not beat TF-IDF hit@1. Full guide indexing, pgvector and reranking remain unimplemented.

## ADR-004 — Offline-first LLM
Deterministic extractive answers are the default. The optional OpenAI-compatible provider receives only retrieved snippets. Trade-off: offline answers are concise, and the external provider was not exercised in this evaluation.

## ADR-005 — Human decision boundary
Automation ends at needs_review; only a named reviewer can record approve/refer/decline with a reason. Heuristic checks and historical HMDA action labels are not substitutes for underwriting judgment.

## ADR-006 — HMDA label semantics
The optional model predicts historical HMDA application action, not repayment/default. The HMDA model was not trained in this environment because the download was not performed.

## Interview notes

1. Why FastAPI? Async-capable Python API, Pydantic validation and automatic OpenAPI.
2. How is state persisted? SQLite tables with foreign keys, indexes, checks and schema version.
3. How are duplicate PDFs detected? SHA-256 unique per application.
4. How are scanned PDFs handled? pdfplumber first; pages with little text are rendered at 300 DPI, preprocessed and OCR'd with Tesseract.
5. Is extraction confidence calibrated? No; it is a heuristic confidence attached to labeled regex matches.
6. How is income compared? Pay frequency annualizes gross pay; net pay is compared with payroll deposits where available.
7. What is back-end DTI? Qualifying housing payment plus other monthly debt divided by qualifying monthly income.
8. Are the DTI screens universal limits? No. Demo thresholds are illustrative; Fannie Mae B3-6-02 has different manual and DU rules.
9. What is the risk index? An additive review-priority signal, not a default probability or credit score.
10. How is the limiter atomic? SQLite BEGIN IMMEDIATE serializes bucket updates.
11. Why fail open? Local demo availability is preferred when the limiter store is down; this policy needs review in production.
12. How does guideline Q&A avoid unsupported answers? It retrieves source-linked chunks and abstains if none match.
13. What is RRF? Reciprocal-rank fusion combines ranked lists without calibrating raw scores.
14. What does the HMDA target mean? Originated/approved-not-accepted versus denied; not repayment.
15. Who makes the final decision? Only the human decision endpoint records a final outcome.
