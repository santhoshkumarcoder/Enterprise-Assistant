"""Real Coding Agent (spec section 9). Generates, explains, and reviews code as text only;
it never executes code or writes to the filesystem (spec 9.7)."""
import json
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, Field

from ..config import Settings
from ..models import AgentInput, AgentResult, ErrorRecord

PROMPTS = Path(__file__).parent.parent / "prompts"


class CodingResponse(BaseModel):
    proposed_code: str = ""
    explanation: str = Field(min_length=1)
    issues: list[str] = Field(default_factory=list)
    suggested_tests: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    test_status: Literal["not_run"] = "not_run"


class CodingAssistant(Protocol):
    def generate(self, task: str, context: list[str]) -> tuple[CodingResponse, int]: ...


def _tokens(msg) -> int:
    return (getattr(msg, "usage_metadata", None) or {}).get("total_tokens", 0)


class OpenAICodingAssistant:
    def __init__(self, settings: Settings):
        from langchain_openai import ChatOpenAI

        self.model = ChatOpenAI(model=settings.openai_model,
                                 timeout=settings.model_timeout_seconds,
                                 max_retries=settings.max_retries)
        self.assistant = self.model.with_structured_output(CodingResponse,
                                                             method="function_calling",
                                                             include_raw=True)
        self.prompt = (PROMPTS / "coding.md").read_text(encoding="utf-8")

    def generate(self, task: str, context: list[str]) -> tuple[CodingResponse, int]:
        messages = [("system", self.prompt),
                    ("human", json.dumps({"task": task, "context": context}))]
        used = 0
        for _ in range(2):  # one repair attempt for invalid output
            out = self.assistant.invoke(messages)
            used += _tokens(out["raw"])
            if out["parsed"] is not None:
                return out["parsed"], used
            messages.append(("human", f"That response was invalid: {out['parsing_error']}. "
                                       "Return a corrected response."))
        raise ValueError("model did not return a valid coding response")


class FakeCodingAssistant:
    """Offline stand-in: a fixed review/skeleton. Not a real coding model."""

    def generate(self, task: str, context: list[str]) -> tuple[CodingResponse, int]:
        return CodingResponse(
            explanation=f"Offline fake response for: {task}. No real model was used.",
            issues=["This is a placeholder review; no real static analysis was performed."],
            suggested_tests=["Add a test for the primary success path.",
                              "Add a test for an empty or invalid input."],
        ), 0


def build_coding_agent(*, assistant: CodingAssistant, settings: Settings):
    def run(data: AgentInput) -> AgentResult:
        context = [r.summary for r in data.prior_agent_results.values()]
        try:
            response, used = assistant.generate(data.task_description, context)
        except Exception:
            err = ErrorRecord(code="coding_failed", agent="coding",
                               message="The coding response could not be generated.",
                               task_id=data.task_id)
            return AgentResult(agent_name="coding", task_id=data.task_id, status="failed",
                                summary="The coding task could not be completed.", error=err)
        return AgentResult(
            agent_name="coding", task_id=data.task_id, status="success",
            summary=response.explanation,
            result={"proposed_code": response.proposed_code,
                    "suggested_tests": response.suggested_tests,
                    "dependencies": response.dependencies,
                    "test_status": response.test_status, "token_usage": used},
            warnings=response.issues)

    return run
