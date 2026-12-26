"""Clean extracted text and split it into bounded, overlapping chunks (spec 8.2)."""
import re

from .models import Chunk, RawPage


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_into_chunks(pages: list[RawPage], *, chunk_chars: int, overlap_chars: int,
                       document_id: str, version: int, access_roles: list[str]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in pages:
        text = clean_text(page.text)
        if not text:
            continue
        section = f"Page {page.page}" if page.page else "Document"
        start = 0
        while start < len(text):
            end = min(start + chunk_chars, len(text))
            piece = text[start:end].strip()
            if piece:
                chunks.append(Chunk(document_id=document_id, version=version,
                                     access_roles=access_roles, section=section,
                                     page=page.page, content=piece))
            if end == len(text):
                break
            start = end - overlap_chars
    return chunks
