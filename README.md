# LoanLens

**A persistent, offline-first loan-document review workspace with explainable checks, cited guideline retrieval and a human-controlled decision record.**

[![CI](https://github.com/rohitrohilla58/-LoanLens-an-AI-loan-document-and-underwriting-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/rohitrohilla58/-LoanLens-an-AI-loan-document-and-underwriting-assistant/actions/workflows/ci.yml) [![MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://python.org) [![React](https://img.shields.io/badge/React-18-61dafb.svg)](https://react.dev)

> **Responsible use:** LoanLens is an educational engineering project, not a lender, credit bureau, underwriting authority or a system for real lending decisions. Use synthetic documents only. Its rules and review-priority indicator are not validated lending policy or credit-risk estimates. A human must independently review evidence and make every final decision.

## What works today

- Durable SQLite-backed application, document, extraction, check, memo, human-decision and audit records.
- PDF MIME/signature validation, size limits, SHA-256 deduplication, local storage and page counting.
- Heuristic extraction from text PDFs with Tesseract OCR fallback for scanned pages.
- Cross-document name/employer, payroll, declared-income, pay-period, NSF and missing-document checks.
- Explainable DTI, LTV, credit and reserves screens with explicitly illustrative thresholds.
- Transparent 0–100 review-priority indicator with named contributing factors; not a default probability.
- Cited guideline lookup using term overlap + TF-IDF sparse retrieval fused with Reciprocal Rank Fusion.
- Deterministic offline answers and optional OpenAI-compatible provider.
- Human-only final decision endpoint; processing stops at needs_review.
- Atomic SQLite token bucket with cost-weighted routes, headers, concurrency tests and fail-open logging.
- Seeded synthetic document generator with three layouts, labelled defects and scanned-PDF degradation.
- React dashboard for intake, queue, documents, fields, checks, memo, audit, guideline Q&A and metrics.
- HMDA download/ETL/model-comparison scripts and reproducible extraction, RAG and rate-limit evaluations.

## Quickstart

### Full stack with Docker

    docker compose up --build

- Dashboard: http://localhost:8080
- API docs: http://localhost:8000/docs
- Readiness: http://localhost:8000/ready

Default demo API key: synthetic-demo-key-change-me. Replace it before exposing the service outside local development. Docker Compose persists SQLite and uploads in named volumes. Docker was not installed in the authoring environment, so Compose was not locally verified.

### Local backend

    python -m venv .venv
    # Windows: .venv\Scripts\activate
    # macOS/Linux: source .venv/bin/activate
    make setup
    make demo

Open http://127.0.0.1:8000/docs. In another terminal run npm install and npm run dev from frontend, then open http://localhost:5173. Install the Tesseract executable for OCR of scanned PDFs.

## Measured evaluation results

These are local engineering checks on generated synthetic records, not production performance claims.

| Evaluation | Measured result | Scope |
|---|---:|---|
| Backend tests / coverage | 17 passed / 83% | Python 3.13.5; pytest-cov |
| Extracted-field exact match | 100% | 126 labelled fields across 6 held-out synthetic applications |
| Defect detection precision / recall | 100% / 100% | 3 TP, 0 FP, 0 FN across 6 held-out applications |
| RAG sparse hit@1 / hit@3 / hit@5 | 0.900 / 0.975 / 0.975 | 40 questions, 3 curated sections |
| RAG TF-IDF hit@1 / hit@3 / hit@5 | 0.950 / 0.975 / 0.975 | Same questions; sparse vectors |
| RAG hybrid RRF hit@1 / hit@3 / hit@5; MRR | 0.900 / 0.975 / 0.975; 0.9375 | RRF did not beat TF-IDF hit@1 |
| Limiter disabled throughput / p95 / p99 | 719.80 req/s / 55.781 ms / 59.079 ms | 500 in-process ASGI requests, concurrency 40 |
| Limiter enabled throughput / p95 / p99 | 180.62 req/s / 301.690 ms / 304.991 ms | Same local benchmark using SQLite bucket |

Machine for the rate-limit run: Linux x86_64, Python 3.13.5. Extraction and defect metrics use a very small template-generated test split and do not generalize to real lender documents. RAG corpus is three curated summaries. HMDA was not downloaded, so no ROC-AUC/PR-AUC is reported for a mortgage-outcome model; ml/metrics.json records not_run.

## Architecture

    React dashboard
       |
    FastAPI /api/v1 ---- API key + SQLite token bucket
       |                         |
       +---- SQLite persistence + audit
       |
    PDF validation + pdfplumber / Tesseract
       |
    Heuristic field extraction
       |
    Cross-document verification
       |
    Explainable ratio screens
       |
    Review-priority indicator
       |
    Advisory memo / needs_review
       |
    Human decision endpoint

Guideline lookup uses term overlap + TF-IDF + RRF and returns section citations.

## API

All application/review endpoints require X-API-Key. Errors use an envelope with code, message and request ID.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health, /ready, /metrics | Health and counts |
| POST | /api/v1/applications | Create application |
| GET | /api/v1/applications | Search, filter, paginate |
| GET | /api/v1/applications/{id} | Application detail |
| POST | /api/v1/applications/{id}/documents | Upload typed PDF |
| GET | /api/v1/applications/{id}/fields, /checks, /risk, /memo, /audit | Review artifacts |
| POST | /api/v1/applications/{id}/process | Idempotent synchronous review |
| POST | /api/v1/applications/{id}/decision | Human approve/refer/decline with reason |
| POST | /api/v1/guidelines/ask | Cited guideline answer or abstention |
| POST | /api/v1/risk/score | Transparent review-priority score |

Swagger UI is at /docs. See docs/API.md.

## Data and model workflow

Generate 300 synthetic applications with:

    python data/scripts/generate_synthetic.py --count 300 --seed 42

The generator produces watermarked pay stubs, bank statements and application forms in three layouts, with labelled defects, scanned-image PDFs, ground truth and a dev/test manifest.

Optional HMDA model workflow (download required):

    make data-hmda
    make etl-hmda
    make train

The default data browser query is 2024 California, conventional first-lien, home-purchase, single-family site-built, action codes 1/2/3. ETL filters owner-occupied records and excludes protected demographic attributes from model features. This target is historical HMDA action disposition, not default or repayment.

Download the linked Fannie Mae topic pages with python data/scripts/download_guides.py. Until that script runs, the API uses three concise source-linked summaries.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| API_KEY | demo key | API authentication |
| LOANLENS_DB_PATH | data/loanlens.sqlite3 | Persistent SQLite database |
| UPLOAD_DIR | uploads | PDF storage |
| MAX_UPLOAD_MB | 10 | Upload size limit |
| CORS_ORIGINS | http://localhost:5173 | Browser origins |
| RATE_LIMIT_CAPACITY | 60 | Token bucket burst |
| RATE_LIMIT_REFILL_PER_SECOND | 1 | Token refill |
| LLM_PROVIDER | offline | offline or openai_compatible |
| OPENAI_BASE_URL, OPENAI_API_KEY, OPENAI_MODEL | empty | Optional compatible endpoint |

See .env.example. No paid API key is required for the default workflow.

## Engineering decisions

SQLite keeps the project runnable without external services. BEGIN IMMEDIATE makes local token-bucket updates atomic. The limiter fails open with a warning if the store is unavailable. Processing is synchronous and idempotent. The offline provider is deterministic; the optional OpenAI-compatible provider receives retrieved snippets only. Answers cite source IDs and abstain when no indexed material matches.

## Known limitations

This is a portfolio prototype, not a production lending platform. PostgreSQL/pgvector, Alembic, Redis, RQ, LangGraph, distributed workers, dense sentence-transformer embeddings, cross-encoder reranking, complete Fannie/Freddie coverage, PDF bounding-box highlighting, browser PDF preview, automated fairness audits, SHAP, full model calibration and production secrets management are not implemented. SQLite is for a single-node demo, not horizontal scale. The UI does not yet include source-box correction or Playwright coverage.

HMDA data was not downloaded for the committed results. The runtime review indicator is a transparent heuristic, not a trained ML model. Synthetic extraction and retrieval metrics are small and must not be generalized. Never use this software to make, recommend or automate real credit decisions.

## Development commands

- make setup — install dependencies
- make test — backend tests and coverage
- make lint — Ruff
- make demo — FastAPI server
- make eval — synthetic extraction and RAG evaluation
- make bench — local ASGI rate-limit benchmark
- make data-hmda && make etl-hmda && make train — optional HMDA baseline workflow

## License

MIT for project code. Third-party guideline and HMDA content remains subject to publisher terms. Scripts retrieve official sources rather than bundling large third-party manuals.
