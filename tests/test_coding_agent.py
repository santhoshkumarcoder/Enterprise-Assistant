from app.agents.coding import CodingResponse, FakeCodingAssistant, build_coding_agent
from app.config import Settings
from app.models import AgentInput, UserContext


def task(question, task_id="t1"):
    return AgentInput(execution_id="e1", task_id=task_id,
                       user_context=UserContext(user_id="u1"),
                       user_request=question, task_description=question)


def test_success_reports_not_run_test_status_and_issues_as_warnings():
    agent = build_coding_agent(assistant=FakeCodingAssistant(), settings=Settings())
    result = agent(task("Review this function for bugs"))
    assert result.status == "success"
    assert result.result["test_status"] == "not_run"
    assert result.warnings  # the fake's placeholder issue note


def test_prior_agent_results_are_passed_as_context():
    captured = {}

    class RecordingAssistant:
        def generate(self, task, context):
            captured["context"] = context
            return CodingResponse(explanation="ok"), 0

    from app.models import AgentResult
    agent = build_coding_agent(assistant=RecordingAssistant(), settings=Settings())
    data = AgentInput(execution_id="e1", task_id="t2", user_context=UserContext(user_id="u1"),
                       user_request="x", task_description="write a test",
                       prior_agent_results={"t1": AgentResult(agent_name="sql", task_id="t1",
                                                               status="success",
                                                               summary="revenue was $100")})
    agent(data)
    assert captured["context"] == ["revenue was $100"]


def test_assistant_failure_is_reported_not_fabricated():
    class BrokenAssistant:
        def generate(self, task, context):
            raise RuntimeError("model unavailable")

    agent = build_coding_agent(assistant=BrokenAssistant(), settings=Settings())
    result = agent(task("anything"))
    assert result.status == "failed"
    assert result.error.code == "coding_failed"
