from fastapi.testclient import TestClient
from app.config import Settings
from app.main import build_app
import pytest

KEY="test-only-secret-01234567890"
HEADERS={"X-API-Key":KEY}
PAYLOAD={"email_id":"fixture-1","source":"synthetic","subject":"Project report","body":"Please submit report by 2027-01-15."}

@pytest.fixture
def client(tmp_path):
    config=Settings(api_key=KEY,database_url=f"sqlite:///{tmp_path/'test.db'}")
    with TestClient(build_app(config)) as c:
        yield c

def test_health_and_auth(client):
    assert client.get("/api/health").json()=={"status":"ok"}
    assert client.get("/api/stats").status_code==401
    assert client.get("/api/stats",headers=HEADERS).json()["processed"]==0

def test_end_to_end_duplicate(client):
    first=client.post("/api/workflow/classify",headers=HEADERS,json=PAYLOAD).json()
    assert first["should_create"] and not first["duplicate"]
    done=client.post("/api/workflow/complete",headers=HEADERS,json={"email_id":"fixture-1"}).json()
    assert done["status"]=="mock_task_created"
    repeat=client.post("/api/workflow/classify",headers=HEADERS,json=PAYLOAD).json()
    assert repeat["duplicate"] and not repeat["should_create"]
    assert client.post("/api/workflow/complete",headers=HEADERS,json={"email_id":"fixture-1"}).json()["task"]==done["task"]
    stats=client.get("/api/stats",headers=HEADERS).json()
    assert stats["processed"]==1 and stats["mock_tasks"]==1 and stats["live_tasks"]==0
    assert len(client.get("/api/tasks",headers=HEADERS).json())==1

def test_non_actionable(client):
    result=client.post("/api/test",headers=HEADERS,json={**PAYLOAD,"subject":"Newsletter","body":"Unsubscribe"}).json()
    assert result["status"]=="skipped" and result["task"] is None

def test_invalid_json(client):
    assert client.post("/api/workflow/classify",headers=HEADERS,json={}).status_code==422

def test_model_failure(client,monkeypatch):
    def fail(*args): raise RuntimeError("synthetic secret must not appear")
    monkeypatch.setattr("app.main.classify",fail)
    r=client.post("/api/workflow/classify",headers=HEADERS,json=PAYLOAD).json()
    assert r["status"]=="classification_error"
    errors=client.get("/api/errors",headers=HEADERS).json()
    assert len(errors)==1 and "synthetic secret" not in errors[0]["message"]

def test_trello_failure_and_retry(client,monkeypatch):
    client.post("/api/workflow/classify",headers=HEADERS,json=PAYLOAD)
    import app.main as main
    original=main.create_card
    def fail(*args): raise RuntimeError("connection failed")
    monkeypatch.setattr(main,"create_card",fail)
    assert client.post("/api/workflow/complete",headers=HEADERS,json={"email_id":"fixture-1"}).json()["status"]=="task_error"
    monkeypatch.setattr(main,"create_card",original)
    assert client.post("/api/workflow/complete",headers=HEADERS,json={"email_id":"fixture-1"}).json()["status"]=="mock_task_created"
def test_sheet_destination(tmp_path):
    key="test-only-secret-01234567890"
    config=Settings(api_key=key,database_url=f"sqlite:///{tmp_path/'sheets.db'}",task_destination="sheets",
                    google_sheet_url="https://docs.google.com/spreadsheets/d/test-sheet/edit")
    headers={"X-API-Key":key}
    with TestClient(build_app(config)) as client:
        first=client.post("/api/workflow/classify",headers=headers,json=PAYLOAD).json()
        assert first["should_create"] and first["sheet_row"]["task_title"]
        assert "sender" not in first["sheet_row"] and "body" not in first["sheet_row"]
        assert client.post("/api/workflow/complete",headers=headers,json={"email_id":"fixture-1"}).status_code==409
        payload={"email_id":"fixture-1","sheet_key":first["sheet_row"]["task_key"]}
        done=client.post("/api/workflow/sheet-complete",headers=headers,json=payload).json()
        assert done["status"]=="sheet_task_created" and done["task"]["mode"]=="sheets"
        repeat=client.post("/api/workflow/sheet-complete",headers=headers,json=payload).json()
        assert repeat["task"]==done["task"]
        assert client.get("/api/stats",headers=headers).json()["sheet_tasks"]==1
