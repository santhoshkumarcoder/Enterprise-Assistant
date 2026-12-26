"""Document ingestion: load -> clean -> chunk -> embed -> store (spec 8.2, 8.8).
Only an administrator may add to the shared collection; a user's own attachment is
visible only to that user."""
from pathlib import Path

from ..config import Settings
from .chunking import split_into_chunks
from .embeddings import Embeddings
from .loaders import load_pages
from .models import DocumentMeta, IngestResult
from .store import VectorStore


class IngestPermissionError(Exception):
    pass


def private_roles(user_id: str) -> list[str]:
    return [f"user:{user_id}"]


def ingest_shared_document(path: Path, *, document_id: str, title: str,
                            access_roles: list[str], uploaded_by_roles: list[str],
                            uploaded_by: str, store: VectorStore, embeddings: Embeddings,
                            settings: Settings) -> IngestResult:
    if "admin" not in uploaded_by_roles:
        raise IngestPermissionError(
            "Only administrators can add documents to the shared collection.")
    return _ingest(path, document_id=document_id, title=title, access_roles=access_roles,
                    uploaded_by=uploaded_by, store=store, embeddings=embeddings,
                    settings=settings)


def ingest_user_attachment(path: Path, *, document_id: str, title: str, user_id: str,
                            store: VectorStore, embeddings: Embeddings,
                            settings: Settings) -> IngestResult:
    return _ingest(path, document_id=document_id, title=title,
                    access_roles=private_roles(user_id), uploaded_by=user_id, store=store,
                    embeddings=embeddings, settings=settings)


def delete_document(document_id: str, *, store: VectorStore) -> None:
    store.delete_document(document_id)


def _ingest(path: Path, *, document_id: str, title: str, access_roles: list[str],
            uploaded_by: str, store: VectorStore, embeddings: Embeddings,
            settings: Settings) -> IngestResult:
    existing = store.get_document(document_id)
    version = (existing.version + 1) if existing else 1
    pages = load_pages(path, max_mb=settings.max_document_mb)
    chunks = split_into_chunks(pages, chunk_chars=settings.rag_chunk_chars,
                                overlap_chars=settings.rag_chunk_overlap_chars,
                                document_id=document_id, version=version,
                                access_roles=access_roles)
    vectors = embeddings.embed_documents([c.content for c in chunks]) if chunks else []
    document = DocumentMeta(document_id=document_id, title=title, version=version,
                             access_roles=access_roles, uploaded_by=uploaded_by)
    store.upsert_document(document, chunks, vectors)  # replaces prior chunks (spec 8.8)
    return IngestResult(document_id=document_id, version=version, chunk_count=len(chunks),
                         status="replaced" if existing else "ingested")
