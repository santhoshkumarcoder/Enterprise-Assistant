"""Extract plain text from supported document formats (spec 8.8)."""
from pathlib import Path

import pypdfium2 as pdfium
from docx import Document as DocxDocument

from .models import SUPPORTED_SUFFIXES, RawPage

MIN_CHARS_PER_PDF_PAGE = 20  # below this, a page is probably a scanned image, not text


class UnsupportedDocumentError(ValueError):
    pass


class DocumentTooLargeError(ValueError):
    pass


class ScannedDocumentError(ValueError):
    pass


def load_pages(path: Path, *, max_mb: int) -> list[RawPage]:
    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > max_mb:
        raise DocumentTooLargeError(f"Document exceeds the {max_mb} MB limit.")
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise UnsupportedDocumentError(f"Unsupported document type: {suffix}")
    if suffix == ".pdf":
        return _load_pdf(path)
    if suffix == ".docx":
        return [RawPage(page=None, text=_load_docx(path))]
    return [RawPage(page=None, text=path.read_text(encoding="utf-8", errors="replace"))]


def _load_pdf(path: Path) -> list[RawPage]:
    pdf = pdfium.PdfDocument(str(path))
    try:
        pages = [RawPage(page=i + 1, text=pdf[i].get_textpage().get_text_range())
                 for i in range(len(pdf))]
    finally:
        pdf.close()
    if pages and sum(len(p.text.strip()) for p in pages) < MIN_CHARS_PER_PDF_PAGE * len(pages):
        raise ScannedDocumentError(
            "This PDF has little or no extractable text (scanned/OCR PDFs are not "
            "supported in version 1).")
    return pages


def _load_docx(path: Path) -> str:
    return "\n".join(p.text for p in DocxDocument(str(path)).paragraphs)
