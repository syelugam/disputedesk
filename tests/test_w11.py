import pytest

pytestmark = pytest.mark.w11


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from dd.api import app

    return TestClient(app)


def test_health(client):
    assert client.get("/health").json() == {"ok": True}


def test_triage_and_approval_flow(client):
    r = client.post("/disputes/triage", json={"card_id": "K1000", "product": "credit",
                                              "text": "I was charged twice by QuickRide, two charges of $18.40."})
    assert r.status_code == 200 and r.json()["brief"]["reason_code"] == "12.6"
    pending = client.get("/approvals").json()
    assert pending
    first = pending[0]["id"]
    assert client.post(f"/approvals/{first}", json={"approve": True, "reviewer": "rams"}).json()["status"] == "approved"
    assert client.post(f"/approvals/{first}", json={"approve": True, "reviewer": "rams"}).status_code == 409


def test_input_validation(client):
    assert client.post("/disputes/triage", json={"card_id": "x", "product": "credit", "text": "hi"}).status_code == 422


def test_policy_endpoint(client):
    r = client.post("/policy/ask", json={"question": "Above what amount does a provisional credit need a second approver?"})
    assert r.status_code == 200 and r.json()["sources"]
