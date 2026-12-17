from io import BytesIO
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from backend.app.main import app

client = TestClient(app)
HEADERS = {"X-API-Key": "synthetic-demo-key-change-me"}

def payload():
    return {"applicant_name":"Synthetic Borrower","declared_monthly_income":7000,"loan_amount":250000,"property_value":350000,"monthly_debts":500,"monthly_housing_payment":1800,"credit_score":710,"monthly_reserves":12000}

def pdf_bytes(text: str) -> bytes:
    buffer=BytesIO()
    page=canvas.Canvas(buffer)
    y=780
    for line in text.splitlines():
        page.drawString(45,y,line)
        y-=22
    page.save()
    return buffer.getvalue()

def test_health_and_readiness():
    assert client.get("/health").json()["status"]=="ok"
    assert client.get("/ready").json()["storage"]=="sqlite"

def test_create_persists_and_lists_application():
    created=client.post("/api/v1/applications",json=payload(),headers=HEADERS)
    assert created.status_code==201
    app_id=created.json()["id"]
    assert client.get(f"/api/v1/applications/{app_id}",headers=HEADERS).json()["applicant_name"]=="Synthetic Borrower"
    assert client.get("/api/v1/applications",headers=HEADERS).json()["total"]==1

def test_upload_extract_process_and_human_decision():
    created=client.post("/api/v1/applications",json=payload(),headers=HEADERS)
    app_id=created.json()["id"]
    response=client.post(f"/api/v1/applications/{app_id}/documents",headers=HEADERS,data={"document_type":"pay_stub"},files={"file":("synthetic-paystub.pdf",pdf_bytes("SYNTHETIC SAMPLE\nBorrower: Sample Person\nEmployer: Example Works\nGross Pay: $3,500.00\nNet Pay: $2,650.00"),"application/pdf")})
    assert response.status_code==201,response.text
    assert response.json()["extracted_fields"]["gross_pay"]["value"]==3500
    assert client.get(f"/api/v1/applications/{app_id}/fields",headers=HEADERS).json()["items"]
    processed=client.post(f"/api/v1/applications/{app_id}/process",headers=HEADERS)
    assert processed.status_code==202
    assert processed.json()["application_status"]=="needs_review"
    memo=client.get(f"/api/v1/applications/{app_id}/memo",headers=HEADERS).json()["markdown"]
    assert "Human review required" in memo
    decision=client.post(f"/api/v1/applications/{app_id}/decision",headers=HEADERS,json={"decision":"refer","reason":"Additional documents require manual verification","decided_by":"Demo reviewer"})
    assert decision.json()["status"]=="referred"
    assert client.get(f"/api/v1/applications/{app_id}/audit",headers=HEADERS).json()["items"]

def test_upload_rejects_non_pdf_content():
    created=client.post("/api/v1/applications",json=payload(),headers=HEADERS)
    response=client.post(f"/api/v1/applications/{created.json()['id']}/documents",headers=HEADERS,data={"document_type":"pay_stub"},files={"file":("fake.pdf",b"not a pdf","application/pdf")})
    assert response.status_code==415

def test_auth_error_has_request_id_envelope():
    response=client.get("/api/v1/applications")
    assert response.status_code==401
    assert response.json()["error"]["code"]=="unauthorized"
    assert response.json()["error"]["request_id"]

def test_guideline_question_abstains_and_cites():
    found=client.post("/api/v1/guidelines/ask",headers=HEADERS,json={"question":"What are the debt to income ratio limits?"})
    assert found.status_code==200
    assert found.json()["citations"][0]["section_id"]=="B3-6-02"
    unknown=client.post("/api/v1/guidelines/ask",headers=HEADERS,json={"question":"How do lunar eclipses work?"})
    assert unknown.json()["citations"]==[]

def test_processing_is_idempotent_and_decision_requires_review():
    created=client.post("/api/v1/applications",json=payload(),headers=HEADERS)
    app_id=created.json()["id"]
    early=client.post(f"/api/v1/applications/{app_id}/decision",headers=HEADERS,json={"decision":"approve","reason":"Reasonable documentation reviewed","decided_by":"Reviewer"})
    assert early.status_code==409
    first=client.post(f"/api/v1/applications/{app_id}/process",headers=HEADERS)
    second=client.post(f"/api/v1/applications/{app_id}/process",headers=HEADERS)
    assert first.status_code==second.status_code==202
    assert second.json()["status"]=="already_processed"

def test_rate_limit_headers_and_rejection(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_CAPACITY","2")
    monkeypatch.setenv("RATE_LIMIT_REFILL_PER_SECOND","0.01")
    client.get("/api/v1/applications",headers=HEADERS)
    second=client.get("/api/v1/applications",headers=HEADERS)
    third=client.get("/api/v1/applications",headers=HEADERS)
    assert second.headers["X-RateLimit-Limit"]=="2"
    assert third.status_code==429
    assert int(third.headers["Retry-After"])>=1

def test_rate_limit_concurrency_is_atomic(monkeypatch):
    import asyncio
    import httpx
    from backend.app.db import initialize_database
    monkeypatch.setenv("RATE_LIMIT_CAPACITY","10")
    monkeypatch.setenv("RATE_LIMIT_REFILL_PER_SECOND","0.000001")
    initialize_database()
    async def run():
        transport=httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport,base_url="http://test") as async_client:
            return await asyncio.gather(*[async_client.get("/api/v1/applications",headers=HEADERS) for _ in range(25)])
    responses=asyncio.run(run())
    assert sum(response.status_code==200 for response in responses)==10
    assert sum(response.status_code==429 for response in responses)==15
