import pytest

from app.config import Settings
from app.documents.embeddings import FakeEmbeddings
from app.documents.ingest import (IngestPermissionError, delete_document,
                                   ingest_shared_document, ingest_user_attachment)
from app.documents.store import FakeVectorStore


@pytest.fixture
def env():
    return Settings(), FakeVectorStore(), FakeEmbeddings()


def test_only_admin_can_add_shared_documents(tmp_path, env):
    settings, store, emb = env
    p = tmp_path / "policy.txt"
    p.write_text("leave policy text", encoding="utf-8")
    with pytest.raises(IngestPermissionError):
        ingest_shared_document(p, document_id="doc1", title="Leave Policy",
                                access_roles=["all"], uploaded_by_roles=["employee"],
                                uploaded_by="u1", store=store, embeddings=emb, settings=settings)


def test_ingest_then_update_replaces_chunks(tmp_path, env):
    settings, store, emb = env
    p = tmp_path / "policy.txt"
    p.write_text("leave policy text " * 50, encoding="utf-8")
    first = ingest_shared_document(p, document_id="doc1", title="Leave Policy",
                                    access_roles=["all"], uploaded_by_roles=["admin"],
                                    uploaded_by="admin1", store=store, embeddings=emb,
                                    settings=settings)
    assert first.status == "ingested" and first.version == 1
    second = ingest_shared_document(p, document_id="doc1", title="Leave Policy",
                                     access_roles=["all"], uploaded_by_roles=["admin"],
                                     uploaded_by="admin1", store=store, embeddings=emb,
                                     settings=settings)
    assert second.status == "replaced" and second.version == 2
    assert len(store.chunks["doc1"]) == second.chunk_count


def test_user_attachment_is_private(tmp_path, env):
    settings, store, emb = env
    p = tmp_path / "notes.txt"
    p.write_text("my private project notes", encoding="utf-8")
    ingest_user_attachment(p, document_id="priv1", title="My notes", user_id="u1", store=store,
                            embeddings=emb, settings=settings)
    doc = store.get_document("priv1")
    assert doc.access_roles == ["user:u1"]


def test_delete_document_removes_it(tmp_path, env):
    settings, store, emb = env
    p = tmp_path / "notes.txt"
    p.write_text("content", encoding="utf-8")
    ingest_user_attachment(p, document_id="priv1", title="Notes", user_id="u1", store=store,
                            embeddings=emb, settings=settings)
    delete_document("priv1", store=store)
    assert store.get_document("priv1") is None
