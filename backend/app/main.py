from __future__ import annotations
import hashlib
import json
import logging
import os
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.app.db import connection, initialize_database, json_dump, row_dict
from backend.app.schemas import ApplicationCreate, DecisionCreate
from backend.app.services.extraction import extract_fields
from backend.app.services.ingestion import extract_pdf
from backend.app.services.llm import get_provider, OfflineProvider
from backend.app.services.rag import search_guidelines
from backend.app.services.risk import score_risk
from backend.app.services.underwriting import evaluate_rules
from backend.app.services.verification import verify_documents

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("loanlens")

@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield

app = FastAPI(title="LoanLens API", version="1.1.0", description="Persistent, offline-first educational loan-document review prototype", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","), allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type", "X-API-Key", "X-Request-ID"])

@app.middleware("http")
async def request_context(request: Request, call_next):
    request.state.request_id = request.headers.get("X-Request-ID", str(uuid4()))
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Response-Time-Ms"] = f"{(time.perf_counter()-started)*1000:.2f}"
    limits = getattr(request.state, "rate_limit", None)
    if limits:
        response.headers["X-RateLimit-Limit"] = str(limits["limit"])
        response.headers["X-RateLimit-Remaining"] = str(limits["remaining"])
    return response

@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"code": "http_error", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": {**detail, "request_id": getattr(request.state, "request_id", "unknown")}}, headers=exc.headers)

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": {"code": "validation_error", "message": "Request validation failed", "details": exc.errors(), "request_id": getattr(request.state, "request_id", "unknown")}})

def now() -> str:
    return datetime.now(timezone.utc).isoformat()

def audit(application_id: str, action: str, payload: dict, actor: str = "system") -> None:
    with connection() as db:
        db.execute("INSERT INTO audit_log VALUES (?,?,?,?,?,?)", (str(uuid4()), application_id, actor, action, json_dump(payload), now()))

async def require_api_key(request: Request, x_api_key: str | None = Header(default=None)) -> str:
    expected = os.getenv("API_KEY", "synthetic-demo-key-change-me")
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(401, {"code": "unauthorized", "message": "A valid X-API-Key is required"})
    if os.getenv("RATE_LIMIT_ENABLED", "true").lower() in {"0", "false", "no"}:
        return x_api_key
    cost = 5 if request.url.path.endswith("/process") else 3 if request.url.path.endswith("/ask") else 1
    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()
    capacity = max(1.0, float(os.getenv("RATE_LIMIT_CAPACITY", "60")))
    refill = max(0.001, float(os.getenv("RATE_LIMIT_REFILL_PER_SECOND", "1")))
    current = time.time()
    try:
        with connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT tokens, updated_at FROM rate_buckets WHERE bucket_key=?", (key_hash,)).fetchone()
            tokens = capacity if row is None else min(capacity, row["tokens"] + max(0, current-row["updated_at"])*refill)
            if tokens < cost:
                retry = max(1, int((cost-tokens)/refill)+1)
                db.execute("ROLLBACK")
                raise HTTPException(429, {"code": "rate_limit_exceeded", "message": "Request rate limit exceeded"}, headers={"Retry-After": str(retry), "X-RateLimit-Limit": str(int(capacity)), "X-RateLimit-Remaining": str(int(tokens))})
            remaining = tokens-cost
            request.state.rate_limit = {"limit": int(capacity), "remaining": max(0, int(remaining))}
            db.execute("INSERT INTO rate_buckets(bucket_key,tokens,updated_at) VALUES(?,?,?) ON CONFLICT(bucket_key) DO UPDATE SET tokens=excluded.tokens, updated_at=excluded.updated_at", (key_hash, remaining, current))
            db.execute("COMMIT")
    except HTTPException:
        raise
    except Exception:
        logger.exception("Rate limiter unavailable; allowing request (fail-open)")
    return x_api_key

