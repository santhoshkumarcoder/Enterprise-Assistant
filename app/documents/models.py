"""Validated data contracts for document ingestion and retrieval (spec section 8)."""
from typing import Literal

from pydantic import BaseModel, Field

SUPPORTED_SUFFIXES = (".pdf", ".docx", ".txt", ".md")


class RawPage(BaseModel):
    """One unit of extracted text before chunking: a PDF page, or the whole file."""
    page: int | None = None
    text: str


class Chunk(BaseModel):
    document_id: str = Field(min_length=1)
    version: int = Field(ge=1)
    access_roles: list[str] = Field(min_length=1)
    section: str
    page: int | None = None
    content: str = Field(min_length=1)


class RetrievedChunk(Chunk):
    score: float = 0.0


class DocumentMeta(BaseModel):
    document_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    version: int = Field(ge=1)
    access_roles: list[str] = Field(min_length=1)
    uploaded_by: str = Field(min_length=1)


class IngestResult(BaseModel):
    document_id: str
    version: int
    chunk_count: int
    status: Literal["ingested", "replaced"]
