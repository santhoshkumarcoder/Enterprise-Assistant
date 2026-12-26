from app.agents.rag import FakeRagAnswerer, build_rag_agent
from app.config import Settings
from app.documents.embeddings import FakeEmbeddings
from app.documents.ingest import ingest_shared_document, ingest_user_attachment
from app.documents.store import FakeVectorStore
from app.models import AgentInput, UserContext


def make_agent():
    settings = Settings()
    store = FakeVectorStore()
    emb = FakeEmbeddings()
    agent = build_rag_agent(store=store, embeddings=emb, answerer=FakeRagAnswerer(),
                             settings=settings)
    return agent, store, emb, settings


def seed_policy(tmp_path, store, emb, settings):
    p = tmp_path / "policy.txt"
    p.write_text("Employees get 20 days of annual leave each year.", encoding="utf-8")
    ingest_shared_document(p, document_id="doc1", title="Leave Policy", access_roles=["all"],
                            uploaded_by_roles=["admin"], uploaded_by="admin1", store=store,
                            embeddings=emb, settings=settings)


def task(user, question, task_id="t1"):
    return AgentInput(execution_id="e1", task_id=task_id, user_context=user,
                       user_request="x", task_description=question)


def test_authorised_user_gets_grounded_cited_answer(tmp_path):
    agent, store, emb, settings = make_agent()
    seed_policy(tmp_path, store, emb, settings)
    user = UserContext(user_id="u1", roles=["all"])
    result = agent(task(user, "What is our leave policy?"))
    assert result.status == "success"
    assert "leave" in result.summary.lower()
    assert result.sources and result.sources[0].source_id.startswith("doc1#")


def test_user_without_matching_role_gets_no_evidence(tmp_path):
    agent, store, emb, settings = make_agent()
    seed_policy(tmp_path, store, emb, settings)
    user = UserContext(user_id="u2", roles=["other"])
    result = agent(task(user, "What is our leave policy?"))
    assert result.status == "no_evidence"
    assert not result.sources


def test_private_attachment_only_visible_to_owner(tmp_path):
    agent, store, emb, settings = make_agent()
    p = tmp_path / "notes.txt"
    p.write_text("The project budget is confidential: 500000 dollars.", encoding="utf-8")
    ingest_user_attachment(p, document_id="priv1", title="My notes", user_id="owner",
                            store=store, embeddings=emb, settings=settings)
    question = "What is the project budget?"
    owner_result = agent(task(UserContext(user_id="owner", roles=["employee"]), question, "t1"))
    other_result = agent(task(UserContext(user_id="someone-else", roles=["employee"]),
                               question, "t2"))
    assert owner_result.status == "success"
    assert other_result.status == "no_evidence"


def test_retrieval_failure_is_reported_not_fabricated():
    class BrokenStore:
        def similarity_search(self, *a, **k):
            raise RuntimeError("boom")

        def get_document(self, document_id):
            return None

    agent = build_rag_agent(store=BrokenStore(), embeddings=FakeEmbeddings(),
                             answerer=FakeRagAnswerer(), settings=Settings())
    user = UserContext(user_id="u1", roles=["all"])
    result = agent(task(user, "anything"))
    assert result.status == "failed"
    assert result.error.code == "retrieval_failed"