def get_application(application_id: str) -> dict:
    with connection() as db:
        row = db.execute("SELECT * FROM applications WHERE id=?", (application_id,)).fetchone()
    result = row_dict(row)
    if result is None:
        raise HTTPException(404, {"code": "not_found", "message": "Application not found"})
    if result.get("decision_json"):
        result["decision"] = json.loads(result.pop("decision_json"))
    else:
        result.pop("decision_json", None)
    return result

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/ready")
async def ready():
    initialize_database()
    with connection() as db:
        db.execute("SELECT 1")
    return {"status": "ready", "storage": "sqlite"}

@app.post("/api/v1/applications", status_code=201)
async def create_application(payload: ApplicationCreate, _: str = Depends(require_api_key)):
    record = payload.model_dump()
    application_id, timestamp = str(uuid4()), now()
    with connection() as db:
        db.execute("INSERT INTO applications(id,applicant_name,declared_monthly_income,loan_amount,property_value,monthly_debts,monthly_housing_payment,credit_score,monthly_reserves,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,'created',?,?)", (application_id, record["applicant_name"], record["declared_monthly_income"], record["loan_amount"], record["property_value"], record["monthly_debts"], record["monthly_housing_payment"], record["credit_score"], record["monthly_reserves"], timestamp, timestamp))
    audit(application_id, "application.created", {"fields": list(record)})
    return get_application(application_id)

@app.get("/api/v1/applications")
async def list_applications(_: str = Depends(require_api_key), limit: int = 50, offset: int = 0, status: str | None = None, q: str | None = None):
    limit, offset = min(max(limit, 1), 100), max(offset, 0)
    clauses, params = [], []
    if status:
        clauses.append("status=?"); params.append(status)
    if q:
        clauses.append("applicant_name LIKE ?"); params.append(f"%{q[:100]}%")
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with connection() as db:
        total = db.execute("SELECT COUNT(*) FROM applications"+where, params).fetchone()[0]
        rows = db.execute("SELECT id,applicant_name,status,declared_monthly_income,loan_amount,property_value,created_at,updated_at FROM applications"+where+" ORDER BY created_at DESC LIMIT ? OFFSET ?", [*params, limit, offset]).fetchall()
    return {"items": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}

@app.get("/api/v1/applications/{application_id}")
async def application_detail(application_id: str, _: str = Depends(require_api_key)):
    return get_application(application_id)

@app.post("/api/v1/applications/{application_id}/documents", status_code=201)
async def upload_document(application_id: str, file: UploadFile = File(...), document_type: str = Form(...), _: str = Depends(require_api_key)):
    application = get_application(application_id)
    if application["status"] in {"approved", "referred", "declined"}:
        raise HTTPException(409, {"code": "application_finalized", "message": "Documents cannot be changed after a human decision"})
    if document_type not in {"pay_stub", "bank_statement", "loan_application_form"}:
        raise HTTPException(422, {"code": "invalid_document_type", "message": "Unsupported document type"})
    if file.content_type != "application/pdf":
        raise HTTPException(415, {"code": "unsupported_media_type", "message": "Only PDF documents are accepted"})
    max_upload_bytes = max(1, int(os.getenv("MAX_UPLOAD_MB", "10"))) * 1024 * 1024
    content = await file.read(max_upload_bytes+1)
    if len(content) > max_upload_bytes:
        raise HTTPException(413, {"code": "file_too_large", "message": "PDF exceeds the configured size limit"})
    if not content.startswith(b"%PDF-"):
        raise HTTPException(415, {"code": "invalid_pdf", "message": "File content is not a valid PDF"})
    digest = hashlib.sha256(content).hexdigest()
    upload_root = Path(os.getenv("UPLOAD_DIR", "uploads"))
    destination_dir = upload_root / application_id
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / f"{digest}.pdf"
    with connection() as db:
        duplicate = db.execute("SELECT id,document_type,filename,sha256,page_count,is_scanned FROM documents WHERE application_id=? AND sha256=?", (application_id, digest)).fetchone()
    if duplicate:
        return {**dict(duplicate), "status": "duplicate"}
    created_file = not destination.exists()
    if created_file:
        destination.write_bytes(content)
    try:
        extracted_text, page_count, scanned = extract_pdf(destination)
    except Exception as exc:
        if created_file:
            destination.unlink(missing_ok=True)
        raise HTTPException(422, {"code": "pdf_parse_failed", "message": "Unable to read this PDF"}) from exc
    fields = extract_fields(extracted_text)
    document_id, timestamp = str(uuid4()), now()
    try:
        with connection() as db:
            db.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?,?)", (document_id, application_id, document_type, (file.filename or "document.pdf")[:255], str(destination), digest, page_count, int(scanned), extracted_text, timestamp))
            for name, field in fields.items():
                db.execute("INSERT INTO extracted_fields VALUES(?,?,?,?,?,?,?,?,?)", (str(uuid4()), application_id, document_id, name, json_dump(field["value"]), float(field.get("confidence", .5)), field.get("page", 1), field.get("extractor", "heuristic"), timestamp))
            db.execute("UPDATE applications SET status='uploaded',updated_at=? WHERE id=? AND status NOT IN ('approved','referred','declined')", (timestamp, application_id))
    except Exception:
        if created_file:
            destination.unlink(missing_ok=True)
        raise HTTPException(409, {"code": "duplicate_document", "message": "This exact PDF has already been uploaded to the application"})
    audit(application_id, "document.uploaded", {"document_id": document_id, "type": document_type, "sha256": digest, "page_count": page_count, "is_scanned": scanned, "field_count": len(fields)})
    return {"id": document_id, "document_type": document_type, "filename": file.filename, "sha256": digest, "page_count": page_count, "is_scanned": scanned, "extracted_fields": fields}

