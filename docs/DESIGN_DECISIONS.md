# Design decisions

## ADR-001: Offline-first baseline

The default path has no paid API dependency and uses deterministic extraction, rules and a toy risk signal. This improves reproducibility but sacrifices language understanding and production validity.

## ADR-002: In-memory application store

The API stores application records in process memory so the demo can run without infrastructure. This is not durable or multi-worker safe; PostgreSQL and Redis are not implemented in this version.

## ADR-003: Source-linked guideline snippets

A small curated set of source-linked summaries keeps answers attributable. It is not a full RAG index and does not use embeddings. Abstain rather than invent guidance.

## ADR-004: Illustrative rules

The DTI check links to Fannie Mae B3-6-02 for conceptual context, but the 45% threshold is educational and not a universal policy. Other thresholds are illustrative.

## Interview notes

1. Why FastAPI? Async-friendly API and generated OpenAPI documentation.
2. Why Pydantic? Validate request payloads at the boundary.
3. Why deterministic extraction? It is reproducible and explainable.
4. How is duplicate upload checked? SHA-256 digest within an application.
5. Why preserve source coordinates eventually? To show where a value came from in a document.
6. What is DTI? Monthly obligations divided by qualifying monthly income.
7. Why front- and back-end DTI? Housing-only burden differs from total debt burden.
8. What is LTV? Loan amount divided by property value.
9. Is 45% a universal Fannie Mae cap? No; actual limits depend on method and eligibility.
10. What is RAG? Retrieving source material before composing an answer.
11. Is this vector RAG? No, the current version uses a small lexical source-linked set.
12. Is the risk probability a trained credit score? No, it is a heuristic demo signal.
13. Who makes the final decision? Only the human reviewer through the decision endpoint.
14. Why synthetic data? To avoid handling real applicant information.
15. What blocks production? Durable storage, robust auth, validated model, full guideline ingestion, monitoring and governance.
