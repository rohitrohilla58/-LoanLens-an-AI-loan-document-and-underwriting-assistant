from datetime import datetime, timezone
from uuid import uuid4
from hashlib import sha256
from fastapi import Depends, FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core import require_api_key, request_id_middleware
from backend.app.schemas import ApplicationCreate, DecisionCreate
from backend.app.services.underwriting import evaluate_rules
from backend.app.services.risk import score_risk
from backend.app.services.rag import search_guidelines

app = FastAPI(title="LoanLens API", version="1.0.0", description="Educational synthetic-data loan review prototype")
app.middleware("http")(request_id_middleware)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])
APPLICATIONS: dict[str, dict] = {}

@app.get("/health")
async def health(): return {"status":"ok"}

@app.get("/ready")
async def ready(): return {"status":"ready","storage":"process-memory demo"}

@app.post("/api/v1/applications", status_code=201)
async def create_application(payload: ApplicationCreate, _: str = Depends(require_api_key)):
    record = payload.model_dump() | {"id":str(uuid4()),"status":"created","created_at":datetime.now(timezone.utc).isoformat(),"documents":[],"decision":None}
    APPLICATIONS[record["id"]] = record
    return record

@app.get("/api/v1/applications")
async def list_applications(_: str = Depends(require_api_key), limit: int = 50, offset: int = 0):
    rows = list(APPLICATIONS.values())
    return {"items":rows[offset:offset+min(limit,100)],"total":len(rows),"limit":limit,"offset":offset}

@app.get("/api/v1/applications/{application_id}")
async def get_application(application_id: str, _: str = Depends(require_api_key)):
    if application_id not in APPLICATIONS: raise HTTPException(404,"Application not found")
    return APPLICATIONS[application_id]

@app.post("/api/v1/applications/{application_id}/documents", status_code=201)
async def upload_document(application_id: str, file: UploadFile = File(...), _: str = Depends(require_api_key)):
    if application_id not in APPLICATIONS: raise HTTPException(404,"Application not found")
    if file.content_type != "application/pdf": raise HTTPException(415,"Only PDF uploads are accepted")
    content = await file.read()
    if len(content) > 10*1024*1024: raise HTTPException(413,"File exceeds 10 MiB")
    digest = sha256(content).hexdigest(); record = {"filename":file.filename,"sha256":digest,"bytes":len(content),"status":"received"}
    if any(item["sha256"] == digest for item in APPLICATIONS[application_id]["documents"]): return {**record,"status":"duplicate"}
    APPLICATIONS[application_id]["documents"].append(record); APPLICATIONS[application_id]["status"] = "uploaded"
    return record

@app.post("/api/v1/applications/{application_id}/process", status_code=202)
async def process_application(application_id: str, _: str = Depends(require_api_key)):
    if application_id not in APPLICATIONS: raise HTTPException(404,"Application not found")
    record = APPLICATIONS[application_id]; checks = evaluate_rules(record)
    risk = score_risk({"back_dti":(record["monthly_housing_payment"]+record["monthly_debts"])/record["declared_monthly_income"],"ltv":record["loan_amount"]/record["property_value"],"credit_score":record["credit_score"]})
    record.update({"status":"needs_review","checks":checks,"risk":risk,"memo":f"# Underwriting review\n\nSynthetic applicant: {record['applicant_name']}\n\n## Summary\nAutomated checks are advisory only.\n\n## Risk signal\n{risk['risk_probability']} (illustrative)\n\n## Human review\nNo lending decision has been made."})
    return {"job_id":str(uuid4()),"status":"completed","application_status":record["status"]}

@app.get("/api/v1/applications/{application_id}/memo")
async def get_memo(application_id: str, _: str = Depends(require_api_key)):
    record = APPLICATIONS.get(application_id)
    if not record: raise HTTPException(404,"Application not found")
    return {"markdown":record.get("memo","Processing has not completed.")}

@app.post("/api/v1/applications/{application_id}/decision")
async def decide(application_id: str, payload: DecisionCreate, _: str = Depends(require_api_key)):
    record = APPLICATIONS.get(application_id)
    if not record: raise HTTPException(404,"Application not found")
    record["decision"] = payload.model_dump() | {"decided_at":datetime.now(timezone.utc).isoformat()}
    record["status"] = {"approve":"approved","refer":"referred","decline":"declined"}[payload.decision]
    return {"status":record["status"],"decision":record["decision"]}

@app.get("/api/v1/guidelines/search")
async def guidelines(q: str): return {"results":search_guidelines(q)}

@app.post("/api/v1/risk/score")
async def risk(payload: dict, _: str = Depends(require_api_key)): return score_risk(payload)