@app.get("/api/v1/applications/{application_id}/documents")
async def list_documents(application_id: str, _: str = Depends(require_api_key)):
    get_application(application_id)
    with connection() as db:
        rows = db.execute("SELECT id,document_type,filename,sha256,page_count,is_scanned,created_at FROM documents WHERE application_id=? ORDER BY created_at", (application_id,)).fetchall()
    return {"items": [dict(row) for row in rows]}

@app.get("/api/v1/applications/{application_id}/fields")
async def list_fields(application_id: str, _: str = Depends(require_api_key)):
    get_application(application_id)
    with connection() as db:
        rows = db.execute("SELECT id,document_id,name,value_json,confidence,page,extractor,created_at FROM extracted_fields WHERE application_id=? ORDER BY created_at", (application_id,)).fetchall()
    return {"items": [{**dict(row), "value": json.loads(row["value_json"])} for row in rows]}

@app.get("/api/v1/applications/{application_id}/checks")
async def list_checks(application_id: str, _: str = Depends(require_api_key)):
    get_application(application_id)
    with connection() as db:
        rows = db.execute("SELECT * FROM check_results WHERE application_id=? ORDER BY created_at", (application_id,)).fetchall()
    return {"items": [{**dict(row), "observed": json.loads(row["observed_json"]) if row["observed_json"] else None, "threshold": json.loads(row["threshold_json"]) if row["threshold_json"] else None} for row in rows]}

@app.get("/api/v1/applications/{application_id}/risk")
async def get_risk(application_id: str, _: str = Depends(require_api_key)):
    get_application(application_id)
    with connection() as db:
        row = db.execute("SELECT payload_json FROM audit_log WHERE application_id=? AND action='risk.scored' ORDER BY created_at DESC LIMIT 1", (application_id,)).fetchone()
    return json.loads(row[0]) if row else {"status": "not_scored"}

@app.get("/api/v1/applications/{application_id}/status")
async def get_status(application_id: str, _: str = Depends(require_api_key)):
    record = get_application(application_id)
    return {"id": application_id, "status": record["status"], "updated_at": record["updated_at"]}

