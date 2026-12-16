from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

QUALITY = {"X-Role": "quality", "X-Actor": "ivanov"}
WAREHOUSE = {"X-Role": "warehouse", "X-Actor": "petrov"}
LAWYER = {"X-Role": "lawyer", "X-Actor": "sidorova"}
SUPPLIER = {"X-Role": "supplier", "X-Actor": "podshipnik"}

CLAIM = {
    "supplier_name": "ООО Подшипник",
    "batch_number": "P-2026-115",
    "delivery_date": "2026-12-01",
    "defect_type": "quality",
    "defect_qty": 50,
    "claim_amount": "75000.00",
}


def create_claim(**fields):
    response = client.post("/api/v1/claims", json={**CLAIM, **fields}, headers=QUALITY)
    assert response.status_code == 201
    return response.json()


def act(claim_id, action, headers, body=None):
    return client.post(f"/api/v1/claims/{claim_id}/actions/{action}", json=body or {}, headers=headers)


def test_health():
    response = client.get("/health")
    assert response.status_code == 201
    assert response.json() == {"status": "ok", "db": "ok"}


def test_create_claim():
    claim = create_claim()
    assert claim["status"] == "draft"
    assert claim["number"].startswith("RC-")
    history = client.get(f"/api/v1/claims/{claim['id']}/history").json()
    assert history[0]["action"] == "create"
    assert history[0]["from_status"] is None


def test_submit_action():
    claim = create_claim()
    response = act(claim["id"], "submit", QUALITY)
    assert response.status_code == 200
    assert response.json()["status"] == "on_inspection"


def test_action_not_allowed_in_state():
    claim = create_claim()
    response = act(claim["id"], "accept", SUPPLIER)
    assert response.status_code == 409
    assert response.json()["error"] == "action_not_allowed"


def test_wrong_role():
    claim = create_claim()
    response = act(claim["id"], "submit", WAREHOUSE)
    assert response.status_code == 403


def test_condition_failed():
    claim = create_claim(defect_qty=0)
    response = act(claim["id"], "submit", QUALITY)
    assert response.status_code == 422
    assert response.json()["error"] == "condition_failed"


def test_full_flow_to_satisfied():
    claim_id = create_claim()["id"]
    act(claim_id, "submit", QUALITY)
    assert act(claim_id, "inspect", WAREHOUSE, {"warehouse_result": "confirmed"}).json()["status"] == "on_inspection"
    assert act(claim_id, "legal_review", LAWYER, {"legal_result": "approved"}).json()["status"] == "inspected"
    sent = act(claim_id, "send", QUALITY).json()
    assert sent["status"] == "sent_to_supplier"
    assert sent["response_deadline"] is not None
    assert act(claim_id, "accept", SUPPLIER).json()["status"] == "satisfied"
    history = client.get(f"/api/v1/claims/{claim_id}/history").json()
    assert [h["action"] for h in history] == ["create", "submit", "inspect", "legal_review", "send", "accept"]


def test_not_found():
    response = client.get("/api/v1/claims/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"
