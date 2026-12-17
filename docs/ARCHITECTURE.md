# Architecture

```mermaid
flowchart LR
 UI[React client] --> API[FastAPI]
 API --> AUTH[API key check]
 API --> EX[Heuristic extraction]
 EX --> VERIFY[Consistency checks]
 VERIFY --> RULES[Explainable rules]
 RULES --> RISK[Illustrative risk signal]
 RISK --> MEMO[Human-review memo]
 API --> GUIDES[Source-linked guideline summaries]
```

The demo stores records in process memory. PDF uploads are MIME/size checked and hashed, but bytes are not persisted or parsed. Processing computes illustrative checks and a deterministic risk signal synchronously. Only the explicit decision endpoint records a final human outcome.
