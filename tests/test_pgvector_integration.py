"""Integration test against a real Postgres + pgvector (docker compose up -d db).
Auto-skips when the database is unreachable, so the rest of the suite stays offline."""
import pytest

from app.config import Settings
from app.documents.embeddings import FakeEmbeddings
from app.documents.ingest import delete_document, ingest_shared_document
from app.documents.store import PGVectorStore

DATABASE_URL = ("postgresql://assistant_app:assistant_app_local_only@localhost:5432/"
                "assistant?connect_timeout=2")
DIMENSIONS = 64


@pytest.fixture
def store():
    try:
        s = PGVectorStore(DATABASE_URL, DIMENSIONS)
    except Exception:
        pytest.skip("Postgres is not reachable at localhost:5432 (run: docker compose up -d db)")
    yield s
    with s.conn.cursor() as cur:
        cur.execute("DELETE FROM documents WHERE document_id LIKE 'test-%'")


def test_round_trip_ingest_search_and_delete(tmp_path, store):
    settings = Settings(rag_chunk_chars=1000, rag_chunk_overlap_chars=0)
    emb = FakeEmbeddings(dimensions=DIMENSIONS)
    p = tmp_path / "policy.txt"
    p.write_text("Employees get twenty days of annual leave each year.", encoding="utf-8")

    result = ingest_shared_document(p, document_id="test-doc1", title="Leave Policy",
                                     access_roles=["all"], uploaded_by_roles=["admin"],
                                     uploaded_by="admin1", store=store, embeddings=emb,
                                     settings=settings)
    assert result.status == "ingested"

    hits = store.similarity_search(emb.embed_query("annual leave policy"), ["all"], k=3)
    assert any(h.document_id == "test-doc1" for h in hits)

    hits_denied = store.similarity_search(emb.embed_query("annual leave policy"), ["other"], k=3)
    assert not any(h.document_id == "test-doc1" for h in hits_denied)

    delete_document("test-doc1", store=store)
    assert store.get_document("test-doc1") is None
