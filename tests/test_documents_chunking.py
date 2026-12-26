from app.documents.chunking import clean_text, split_into_chunks
from app.documents.models import RawPage


def test_clean_text_collapses_whitespace():
    assert clean_text("a   b\r\n\r\n\r\nc") == "a b\n\nc"


def test_split_into_chunks_respects_size_and_tags_page():
    pages = [RawPage(page=1, text="word " * 100)]
    chunks = split_into_chunks(pages, chunk_chars=100, overlap_chars=20, document_id="d1",
                                version=1, access_roles=["all"])
    assert len(chunks) > 1
    assert all(len(c.content) <= 100 for c in chunks)
    assert all(c.page == 1 and c.section == "Page 1" for c in chunks)
    assert all(c.document_id == "d1" and c.version == 1 and c.access_roles == ["all"]
               for c in chunks)


def test_split_into_chunks_skips_blank_pages():
    pages = [RawPage(page=1, text="   \n\n  "), RawPage(page=2, text="real content")]
    chunks = split_into_chunks(pages, chunk_chars=100, overlap_chars=10, document_id="d1",
                                version=1, access_roles=["all"])
    assert len(chunks) == 1
    assert chunks[0].page == 2


def test_section_label_without_page_number():
    pages = [RawPage(page=None, text="content")]
    chunks = split_into_chunks(pages, chunk_chars=100, overlap_chars=10, document_id="d1",
                                version=1, access_roles=["all"])
    assert chunks[0].section == "Document"
