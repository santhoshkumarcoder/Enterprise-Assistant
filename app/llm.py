"""Model access behind a small interface so tests run without a key."""
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

from .config import Settings
from .models import Plan, Task

PROMPTS = Path(__file__).parent / "prompts"


class LLM(Protocol):
    def plan(self, message: str, clarifications: list[dict]) -> tuple[Plan, int]: ...
    def compose(self, message: str, clarifications: list[dict],
                results: list[dict]) -> tuple[str, int]: ...
    def compose_stream(self, message: str, clarifications: list[dict],
                        results: list[dict]) -> Iterator[str]: ...


def _tokens(msg) -> int:
    return (getattr(msg, "usage_metadata", None) or {}).get("total_tokens", 0)


class OpenAILLM:
    def __init__(self, settings: Settings):
        from langchain_openai import ChatOpenAI

        if not settings.openai_model:
            raise SystemExit("Set OPENAI_MODEL in your .env file.")
        self.model = ChatOpenAI(model=settings.openai_model,
                                timeout=settings.model_timeout_seconds,
                                max_retries=settings.max_retries)
        self.planner = self.model.with_structured_output(Plan, method="function_calling",
                                                    include_raw=True)

    def plan(self, message, clarifications):
        messages = [("system", (PROMPTS / "supervisor.md").read_text(encoding="utf-8")),
                    ("human", json.dumps({"request": message,
                                          "clarifications": clarifications}))]
        used = 0
        for _ in range(2):  # one repair attempt for invalid output
            out = self.planner.invoke(messages)
            used += _tokens(out["raw"])
            if out["parsed"] is not None:
                return out["parsed"], used
            messages.append(("human", f"That plan was invalid: {out['parsing_error']}. "
                                      "Return a corrected plan."))
        raise ValueError("model did not return a valid plan")

    def compose(self, message, clarifications, results):
        out = self.model.invoke([
            ("system", (PROMPTS / "response.md").read_text(encoding="utf-8")),
            ("human", json.dumps({"request": message, "clarifications": clarifications,
                                  "specialist_results": results}, default=str))])
        return out.text, _tokens(out)

    def compose_stream(self, message, clarifications, results):
        messages = [("system", (PROMPTS / "response.md").read_text(encoding="utf-8")),
                    ("human", json.dumps({"request": message, "clarifications": clarifications,
                                          "specialist_results": results}, default=str))]
        for chunk in self.model.stream(messages):
            if chunk.text:
                yield chunk.text


class FakeLLM:
    """Keyword rules for offline demo and tests. Not a real classifier."""
    KEYWORDS = {
        "sql": ("revenue", "sales", "total"),
        "rag": ("policy", "document", "strategy"),
        "research": ("trend", "market", "research"),
        "coding": ("code", "python", "function"),
    }

    def plan(self, message, clarifications):
        text = message.lower()
        if "email" in text:
            return Plan(intent="out_of_scope", routing_status="finish", reason="action"), 0
        if text.strip() == "show me the sales." and not clarifications:
            return Plan(intent="clarification_required",
                        routing_status="needs_clarification",
                        clarification_question="Which period do you mean?",
                        reason="period missing"), 0
        agents = [a for a, words in self.KEYWORDS.items() if any(w in text for w in words)]
        if not agents:
            return Plan(intent="general", routing_status="finish", reason="general"), 0
        tasks = [Task(task_id=f"t{i}", agent=a, task=message) for i, a in enumerate(agents, 1)]
        return Plan(intent=agents[0] if len(agents) == 1 else "mixed", tasks=tasks,
                    routing_status="ready", reason="keywords"), 0

    def compose(self, message, clarifications, results):
        if not results:
            return "I can help with research, data, documents and code. I cannot perform actions.", 0
        return "\n".join(f"- {r['summary']}" for r in results), 0

    def compose_stream(self, message, clarifications, results):
        text, _ = self.compose(message, clarifications, results)
        chunk_size = 20
        for i in range(0, len(text), chunk_size):
            yield text[i:i + chunk_size]
