# API overview

Application endpoints require `X-API-Key` (default local demo key: `synthetic-demo-key-change-me`).

| Method | Path | Purpose |
|---|---|---|
| GET | `/health`, `/ready` | Liveness and readiness |
| POST | `/api/v1/applications` | Create application record |
| GET | `/api/v1/applications` | List with limit/offset |
| GET | `/api/v1/applications/{id}` | Read application |
| POST | `/api/v1/applications/{id}/documents` | Validate and hash PDF upload |
| POST | `/api/v1/applications/{id}/process` | Run demo checks and create memo |
| GET | `/api/v1/applications/{id}/memo` | Read memo markdown |
| POST | `/api/v1/applications/{id}/decision` | Record a human decision and reason |
| GET | `/api/v1/guidelines/search?q=...` | Search cited guideline summaries |
| POST | `/api/v1/risk/score` | Calculate heuristic signal |

Swagger UI is at `/docs`.
