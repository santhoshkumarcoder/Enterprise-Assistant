import pytest

from app.agents.sql import build_sql_agent
from app.config import Settings
from app.models import AgentInput, UserContext
from app.sql.drafter import FakeSqlDrafter
from app.sql.executor import SQLiteSqlExecutor
from app.sql.models import SqlDraft


def task(question, task_id="t1"):
    return AgentInput(execution_id="e1", task_id=task_id,
                       user_context=UserContext(user_id="u1"),
                       user_request=question, task_description=question)


def test_success_returns_redacted_sql_and_rows():
    agent = build_sql_agent(drafter=FakeSqlDrafter(), executor=SQLiteSqlExecutor(),
                             settings=Settings())
    result = agent(task("What was total revenue by month?"))
    assert result.status == "success"
    assert result.result["row_count"] > 0
    assert "completed" not in result.result["sql"]  # literal redacted
    assert result.result["assumptions"]


def test_unsafe_draft_is_rejected_not_executed():
    class UnsafeDrafter:
        def draft(self, question):
            return SqlDraft(sql="DELETE FROM sales.orders", assumptions=[]), 0

    agent = build_sql_agent(drafter=UnsafeDrafter(), executor=SQLiteSqlExecutor(),
                             settings=Settings())
    result = agent(task("delete everything"))
    assert result.status == "failed"
    assert result.error.code == "validation_failed"


def test_draft_failure_is_reported_not_fabricated():
    class BrokenDrafter:
        def draft(self, question):
            raise RuntimeError("model unavailable")

    agent = build_sql_agent(drafter=BrokenDrafter(), executor=SQLiteSqlExecutor(),
                             settings=Settings())
    result = agent(task("anything"))
    assert result.status == "failed"
    assert result.error.code == "draft_failed"


def test_executor_timeout_propagates_for_graphs_retry_logic():
    class TimingOutExecutor:
        def execute(self, sql):
            raise TimeoutError("statement timeout")

    agent = build_sql_agent(drafter=FakeSqlDrafter(), executor=TimingOutExecutor(),
                             settings=Settings())
    with pytest.raises(TimeoutError):
        agent(task("What was total revenue by month?"))
