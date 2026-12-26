"""Chunk storage and retrieval (spec 8.2, 8.8). Access control is enforced in SQL:
a chunk is only returned when its access_roles array overlaps the caller's roles."""
from typing import Protocol

from .models import Chunk, DocumentMeta, RetrievedChunk

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    version INT NOT NULL,
    access_roles TEXT[] NOT NULL,
    uploaded_by TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS document_chunks (
    chunk_id BIGSERIAL PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    version INT NOT NULL,
    access_roles TEXT[] NOT NULL,
    section TEXT NOT NULL,
    page INT,
    content TEXT NOT NULL,
    embedding VECTOR({dim}) NOT NULL
);

CREATE INDEX IF NOT EXISTS document_chunks_access_roles_idx
    ON document_chunks USING GIN (access_roles);
"""


class VectorStore(Protocol):
    def upsert_document(self, document: DocumentMeta, chunks: list[Chunk],
                         embeddings: list[list[float]]) -> None: ...

    def get_document(self, document_id: str) -> DocumentMeta | None: ...

    def delete_document(self, document_id: str) -> None: ...

    def similarity_search(self, query_embedding: list[float], access_roles: list[str],
                           k: int) -> list[RetrievedChunk]: ...


class PGVectorStore:
    """Real store backed by PostgreSQL + the pgvector extension."""

    def __init__(self, database_url: str, dimensions: int):
        import psycopg2
        from pgvector.psycopg2 import register_vector

        self.conn = psycopg2.connect(database_url)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute(SCHEMA.format(dim=dimensions))
        register_vector(self.conn)

    def upsert_document(self, document: DocumentMeta, chunks: list[Chunk],
                         embeddings: list[list[float]]) -> None:
        with self.conn.cursor() as cur:
            cur.execute(
                """INSERT INTO documents (document_id, title, version, access_roles,
                       uploaded_by, updated_at)
                   VALUES (%s, %s, %s, %s, %s, now())
                   ON CONFLICT (document_id) DO UPDATE SET
                       title = EXCLUDED.title, version = EXCLUDED.version,
                       access_roles = EXCLUDED.access_roles,
                       uploaded_by = EXCLUDED.uploaded_by, updated_at = now()""",
                (document.document_id, document.title, document.version,
                 document.access_roles, document.uploaded_by))
            cur.execute("DELETE FROM document_chunks WHERE document_id = %s",
                        (document.document_id,))
            for chunk, embedding in zip(chunks, embeddings):
                cur.execute(
                    """INSERT INTO document_chunks
                           (document_id, version, access_roles, section, page, content,
                            embedding)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (chunk.document_id, chunk.version, chunk.access_roles, chunk.section,
                     chunk.page, chunk.content, embedding))

    def get_document(self, document_id: str) -> DocumentMeta | None:
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT document_id, title, version, access_roles, uploaded_by
                   FROM documents WHERE document_id = %s""", (document_id,))
            row = cur.fetchone()
        if row is None:
            return None
        return DocumentMeta(document_id=row[0], title=row[1], version=row[2],
                             access_roles=list(row[3]), uploaded_by=row[4])

    def delete_document(self, document_id: str) -> None:
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM documents WHERE document_id = %s", (document_id,))

    def similarity_search(self, query_embedding: list[float], access_roles: list[str],
                           k: int) -> list[RetrievedChunk]:
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT document_id, version, access_roles, section, page, content,
                          1 - (embedding <=> %s) AS score
                   FROM document_chunks
                   WHERE access_roles && %s
                   ORDER BY embedding <=> %s
                   LIMIT %s""",
                (query_embedding, access_roles, query_embedding, k))
            rows = cur.fetchall()
        return [RetrievedChunk(document_id=r[0], version=r[1], access_roles=list(r[2]),
                                section=r[3], page=r[4], content=r[5], score=float(r[6]))
                for r in rows]


class FakeVectorStore:
    """In-memory store for tests. Same access-filtering contract as PGVectorStore, using
    cosine similarity computed in Python instead of pgvector."""

    def __init__(self):
        self.documents: dict[str, DocumentMeta] = {}
        self.chunks: dict[str, list[tuple[Chunk, list[float]]]] = {}

    def upsert_document(self, document: DocumentMeta, chunks: list[Chunk],
                         embeddings: list[list[float]]) -> None:
        self.documents[document.document_id] = document
        self.chunks[document.document_id] = list(zip(chunks, embeddings))

    def get_document(self, document_id: str) -> DocumentMeta | None:
        return self.documents.get(document_id)

    def delete_document(self, document_id: str) -> None:
        self.documents.pop(document_id, None)
        self.chunks.pop(document_id, None)

    def similarity_search(self, query_embedding: list[float], access_roles: list[str],
                           k: int) -> list[RetrievedChunk]:
        roles = set(access_roles)
        candidates = []
        for pairs in self.chunks.values():
            for chunk, embedding in pairs:
                if roles & set(chunk.access_roles):
                    candidates.append((chunk, _cosine(query_embedding, embedding)))
        candidates.sort(key=lambda pair: pair[1], reverse=True)
        return [RetrievedChunk(**chunk.model_dump(), score=score)
                for chunk, score in candidates[:k]]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0
