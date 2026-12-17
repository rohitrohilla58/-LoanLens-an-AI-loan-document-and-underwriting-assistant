# LoanLens

**Offline-first loan-document review assistant with transparent checks, risk signals and human-controlled decisions.**

[![CI](https://github.com/rohitrohilla58/-LoanLens-an-AI-loan-document-and-underwriting-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/rohitrohilla58/-LoanLens-an-AI-loan-document-and-underwriting-assistant/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) [![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://python.org) [![TypeScript](https://img.shields.io/badge/TypeScript-strict-blue.svg)](https://www.typescriptlang.org/)

> **Responsible use:** Educational software only. LoanLens is not a lender, credit bureau, underwriting authority, or a system for real lending decisions. Use synthetic applicants and documents only. Never upload real applicant information.

## Features

- FastAPI application intake and human decision endpoints with API-key protection.
- PDF MIME/size validation and SHA-256 duplicate detection.
- Heuristic field extraction and cross-document consistency checks.
- Explainable front-end DTI, back-end DTI, LTV, credit and reserve rules.
- Deterministic offline risk signal with factor contributions (not a trained credit model).
- Source-linked Fannie Mae guideline summaries with section identifiers.
- Reproducible synthetic pay stubs, bank statements and application forms.
- React + TypeScript intake UI and OpenAPI docs.

## Quickstart

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
make demo
```

Open http://127.0.0.1:8000/docs. Use `X-API-Key: synthetic-demo-key-change-me` for application routes. The local API uses in-memory state; restarting the process clears demo applications. No paid LLM key or external service is required.

To run the container, copy `.env.example` to `.env` and run `docker compose up --build`. Docker Compose was not available in the authoring environment, so this command has not been verified here.

## API overview

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health`, `/ready` | Health checks |
| POST | `/api/v1/applications` | Create application |
| GET | `/api/v1/applications` | List applications |
| GET | `/api/v1/applications/{id}` | Application detail |
| POST | `/api/v1/applications/{id}/documents` | Validate/hash PDF upload |
| POST | `/api/v1/applications/{id}/process` | Run demo checks and draft memo |
| GET | `/api/v1/applications/{id}/memo` | Read memo |
| POST | `/api/v1/applications/{id}/decision` | Record human decision |
| GET | `/api/v1/guidelines/search?q=...` | Search cited summaries |
| POST | `/api/v1/risk/score` | Heuristic risk signal |

Interactive OpenAPI: `/docs`. Full details: `docs/API.md`.

## Measured local results

| Measurement | Result | Scope |
|---|---:|---|
| Gross-pay exact match | 1.000 | 30 generated synthetic applications; smoke test only |
| Toy model ROC-AUC | 0.6876 | 1,000 generated numeric rows; artificial outcome |
| Toy model PR-AUC | 0.6317 | Same toy split |
| Toy model Brier | 0.2253 | Same toy split |
| Scoring p50 / p95 / p99 | 0.0020 / 0.0023 / 0.0060 ms | 1,000 in-process calls; not HTTP or Redis rate limiting |

These are not lending performance claims. Reproduce with `make eval`, `python ml/train.py`, and `make bench`. The extraction result is not a held-out, scanned-document, or defect-detection benchmark.

## Architecture

```mermaid
flowchart LR
  UI[React UI] --> API[FastAPI]
  API --> AUTH[API key]
  API --> EX[Extraction]
  EX --> VERIFY[Verification]
  VERIFY --> RULES[Underwriting rules]
  RULES --> RISK[Illustrative risk signal]
  RISK --> MEMO[Human-review memo]
  API --> RAG[Source-linked guideline summaries]
```

## Stack

| Area | Current implementation |
|---|---|
| API | Python 3.11-compatible FastAPI, Pydantic v2 |
| Extraction | Regex/label heuristics; pdfplumber dependency available |
| Risk | scikit-learn toy training script; runtime heuristic |
| Guideline lookup | Small lexical index of cited summaries |
| UI | React 18, TypeScript strict, Vite, TanStack Query |
| Quality | pytest, httpx, Ruff, GitHub Actions |

## Limitations

This is a deliberately scoped educational prototype, not the full production workflow originally envisioned. PostgreSQL/pgvector and Alembic migrations, Redis/Lua rate limiting, RQ workers, LangGraph, local sentence-transformer embeddings, full hybrid RAG, Bedrock/OpenAI provider adapters, OCR for scanned PDFs, PDF source bounding boxes, durable document storage, audit-log persistence, Prometheus metrics, and a full multi-page dashboard are not implemented. API state is process-local memory. Uploads are validated and hashed but not persisted or parsed. The UI is a small application-intake screen and has not been built or browser-tested in this environment.

No HMDA or other real mortgage-outcome dataset was downloaded or used. The ML script uses synthetic numeric data only. The guideline snippets are brief source-linked summaries, not a redistributed guide corpus. No claims are made about approval prediction, fairness, or real-world underwriting accuracy. See `docs/DATA_SOURCES.md`, `docs/DESIGN_DECISIONS.md`, and `docs/EVALUATION.md`.

## Local development

- `make test` — backend tests.
- `make lint` — Ruff checks (install dev dependencies first).
- `python data/scripts/generate_synthetic.py --count 30` — generate watermarked sample PDFs.
- `make eval` — synthetic extraction smoke evaluation.
- `python ml/train.py` — train toy model and write `ml/metrics.json`.
- `make bench` — local in-process scoring latency check.

## License

MIT. Third-party guideline content remains subject to its publisher's terms; this repository links to source pages rather than distributing full manuals.
