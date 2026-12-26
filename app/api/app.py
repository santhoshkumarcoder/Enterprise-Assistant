"""FastAPI app wiring the Phase 5 endpoints (spec 12.4).

Every endpoint except /health requires a bearer token; UserContext always
comes from the authenticator, never trusted from the request body
(spec 4.1).
"""
import json
import tempfile
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..agents.factory import build_agents
from ..config import Settings, load_settings
from ..documents.embeddings import OpenAIEmbeddings
from ..documents.ingest import (IngestPermissionError, ingest_shared_document,
                                 ingest_user_attachment)
from ..documents.store import PGVectorStore
from ..graph import Assistant
from ..llm import FakeLLM, OpenAILLM
from ..models import UserContext, UserRequest
from .auth import TokenAuthenticator
from .ratelimit import RateLimitExceeded, RateLimiter
from .store import ConversationStore, FeedbackStore
from .streaming import stream_execution


class MessageIn(BaseModel):
    request_id: str
    message: str
    conversation_id: str | None = None


class ClarificationIn(BaseModel):
    answer: str


class FeedbackIn(BaseModel):
    execution_id: str
    helpful: bool
    comment: str | None = None


def execution_view(state: dict) -> dict:
    return {"execution_id": state["execution_id"], "status": state.get("status"),
            "final_answer": state.get("final_answer"),
            "clarification_question": state.get("clarification_question"),
            "intent": state.get("intent"), "task_plan": state.get("task_plan") or [],
            "agent_results": state.get("agent_results") or {},
            "sources": state.get("sources") or [], "errors": state.get("errors") or []}


def create_app(settings: Settings | None = None, assistant: Assistant | None = None,
               offline: bool = False) -> FastAPI:
    settings = settings or load_settings()
    authenticator = TokenAuthenticator(settings)
    limiter = RateLimiter(settings)
    conversations = ConversationStore()
    feedback = FeedbackStore()
    if assistant is None:
        llm = FakeLLM() if offline else OpenAILLM(settings)
        assistant = Assistant(llm, settings, agents=build_agents(settings, offline=offline))

    app = FastAPI(title="Enterprise Multi-Agent Assistant")

    allow_origins = [origin.strip() for origin in settings.cors_allow_origins.split(",") if origin.strip()]
    if allow_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allow_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def current_user(authorization: str | None = Header(default=None)) -> UserContext:
        try:
            return authenticator.authenticate(authorization)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

    def rate_limited_user(user: UserContext = Depends(current_user)) -> UserContext:
        try:
            limiter.check(user.user_id)
        except RateLimitExceeded as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc
        return user

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/messages")
    def send_message(body: MessageIn, stream: bool = False,
                      user: UserContext = Depends(rate_limited_user)):
        request = UserRequest(request_id=body.request_id, message=body.message,
                              conversation_id=body.conversation_id)
        if stream:
            def events():
                execution_id = None
                for event in stream_execution(assistant, request, user):
                    execution_id = event["execution_id"]
                    yield f"event: {event['event']}\ndata: {json.dumps(event)}\n\n"
                if execution_id is not None:
                    state = assistant.view(execution_id)
                    conversations.record(user.user_id, execution_id, body.conversation_id,
                                         body.message, state)
            return StreamingResponse(events(), media_type="text/event-stream")
        try:
            state = assistant.start(request, user)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        conversations.record(user.user_id, state["execution_id"], body.conversation_id,
                             body.message, state)
        return execution_view(state)

    @app.post("/executions/{execution_id}/clarifications")
    def reply_to_clarification(execution_id: str, body: ClarificationIn,
                                user: UserContext = Depends(rate_limited_user)):
        try:
            state = assistant.resume(execution_id, body.answer, user)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        conversations.record(user.user_id, execution_id, state.get("conversation_id"),
                             body.answer, state)
        return execution_view(state)

    @app.post("/documents")
    async def upload_document(file: UploadFile, document_id: str, title: str,
                              shared: bool = False,
                              user: UserContext = Depends(rate_limited_user)):
        if not settings.database_url_app:
            raise HTTPException(status_code=503,
                               detail="Document storage is not configured.")
        store = PGVectorStore(settings.database_url_app, settings.embedding_dimensions)
        embeddings = OpenAIEmbeddings(settings.embedding_model)
        suffix = Path(file.filename or "").suffix
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(await file.read())
            tmp_path = Path(tmp.name)
        try:
            if shared:
                result = ingest_shared_document(
                    tmp_path, document_id=document_id, title=title, access_roles=["all"],
                    uploaded_by_roles=user.roles, uploaded_by=user.user_id, store=store,
                    embeddings=embeddings, settings=settings)
            else:
                result = ingest_user_attachment(
                    tmp_path, document_id=document_id, title=title, user_id=user.user_id,
                    store=store, embeddings=embeddings, settings=settings)
        except IngestPermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        finally:
            tmp_path.unlink(missing_ok=True)
        return result.model_dump()

    @app.get("/conversations")
    def list_conversations(user: UserContext = Depends(rate_limited_user)):
        return conversations.list_for_user(user.user_id)

    @app.post("/feedback")
    def submit_feedback(body: FeedbackIn, user: UserContext = Depends(rate_limited_user)):
        return feedback.add(user.user_id, body.execution_id, body.helpful, body.comment)

    return app
