"""Phase 1 placeholders. Each is replaced by a real agent in Phases 2 to 4."""
from ..models import AgentInput, AgentResult


def _mock(name: str):
    def run(data: AgentInput) -> AgentResult:
        return AgentResult(
            agent_name=name, task_id=data.task_id, status="success",
            summary=f"MOCK {name} result for task {data.task_id}; no real tool was used.",
            warnings=["Placeholder data from a mock agent."])
    return run


def default_agents() -> dict:
    return {name: _mock(name) for name in ("research", "sql", "rag", "coding")}