@app.post("/api/v1/applications/{application_id}/process", status_code=202)
async def process_application(application_id: str, _: str = Depends(require_api_key)):
    record = get_application(application_id)
    if record["status"] in {"approved", "referred", "declined"}:
        raise HTTPException(409, {"code": "application_finalized", "message": "A human decision has already been recorded"})
    if record["status"] == "needs_review":
        with connection() as db:
            existing = db.execute("SELECT id FROM memos WHERE application_id=? LIMIT 1", (application_id,)).fetchone()
        if existing:
            return {"job_id": existing["id"], "status": "already_processed", "application_status": "needs_review"}
    with connection() as db:
        documents = db.execute("SELECT document_type,extracted_text FROM documents WHERE application_id=?", (application_id,)).fetchall()
    by_type = {}
    for doc in documents:
        by_type[doc["document_type"]] = {name: item["value"] for name, item in extract_fields(doc["extracted_text"]).items()}
    checks = evaluate_rules(record)
    verification = verify_documents(by_type.get("pay_stub", {}), by_type.get("bank_statement", {}), record)
    required = {"pay_stub", "bank_statement", "loan_application_form"}
    present = {doc["document_type"] for doc in documents}
    for missing in sorted(required-present):
        verification.append({"rule_id": f"missing_{missing}", "status": "warn", "observed": False, "threshold": True, "message": f"Required document is missing: {missing.replace('_',' ')}."})
    back_dti = (record["monthly_housing_payment"]+record["monthly_debts"])/record["declared_monthly_income"]
    ltv = record["loan_amount"]/record["property_value"]
    reserve_months = record["monthly_reserves"]/max(record["monthly_housing_payment"], 1)
    risk = score_risk({"back_dti": back_dti, "ltv": ltv, "credit_score": record["credit_score"], "reserve_months": reserve_months})
    timestamp = now()
    memo = ["# Underwriting review memo", "", f"**Application:** `{application_id}`", f"**Applicant:** {record['applicant_name']}", f"**Generated:** {timestamp}", "", "## Executive summary", "This is an advisory document-review summary. A human reviewer must independently assess the source documents and applicable lending policy.", "", "## Financial ratios", "| Measure | Observed | Interpretation |", "|---|---:|---|", f"| Front-end DTI | {record['monthly_housing_payment']/record['declared_monthly_income']:.1%} | Housing payment / declared monthly income |", f"| Back-end DTI | {back_dti:.1%} | Housing plus other monthly debt / declared monthly income |", f"| LTV | {ltv:.1%} | Loan amount / property value |", f"| Reserves | {reserve_months:.1f} months | Reserves / housing payment |", "", "## Underwriting rule results"]
    for item in checks:
        memo.append(f"- **{item['rule_id']} — {item['status'].upper()}:** {item['message']}" + (f" (Source: {item['guideline_ref']})" if item.get("guideline_ref") else ""))
    memo += ["", "## Document consistency"]
    for item in verification:
        memo.append(f"- **{item['rule_id']} — {item['status'].upper()}:** {item['message']}")
    memo += ["", "## Review-priority indicator", f"- Index: **{risk['risk_index']}/100** ({risk['review_band']})", "- Main contributing factors:"]
    memo.extend([f"  - {factor['factor']}: {factor['points']} points" for factor in risk["top_factors"]])
    memo += ["", "## Human review required", "No automated approve, refer, or decline decision has been made.", "", "## Disclaimer", risk["disclaimer"], "This educational prototype is not validated for real lending decisions."]
    markdown = "\n".join(memo)
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE applications SET status='needs_review',updated_at=? WHERE id=?", (timestamp, application_id))
        db.execute("DELETE FROM check_results WHERE application_id=?", (application_id,))
        for item in [*checks, *verification]:
            db.execute("INSERT INTO check_results VALUES(?,?,?,?,?,?,?,?,?)", (str(uuid4()), application_id, item["rule_id"], item["status"], json_dump(item.get("observed")), json_dump(item.get("threshold")), item["message"], item.get("guideline_ref"), timestamp))
        db.execute("INSERT INTO memos VALUES(?,?,?,?)", (str(uuid4()), application_id, markdown, timestamp))
        db.execute("INSERT INTO audit_log VALUES(?,?,?,?,?,?)", (str(uuid4()), application_id, "system", "risk.scored", json_dump(risk), timestamp))
        db.execute("COMMIT")
    audit(application_id, "application.processed", {"document_count": len(documents), "rule_count": len(checks)+len(verification)})
    with connection() as db:
        memo_row = db.execute("SELECT id FROM memos WHERE application_id=? ORDER BY created_at DESC LIMIT 1", (application_id,)).fetchone()
    return {"job_id": memo_row["id"], "status": "completed", "application_status": "needs_review", "risk": risk}

