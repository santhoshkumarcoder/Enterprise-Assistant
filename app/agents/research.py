"""Real Research Agent (spec section 6). graph.py's run_task already strips any sql/rag
prior results before calling this agent, so internal data never reaches the search query
or this module; nothing here needs to re-check that."""
import json
from pathlib import Path
from typing import Protocol

from ..config import Settings
from ..models import AgentInput, AgentResult, ErrorRecord, Source
from ..research.models import ResearchSummary, SearchHit
from ..research.search import SearchClient

PROMPTS = Path(__file__).parent.parent / "prompts"


class ResearchSummarizer(Protocol):
    def summarize(self, question: str, evidence: list[dict]) -> tuple[ResearchSummary, int]: ...


def _tokens(msg) -> int:
    return (getattr(msg, "usage_metadata", None) or {}).get("total_tokens", 0)


class OpenAIResearchSummarizer:
    def __init__(self, settings: Settings):
        from langchain_openai import ChatOpenAI

        self.model = ChatOpenAI(model=settings.openai_model,
                                 timeout=settings.model_timeout_seconds,
                                 max_retries=settings.max_retries)
        self.summarizer = self.model.with_structured_output(ResearchSummary,
                                                              method="function_calling",
                                                              include_raw=True)
        self.prompt = (PROMPTS / "research.md").read_text(encoding="utf-8")

    def summarize(self, question: str, evidence: list[dict]) -> tuple[ResearchSummary, int]:
        messages = [("system", self.prompt),
                    ("human", json.dumps({"question": question, "evidence": evidence}))]
        used = 0
        for _ in range(2):  # one repair attempt for invalid output
            out = self.summarizer.invoke(messages)
            used += _tokens(out["raw"])
            if out["parsed"] is not None:
                return out["parsed"], used
            messages.append(("human", f"That summary was invalid: {out['parsing_error']}. "
                                       "Return a corrected summary."))
        raise ValueError("model did not return a valid research summary")


class FakeResearchSummarizer:
    """Offline stand-in: quotes the top result. Not a real summarizer."""

    def summarize(self, question: str, evidence: list[dict]) -> tuple[ResearchSummary, int]:
        top = evidence[0]
        return ResearchSummary(
            summary=f"{top['snippet'][:280]} [{top['source_id']}]",
            key_findings=[top["title"]],
            caveats=["Offline fake summarizer; treat as a placeholder, not real research."],
        ), 0


def _evidence_payload(hits: list[SearchHit]) -> list[dict]:
    return [{"source_id": f"src{i}", "title": h.title, "url": h.url, "snippet": h.snippet,
              "publisher": h.publisher, "published_date": h.published_date}
             for i, h in enumerate(hits, 1)]


def _sources(hits: list[SearchHit]) -> list[Source]:
    return [Source(source_id=f"src{i}", title=h.title, reference=h.url)
            for i, h in enumerate(hits, 1)]


def build_research_agent(*, search: SearchClient, summarizer: ResearchSummarizer,
                          settings: Settings):
    def run(data: AgentInput) -> AgentResult:
        try:
            hits = search.search(data.task_description, settings.research_top_k)
        except Exception:
            err = ErrorRecord(code="search_failed", agent="research",
                               message="The web search could not be completed.",
                               retryable=True, task_id=data.task_id)
            return AgentResult(agent_name="research", task_id=data.task_id, status="failed",
                                summary="The research search could not be completed.",
                                error=err)
        if not hits:
            return AgentResult(
                agent_name="research", task_id=data.task_id, status="no_evidence",
                summary="No search results were found for this question.",
                warnings=["No matching search results were found."])
        evidence = _evidence_payload(hits)
        try:
            result, used = summarizer.summarize(data.task_description, evidence)
        except Exception:
            return AgentResult(
                agent_name="research", task_id=data.task_id, status="partial",
                summary="Search results were found but could not be summarised.",
                sources=_sources(hits),
                warnings=["Summary generation failed; only raw search results are available."])
        return AgentResult(
            agent_name="research", task_id=data.task_id, status="success",
            summary=result.summary,
            result={"key_findings": result.key_findings,
                    "unanswered_questions": result.unanswered_questions,
                    "token_usage": used},
            sources=_sources(hits), warnings=result.caveats)

    return run
