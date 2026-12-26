"""Real RAG Agent (spec section 8). Retrieval is access-filtered by the vector store
(app/documents/store.py); this module only sees passages the user is already allowed
to read, and turns them into a grounded, cited answer."""
import json
from pathlib import Path
from typing import Protocol

from ..config import Settings
from ..documents.embeddings import Embeddings
from ..documents.models import RetrievedChunk
from ..documents.store import VectorStore
from ..models import AgentInput, AgentResult, ErrorRecord, Source

PROMPTS = Path(__file__).parent.parent / "prompts"


class RagAnswerer(Protocol):
    def answer(self, question: str, evidence: list[dict]) -> tuple[str, int]: ...


class OpenAIRagAnswerer:
    def __init__(self, settings: Settings):
        from langchain_openai import ChatOpenAI

        self.model = ChatOpenAI(model=settings.openai_model,
                                 timeout=settings.model_timeout_seconds,
                                 max_retries=settings.max_retries)
        self.prompt = (PROMPTS / "rag.md").read_text(encoding="utf-8")

    def answer(self, question: str, evidence: list[dict]) -> tuple[str, int]:
        out = self.model.invoke([
            ("system", self.prompt),
            ("human", json.dumps({"question": question, "evidence": evidence}))])
        used = (getattr(out, "usage_metadata", None) or {}).get("total_tokens", 0)
        return out.text, used


class FakeRagAnswerer:
    """Offline stand-in: quotes the top passage. Not a real classifier."""

    def answer(self, question: str, evidence: list[dict]) -> tuple[str, int]:
        top = evidence[0]
        return f"{top['content'][:280]} [{top['source_id']}]", 0


def _evidence_payload(hits: list[RetrievedChunk]) -> list[dict]:
    return [{"source_id": f"{h.document_id}#{h.section}", "document_id": h.document_id,
              "section": h.section, "page": h.page, "content": h.content}
            for h in hits]


def _sources(hits: list[RetrievedChunk], store: VectorStore) -> list[Source]:
    titles: dict[str, str] = {}
    sources = []
    for h in hits:
        if h.document_id not in titles:
            doc = store.get_document(h.document_id)
            titles[h.document_id] = doc.title if doc else h.document_id
        sources.append(Source(source_id=f"{h.document_id}#{h.section}",
                               title=f"{titles[h.document_id]} ({h.section})",
                               reference=f"document {h.document_id} v{h.version}, {h.section}"))
    return sources


def build_rag_agent(*, store: VectorStore, embeddings: Embeddings, answerer: RagAnswerer,
                     settings: Settings):
    def run(data: AgentInput) -> AgentResult:
        allowed_roles = [*data.user_context.roles, f"user:{data.user_context.user_id}"]
        try:
            query_vector = embeddings.embed_query(data.task_description)
            hits = store.similarity_search(query_vector, allowed_roles, settings.rag_top_k)
        except Exception:
            err = ErrorRecord(code="retrieval_failed", agent="rag",
                               message="Document retrieval failed.", retryable=True,
                               task_id=data.task_id)
            return AgentResult(agent_name="rag", task_id=data.task_id, status="failed",
                                summary="The document search could not be completed.",
                                error=err)
        if not hits:
            return AgentResult(
                agent_name="rag", task_id=data.task_id, status="no_evidence",
                summary="No authorised document contains information relevant to this question.",
                warnings=["No matching passages were found."])
        evidence = _evidence_payload(hits)
        try:
            answer, used = answerer.answer(data.task_description, evidence)
        except Exception:
            return AgentResult(
                agent_name="rag", task_id=data.task_id, status="partial",
                summary="Evidence was found but the answer could not be generated.",
                sources=_sources(hits, store),
                warnings=["Answer generation failed; only retrieved evidence is available."])
        return AgentResult(agent_name="rag", task_id=data.task_id, status="success",
                            summary=answer, result={"answer": answer, "token_usage": used},
                            sources=_sources(hits, store))

    return run