@app.get("/api/v1/applications/{application_id}/memo")
async def get_memo(application_id: str, _: str = Depends(require_api_key)):
    get_application(application_id)
    with connection() as db:
        row = db.execute("SELECT markdown,created_at FROM memos WHERE application_id=? ORDER BY created_at DESC LIMIT 1", (application_id,)).fetchone()
    return {"markdown": row["markdown"], "created_at": row["created_at"]} if row else {"markdown": "Processing has not completed."}

@app.get("/api/v1/applications/{application_id}/audit")
async def get_audit(application_id: str, _: str = Depends(require_api_key)):
    get_application(application_id)
    with connection() as db:
        rows = db.execute("SELECT actor,action,payload_json,created_at FROM audit_log WHERE application_id=? ORDER BY created_at DESC", (application_id,)).fetchall()
    return {"items": [{**dict(row), "payload": json.loads(row["payload_json"])} for row in rows]}

@app.post("/api/v1/applications/{application_id}/decision")
async def decide(application_id: str, payload: DecisionCreate, _: str = Depends(require_api_key)):
    record = get_application(application_id)
    if record["status"] != "needs_review":
        raise HTTPException(409, {"code": "review_not_ready", "message": "Process the application before recording a human decision"})
    if record.get("decision"):
        raise HTTPException(409, {"code": "decision_exists", "message": "A human decision is already recorded"})
    timestamp, decision_id = now(), str(uuid4())
    status = {"approve": "approved", "refer": "referred", "decline": "declined"}[payload.decision]
    decision = payload.model_dump() | {"decided_at": timestamp}
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO human_decisions VALUES(?,?,?,?,?,?)", (decision_id, application_id, payload.decision, payload.reason, payload.decided_by, timestamp))
        db.execute("UPDATE applications SET status=?,decision_json=?,updated_at=? WHERE id=?", (status, json_dump(decision), timestamp, application_id))
        db.execute("INSERT INTO audit_log VALUES(?,?,?,?,?,?)", (str(uuid4()), application_id, payload.decided_by, "human.decision_recorded", json_dump({"decision": payload.decision, "reason": payload.reason}), timestamp))
        db.execute("COMMIT")
    return {"status": status, "decision": decision}

@app.get("/api/v1/guidelines/search")
async def guidelines(q: str):
    return {"results": search_guidelines(q)}

@app.post("/api/v1/guidelines/ask")
async def ask_guidelines(payload: dict, _: str = Depends(require_api_key)):
    question = str(payload.get("question", "")).strip()
    if not question or len(question) > 1000:
        raise HTTPException(422, {"code": "invalid_question", "message": "Provide a question up to 1000 characters"})
    results = search_guidelines(question, limit=3)
    if not results:
        return {"answer": "Not found in the indexed guideline summaries. No answer is inferred.", "citations": []}
    citations = [{"section_id": item["section_id"], "title": item["title"], "page": item.get("page"), "url": item["url"], "snippet": item["text"][:500]} for item in results]
    provider = get_provider()
    answer = await provider.answer(question, citations)
    return {"answer": answer, "citations": citations, "mode": "offline_extractive" if isinstance(provider, OfflineProvider) else "configured_llm_with_retrieved_context"}

@app.post("/api/v1/risk/score")
async def risk(payload: dict, _: str = Depends(require_api_key)):
    return score_risk(payload)

@app.get("/metrics")
@app.get("/api/v1/metrics")
async def metrics():
    with connection() as db:
        counts = db.execute("SELECT status,COUNT(*) AS count FROM applications GROUP BY status").fetchall()
        documents = db.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    return {"applications_by_status": {row["status"]: row["count"] for row in counts}, "documents_total": documents}
