import pypdfium2 as pdfium
import pytest
from docx import Document as DocxDocument

from app.documents.loaders import (DocumentTooLargeError, ScannedDocumentError,
                                    UnsupportedDocumentError, load_pages)


def test_loads_txt(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("hello world", encoding="utf-8")
    pages = load_pages(p, max_mb=20)
    assert len(pages) == 1
    assert pages[0].text == "hello world"
    assert pages[0].page is None


def test_loads_markdown(tmp_path):
    p = tmp_path / "a.md"
    p.write_text("# Title\nbody", encoding="utf-8")
    pages = load_pages(p, max_mb=20)
    assert "Title" in pages[0].text


def test_loads_docx(tmp_path):
    p = tmp_path / "a.docx"
    doc = DocxDocument()
    doc.add_paragraph("First paragraph.")
    doc.add_paragraph("Second paragraph.")
    doc.save(p)
    pages = load_pages(p, max_mb=20)
    assert "First paragraph." in pages[0].text
    assert "Second paragraph." in pages[0].text


def test_rejects_unsupported_type(tmp_path):
    p = tmp_path / "a.exe"
    p.write_bytes(b"x")
    with pytest.raises(UnsupportedDocumentError):
        load_pages(p, max_mb=20)


def test_rejects_oversized_file(tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes(b"x" * (21 * 1024 * 1024))
    with pytest.raises(DocumentTooLargeError):
        load_pages(p, max_mb=20)


def test_rejects_scanned_pdf_with_no_extractable_text(tmp_path):
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(200, 200)
    p = tmp_path / "scanned.pdf"
    pdf.save(str(p))
    with pytest.raises(ScannedDocumentError):
        load_pages(p, max_mb=20)
