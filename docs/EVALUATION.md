# Evaluation

No external HMDA model evaluation, scanned-document OCR benchmark, hybrid retrieval benchmark, Redis rate-limit benchmark, or browser end-to-end benchmark has been performed.

After generating 30 synthetic applications, `eval/results/extraction.json` recorded 30 applications and 1.0 gross-pay exact-match accuracy. This is a generated-document smoke check, not a held-out production metric. `ml/metrics.json` records the toy model result from 1,000 generated rows: ROC-AUC 0.6876, PR-AUC 0.6317 and Brier score 0.2253. These measure recovery of an artificial label-generating process only.

A local in-process scoring benchmark (1,000 calls) recorded p50 0.0020 ms, p95 0.0023 ms and p99 0.0060 ms in one run. This is not HTTP throughput or Redis rate-limiter performance and is machine/run specific. Run `make eval`, `python ml/train.py` and `make bench` to reproduce the respective outputs.
