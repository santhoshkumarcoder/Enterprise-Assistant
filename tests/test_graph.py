import time

import pytest
from pydantic import ValidationError

from app.agents.mock import default_agents
from app.config import Settings
from app.graph import Assistant
from app.llm import FakeLLM
from app.models import AgentResult, Plan, Task, UserContext, UserRequest

USER = UserContext(user_id="u1")


def ask(message, **kwargs):
    assistant = Assistant(kwargs.pop("llm", FakeLLM()), **kwargs)
    return assistant, assistant.start(UserRequest(request_id="r1", message=message), USER)


def agents_run(state):
    return sorted(r["agent_name"] for r in state.get("agent_results", {}).values())


@pytest.mark.parametrize("message,expected", [
    ("Show monthly revenue", ["sql"]),
    ("What is our leave policy?", ["rag"]),
    ("Latest industry trends", ["research"]),
    ("Review this Python function", ["coding"]),
    ("Compare revenue with the market", ["research", "sql"]),
    ("Hi", []),
    ("Email this to my manager", []),
])
def test_routing(message, expected):
    _, state = ask(message)
    assert agents_run(state) == expected
    assert state["status"] == "completed"
    assert state["final_answer"]


def test_clarification_pauses_and_resumes_same_execution():
    assistant, state = ask("Show me the sales.")
    assert state["status"] == "needs_clarification"
    done = assistant.resume(state["execution_id"], "last quarter", USER)
    assert done["execution_id"] == state["execution_id"]
    assert done["status"] == "completed"
    assert agents_run(done) == ["sql"]


def test_other_user_cannot_resume():
    assistant, state = ask("Show me the sales.")
    with pytest.raises(PermissionError):
        assistant.resume(state["execution_id"], "June", UserContext(user_id="u2"))


def test_failed_agent_gives_partial_result_and_is_disclosed():
    agents = default_agents()
    agents["research"] = lambda data: 1 / 0
    _, state = ask("Compare revenue with the market", agents=agents)
    assert state["status"] == "partial"
    assert "research: The research agent failed." in state["final_answer"]
    assert "ZeroDivision" not in state["final_answer"]


def test_transient_errors_retry_with_a_limit():
    calls = []

    def flaky(data):
        calls.append(1)
        raise TimeoutError

    agents = default_agents()
    agents["sql"] = flaky
    _, state = ask("Show revenue", agents=agents, settings=Settings(max_retries=1))
    assert len(calls) == 2
    assert state["status"] == "failed"


class LongChainLLM(FakeLLM):
    def plan(self, message, clarifications):
        return Plan(intent="mixed", routing_status="ready", reason="test", tasks=[
            Task(task_id="t1", agent="sql", task="a"),
            Task(task_id="t2", agent="rag", task="b", depends_on=["t1"]),
            Task(task_id="t3", agent="research", task="c", depends_on=["t2"]),
        ]), 0


def test_step_limit_stops_tasks():
    # t1 and t2 run (2 real tasks * 2 steps each + 2 supervisor/final-dispatch steps = 6),
    # which crosses the limit of 4 before t3's turn, so only t3 is skipped.
    _, state = ask("x", llm=LongChainLLM(), settings=Settings(max_workflow_steps=4))
    assert state["status"] == "partial"
    assert any(e["code"] == "step_limit" for e in state["errors"])
    assert state["agent_results"]["t1"]["status"] == "success"
    assert state["agent_results"]["t2"]["status"] == "success"
    assert state["agent_results"]["t3"]["error"]["code"] == "step_limit"


def test_independent_tasks_run_in_parallel():
    starts = {}

    def make_agent(name, delay):
        def run(data):
            starts[name] = time.monotonic()
            time.sleep(delay)
            return AgentResult(agent_name=name, task_id=data.task_id, status="success",
                                summary=f"{name} done")
        return run

    agents = default_agents()
    agents["sql"] = make_agent("sql", 0.2)
    agents["research"] = make_agent("research", 0.2)
    started = time.monotonic()
    _, state = ask("Compare revenue with the market", agents=agents)
    elapsed = time.monotonic() - started
    assert state["status"] == "completed"
    assert elapsed < 0.35  # would be >= 0.4 if sql and research ran sequentially
    assert abs(starts["sql"] - starts["research"]) < 0.1


class ChainLLM(FakeLLM):
    def plan(self, message, clarifications):
        return Plan(intent="mixed", routing_status="ready", reason="test", tasks=[
            Task(task_id="t2", agent="research", task="market", depends_on=["t1"]),
            Task(task_id="t1", agent="sql", task="revenue")]), 0


def test_dependencies_run_in_order_and_research_gets_no_internal_data():
    order, seen = [], {}
    agents = default_agents()
    for name in ("sql", "research"):
        real = agents[name]

        def spy(data, name=name, real=real):
            order.append(name)
            seen[name] = data
            return real(data)

        agents[name] = spy
    ask("secret internal figures", llm=ChainLLM(), agents=agents)
    assert order == ["sql", "research"]
    assert seen["research"].prior_agent_results == {}
    assert seen["research"].user_request == ""


def test_failed_dependency_stops_dependent_task():
    agents = default_agents()
    agents["sql"] = lambda data: 1 / 0
    _, state = ask("x", llm=ChainLLM(), agents=agents)
    assert state["agent_results"]["t2"]["error"]["code"] == "dependency_failed"


@pytest.mark.parametrize("tasks", [
    [Task(task_id="t1", agent="sql", task="a", depends_on=["t9"])],
    [Task(task_id="t1", agent="sql", task="a"), Task(task_id="t1", agent="rag", task="b")],
])
def test_bad_plans_are_rejected(tasks):
    with pytest.raises(ValidationError):
        Plan(intent="mixed", tasks=tasks, routing_status="ready", reason="x")


def test_message_length_limit():
    with pytest.raises(ValueError):
        ask("x" * 50, settings=Settings(max_message_chars=10))


def test_node_boundaries_are_traced(caplog):
    with caplog.at_level("INFO", logger="assistant"):
        _, state = ask("Hi")
    assert "node=supervisor" in caplog.text
    assert "node=dispatch" in caplog.text
    assert "node=respond" in caplog.text
    assert state["execution_id"] in caplog.text
    assert "duration_ms=" in caplog.text
