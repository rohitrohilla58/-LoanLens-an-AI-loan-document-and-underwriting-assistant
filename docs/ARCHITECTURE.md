# Architecture

## Components

- React/TypeScript dashboard for intake, review, cited questions and metrics.
- FastAPI versioned API with API-key auth, request IDs, error envelope and OpenAPI.
- SQLite with WAL, foreign keys, checks, indexes and a schema version row.
- PDF validation, SHA-256 deduplication, local storage, pdfplumber and Tesseract OCR fallback.
- Heuristic extraction and cross-document verification.
- Pure ratio screens and a transparent additive review-priority index.
- Sparse term-overlap + TF-IDF retrieval with reciprocal-rank fusion.
- Deterministic offline LLM provider; optional OpenAI-compatible adapter.
- Human decision endpoint is the only final status transition.

## Processing sequence

    Reviewer -> React UI: create application
    React UI -> FastAPI: POST /applications
    FastAPI -> SQLite: insert application and audit event
    Reviewer -> React UI: upload typed PDF
    React UI -> FastAPI: POST /applications/{id}/documents
    FastAPI -> pdfplumber/Tesseract: validate and extract text
    FastAPI -> SQLite: store metadata and extracted fields
    Reviewer -> React UI: run review
    React UI -> FastAPI: POST /applications/{id}/process
    FastAPI -> rules/retrieval: verify and calculate
    FastAPI -> SQLite: persist memo, checks and audit
    FastAPI -> React UI: needs_review
    Reviewer -> FastAPI: POST /applications/{id}/decision
    FastAPI -> SQLite: persist human decision and audit

## Persistence

applications is the aggregate root. Documents, fields, checks, memos, human decisions and audit events reference it with foreign keys. A document is unique by application_id + sha256. Status, document/application, checks and audit lookups are indexed. rate_buckets stores token state keyed by a hashed API key. Schema bootstrap is idempotent and versioned; Alembic is not used in this SQLite edition.

## Operational boundaries

Processing is synchronous in the API process. SQLite and local file storage are suitable for this single-node demo, not horizontal scale. The token bucket uses local wall-clock time rather than Redis server time. If the rate-limit store fails, the API logs a warning and fails open.
