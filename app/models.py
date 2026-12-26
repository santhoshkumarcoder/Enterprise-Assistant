"""Validated data contracts (requirements sections 3.4 and 4)."""
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

AgentName = Literal["research", "sql", "rag", "coding"]
Intent = Literal["research", "sql", "rag", "coding", "mixed", "general",
                 "out_of_scope", "clarification_required"]
RoutingStatus = Literal["ready", "finish", "needs_clarification"]
AgentStatus = Literal["success", "partial", "no_evidence", "failed", "needs_clarification"]
WorkflowStatus = Literal["pending", "running", "completed", "partial", "failed",
                         "needs_clarification"]


class UserContext(BaseModel):
    """Set by the server from login, never from the request body."""
    user_id: str
    roles: list[str] = Field(default_factory=list)
    permitted_data_sources: list[str] = Field(default_factory=list)


class UserRequest(BaseModel):
    request_id: str = Field(min_length=1)
    message: str = Field(min_length=1)
    conversation_id: str | None = None


class Task(BaseModel):
    task_id: str = Field(min_length=1)
    agent: AgentName
    task: str = Field(min_length=1)
    depends_on: list[str] = Field(default_factory=list)


class Plan(BaseModel):
    intent: Intent
    tasks: list[Task] = Field(default_factory=list, max_length=6)
    routing_status: RoutingStatus
    clarification_question: str | None = None
    reason: str = Field(description="Short explanation for logs")

    @model_validator(mode="after")
    def check_consistency(self) -> "Plan":
        ids = [t.task_id for t in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("task_id values must be unique")
        done: set[str] = set()
        pending = list(self.tasks)
        while pending:  # rejects unknown dependencies and cycles
            ready = [t for t in pending if set(t.depends_on) <= done]
            if not ready:
                raise ValueError("unknown or circular task dependency")
            done |= {t.task_id for t in ready}
            pending = [t for t in pending if t.task_id not in done]
        if self.routing_status == "needs_clarification":
            if not self.clarification_question or self.tasks:
                raise ValueError("clarification needs a question and no tasks")
        elif self.routing_status == "ready" and not self.tasks:
            raise ValueError("a ready plan needs tasks")
        elif self.routing_status == "finish" and self.tasks:
            raise ValueError("a finish plan must have no tasks")
        return self


class Source(BaseModel):
    source_id: str
    title: str
    reference: str


class ErrorRecord(BaseModel):
    code: str
    agent: str
    message: str
    retryable: bool = False
    task_id: str | None = None


class AgentInput(BaseModel):
    execution_id: str
    task_id: str
    user_context: UserContext
    user_request: str
    task_description: str
    prior_agent_results: dict[str, "AgentResult"] = Field(default_factory=dict)


class AgentResult(BaseModel):
    agent_name: str
    task_id: str
    status: AgentStatus
    summary: str
    result: dict[str, Any] = Field(default_factory=dict)
    sources: list[Source] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    error: ErrorRecord | None = None
    duration_ms: int = 0


AgentInput.model_rebuild()
