# Evaluation report

Measurements below were generated in the authoring environment on synthetic samples or local in-process requests. They are engineering checks, not estimates of performance on real mortgage files.

## Extraction and defect detection

Command: make eval. The seeded dataset contained 20 synthetic applications; six were in the held-out test split. On those six applications, the extractor matched 126 labelled fields exactly.

| Document / mode | Fields | Exact | Normalized |
|---|---:|---:|---:|
| Bank statement, scanned | 6 | 1.0000 | 1.0000 |
| Bank statement, text PDF | 30 | 1.0000 | 1.0000 |
| Loan application form, text PDF | 42 | 1.0000 | 1.0000 |
| Pay stub, scanned | 16 | 1.0000 | 1.0000 |
| Pay stub, text PDF | 32 | 1.0000 | 1.0000 |

No loan application form happened to be scanned in this small test subset. Defect detection: 3 TP, 0 FP, 0 FN; precision 1.0000, recall 1.0000. This is a controlled synthetic benchmark, not real-document performance.

## Guideline retrieval

Command: PYTHONPATH=. python eval/rag_eval.py. Forty questions mapped to one of three curated source sections.

| Retriever | Hit@1 | Hit@3 | Hit@5 | MRR |
|---|---:|---:|---:|---:|
| Term overlap | 0.9000 | 0.9750 | 0.9750 | 0.9333 |
| TF-IDF sparse vectors | 0.9500 | 0.9750 | 0.9750 | 0.9625 |
| RRF hybrid of the two sparse methods | 0.9000 | 0.9750 | 0.9750 | 0.9375 |

RRF did not improve on TF-IDF hit@1. This is sparse retrieval, not neural dense retrieval. Corpus size is three summaries, not the complete Selling Guide.

## Rate limiter

Command: make bench. 500 requests per case, concurrency 40, ASGI in-process against SQLite:

| Mode | Throughput | p50 | p95 | p99 |
|---|---:|---:|---:|---:|
| Disabled | 719.80 req/s | 46.850 ms | 55.781 ms | 59.079 ms |
| SQLite token bucket enabled | 180.62 req/s | 212.635 ms | 301.690 ms | 304.991 ms |

Machine: Linux x86_64, Python 3.13.5. Single-process local measurement, not multi-host Redis capacity.

## Tests and model status

make test completed with **17 passed** and **83% total backend/app coverage**. Tests cover API flow, PDF validation, extraction, rules, audit, human decisions, limiter rejection/concurrency, guideline abstention/citations and HMDA ETL filters.

No HMDA CSV was downloaded. ml/metrics.json records not_run; no HMDA ROC-AUC, PR-AUC, Brier, calibration, SHAP or fairness audit is claimed.

Reproduce with make eval, make bench, make test. Optional model workflow: make data-hmda && make etl-hmda && make train.
