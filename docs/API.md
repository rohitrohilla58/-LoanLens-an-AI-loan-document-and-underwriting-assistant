# API reference

Base prefix: /api/v1. Application/review endpoints require X-API-Key. Local default: synthetic-demo-key-change-me; override with API_KEY.

## Error envelope

    {"error":{"code":"not_found","message":"Application not found","request_id":"..."}}

Validation errors use validation_error and include field details. Every response carries X-Request-ID and X-Response-Time-Ms. Authenticated success responses include X-RateLimit-Limit and X-RateLimit-Remaining; rejections include Retry-After.

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | /health | No | Liveness |
| GET | /ready | No | SQLite readiness |
| GET | /metrics, /api/v1/metrics | No | Application/document counts |
| POST | /applications | Yes | Create application |
| GET | /applications?limit=50&offset=0&status=...&q=... | Yes | Search and paginate |
| GET | /applications/{id} | Yes | Application detail |
| POST | /applications/{id}/documents | Yes | Multipart PDF: file and document_type |
| GET | /applications/{id}/documents | Yes | Document metadata |
| GET | /applications/{id}/fields | Yes | Extracted values and confidence |
| POST | /applications/{id}/process | Yes | Synchronous idempotent processing |
| GET | /applications/{id}/status | Yes | Current status |
| GET | /applications/{id}/checks, /risk, /memo, /audit | Yes | Review artifacts |
| POST | /applications/{id}/decision | Yes | Human approve/refer/decline |
| GET | /guidelines/search?q=... | No | Search indexed sources |
| POST | /guidelines/ask | Yes | Cited answer or abstention |
| POST | /risk/score | Yes | Review-priority indicator |

Swagger UI is at /docs.

## Processing and decision semantics

The pipeline persists checks, memo and audit events and leaves the application in needs_review. Repeated processing returns already_processed. Finalized applications cannot be reprocessed or have documents changed. A human decision requires a reviewer name and reason; a second decision is rejected. The API does not offer an automated approve/decline path.

## Rate limiting

Default bucket: 60 tokens, refill 1 token/second. Ordinary authenticated requests cost 1; /process costs 5 and /guidelines/ask costs 3. API keys are hashed for bucket identifiers. SQLite BEGIN IMMEDIATE serializes updates. Limiter storage failures are logged and fail open.
