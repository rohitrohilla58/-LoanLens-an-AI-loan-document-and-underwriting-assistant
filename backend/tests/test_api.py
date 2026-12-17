from fastapi.testclient import TestClient
from backend.app.main import app
client = TestClient(app)
HEADERS = {"X-API-Key":"synthetic-demo-key-change-me"}

def test_health_is_public(): assert client.get("/health").json()["status"] == "ok"

def test_create_process_and_human_decision():
    payload = {"applicant_name":"Synthetic Borrower","declared_monthly_income":7000,"loan_amount":250000,"property_value":350000,"monthly_debts":500,"monthly_housing_payment":1800,"credit_score":710,"monthly_reserves":12000}
    created = client.post("/api/v1/applications",json=payload,headers=HEADERS); assert created.status_code == 201
    app_id = created.json()["id"]
    assert client.post(f"/api/v1/applications/{app_id}/process",headers=HEADERS).status_code == 202
    assert client.get(f"/api/v1/applications/{app_id}/memo",headers=HEADERS).status_code == 200
    decision = client.post(f"/api/v1/applications/{app_id}/decision",headers=HEADERS,json={"decision":"refer","reason":"Manual document verification required","decided_by":"Demo reviewer"})
    assert decision.json()["status"] == "referred"

def test_api_key_is_required(): assert client.get("/api/v1/applications").status_code == 401
