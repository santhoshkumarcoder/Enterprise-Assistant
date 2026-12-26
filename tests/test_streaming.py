from app.agents.mock import default_agents
from app.api.streaming import events_for_update, stream_execution
from app.config import Settings
from app.graph import Assistant
from app.llm import FakeLLM
from app.models import UserContext, UserRequest

USER = UserContext(user_id="u1")


def test_events_for_update_maps_plan_created():
    events = events_for_update(
        {"task_plan": [{"task_id": "t1", "agent": "sql", "task": "Get revenue",
                        "depends_on": []}], "intent": "sql"})
    assert events == [{"event": "plan_created",
                        "data": {"intent": "sql",
                                 "tasks": [{"task_id": "t1", "agent": "sql",
                                            "task": "Get revenue", "depends_on": []}]}}]


def test_events_for_update_maps_errors():
    err = {"code": "x", "agent": "sql", "message": "bad", "retryable": False, "task_id": "t1"}
    assert events_for_update({"errors": [err]}) == [{"event": "error", "data": err}]


def test_events_for_update_maps_clarification_needed():
    events = events_for_update({"clarification_question": "Which period?"})
    assert events == [{"event": "clarification_needed", "data": {"question": "Which period?"}}]


def test_events_for_update_maps_task_started_and_finished():
    events = events_for_update(
        {"ready_task_ids": ["t1"],
         "agent_results": {"t1": {"agent_name": "sql", "status": "success"}}})
    assert {"event": "task_started", "data": {"task_id": "t1"}} in events
    assert {"event": "task_finished",
            "data": {"task_id": "t1", "agent_name": "sql", "status": "success"}} in events


def test_events_for_update_maps_final_answer_to_tokens_and_done():
    events = events_for_update({"final_answer": "hello world", "status": "completed"})
    tokens = [e for e in events if e["event"] == "answer_token"]
    assert "".join(t["data"]["token"] for t in tokens) == "hello world "
    assert events[-1] == {"event": "done",
                           "data": {"status": "completed", "answer": "hello world"}}


def test_stream_execution_emits_plan_task_and_done_events_in_order():
    assistant = Assistant(FakeLLM(), Settings(), agents=default_agents())
    events = list(stream_execution(
        assistant, UserRequest(request_id="r1", message="Show monthly revenue"), USER))
    names = [e["event"] for e in events]
    assert names[0] == "plan_created"
    assert "task_started" in names
    assert "task_finished" in names
    assert names[-1] == "done"
    assert len({e["execution_id"] for e in events}) == 1


def test_stream_execution_stops_at_clarification_needed():
    assistant = Assistant(FakeLLM(), Settings(), agents=default_agents())
    events = list(stream_execution(
        assistant, UserRequest(request_id="r1", message="Show me the sales."), USER))
    assert events[-1]["event"] == "clarification_needed"
    assert "done" not in [e["event"] for e in events]
