import json

from fastapi.testclient import TestClient

from app.agents.mock import default_agents
from app.api.app import create_app
from app.config import Settings
from app.graph import Assistant
from app.llm import FakeLLM

TOKENS = json.dumps({
    "tok_alice": {"user_id": "alice", "roles": ["employee"],
                  "permitted_data_sources": ["sales"]},
    "tok_admin": {"user_id": "admin1", "roles": ["admin"],
                  "permitted_data_sources": ["all"]},
})
ALICE = {"Authorization": "Bearer tok_alice"}


def make_client(**settings_kwargs):
    settings = Settings(api_tokens=TOKENS, **settings_kwargs)
    assistant = Assistant(FakeLLM(), settings, agents=default_agents())
    return TestClient(create_app(settings=settings, assistant=assistant))


def test_health_needs_no_auth():
    client = make_client()
    assert client.get("/health").json() == {"status": "ok"}


def test_messages_requires_auth():
    client = make_client()
    resp = client.post("/messages", json={"request_id": "r1", "message": "Hi"})
    assert resp.status_code == 401


def test_messages_rejects_unknown_token():
    client = make_client()
    resp = client.post("/messages", json={"request_id": "r1", "message": "Hi"},
                        headers={"Authorization": "Bearer nope"})
    assert resp.status_code == 401


def test_send_message_returns_completed_status_and_answer():
    client = make_client()
    resp = client.post("/messages", json={"request_id": "r1", "message": "Hi"},
                        headers=ALICE)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "completed"
    assert body["final_answer"]
    assert body["execution_id"]


def test_send_message_returns_plan_results_and_sources():
    client = make_client()
    resp = client.post("/messages", json={"request_id": "r1", "message": "Show monthly revenue"},
                        headers=ALICE)
    body = resp.json()
    assert body["task_plan"]
    assert body["task_plan"][0]["agent"] == "sql"
    task_id = body["task_plan"][0]["task_id"]
    assert body["agent_results"][task_id]["status"] == "success"
    assert isinstance(body["sources"], list)


def test_message_needing_clarification_then_resume():
    client = make_client()
    resp = client.post("/messages", json={"request_id": "r1", "message": "Show me the sales."},
                        headers=ALICE)
    body = resp.json()
    assert body["status"] == "needs_clarification"
    assert body["clarification_question"]

    resume = client.post(f"/executions/{body['execution_id']}/clarifications",
                          json={"answer": "last quarter"}, headers=ALICE)
    assert resume.status_code == 200
    assert resume.json()["status"] == "completed"


def test_resuming_another_users_execution_is_forbidden():
    client = make_client()
    body = client.post("/messages", json={"request_id": "r1", "message": "Show me the sales."},
                        headers=ALICE).json()
    resp = client.post(f"/executions/{body['execution_id']}/clarifications",
                        json={"answer": "last quarter"},
                        headers={"Authorization": "Bearer tok_admin"})
    assert resp.status_code == 403


def test_conversations_are_listed_per_user():
    client = make_client()
    client.post("/messages", json={"request_id": "r1", "message": "Hi"}, headers=ALICE)
    resp = client.get("/conversations", headers=ALICE)
    assert resp.status_code == 200
    conversations = resp.json()
    assert len(conversations) == 1
    assert conversations[0]["messages"][0]["message"] == "Hi"


def test_conversations_are_isolated_between_users():
    client = make_client()
    client.post("/messages", json={"request_id": "r1", "message": "Hi"}, headers=ALICE)
    resp = client.get("/conversations", headers={"Authorization": "Bearer tok_admin"})
    assert resp.json() == []


def test_submit_feedback():
    client = make_client()
    resp = client.post("/feedback",
                        json={"execution_id": "e1", "helpful": True, "comment": "great"},
                        headers=ALICE)
    assert resp.status_code == 200
    body = resp.json()
    assert body["helpful"] is True
    assert body["execution_id"] == "e1"


def test_rate_limit_returns_429():
    client = make_client(rate_limit_per_minute=1)
    client.post("/messages", json={"request_id": "r1", "message": "Hi"}, headers=ALICE)
    resp = client.post("/messages", json={"request_id": "r2", "message": "Hi"}, headers=ALICE)
    assert resp.status_code == 429


def test_documents_upload_is_rejected_without_configured_storage():
    client = make_client()
    resp = client.post("/documents", params={"document_id": "d1", "title": "T"},
                        files={"file": ("policy.txt", b"hello", "text/plain")}, headers=ALICE)
    assert resp.status_code == 503


def test_streaming_message_emits_sse_events():
    client = make_client()
    with client.stream("POST", "/messages", params={"stream": "true"},
                        json={"request_id": "r1", "message": "Show monthly revenue"},
                        headers=ALICE) as resp:
        text = "".join(resp.iter_text())
    assert "event: plan_created" in text
    assert "event: task_finished" in text
    assert "event: done" in text


def test_streamed_message_is_recorded_in_conversation_history():
    client = make_client()
    with client.stream("POST", "/messages", params={"stream": "true"},
                        json={"request_id": "r1", "message": "Hi"},
                        headers=ALICE) as resp:
        for _ in resp.iter_text():
            pass
    resp = client.get("/conversations", headers=ALICE)
    conversations = resp.json()
    assert len(conversations) == 1
    assert conversations[0]["messages"][0]["message"] == "Hi"
