"""PDF extraction and chunking tests."""

import fitz
import pytest

from services.chunking import create_chunks
from services.pdf_processor import extract_pdf_content


def create_pdf_bytes(text: str, encrypted: bool = False):
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    if encrypted:
        document.saveIncr()
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


def test_extracts_pdf_page_text():
    pdf_bytes = create_pdf_bytes("This is a test document page.")
    document = extract_pdf_content(pdf_bytes, "test.pdf")

    assert document["filename"] == "test.pdf"
    assert document["total_pages"] == 1
    assert "test document" in document["pages"][0]["text"]


def test_rejects_invalid_signature():
    with pytest.raises(ValueError, match="signature"):
        extract_pdf_content(b"not-a-pdf", "bad.pdf")


def test_chunks_preserve_metadata():
    document = {
        "document_id": "doc-123",
        "filename": "test.pdf",
        "upload_date": "2026-12-02T00:00:00Z",
        "pages": [{"page_number": 2, "text": "A sufficiently long test paragraph with enough words to create one stable chunk."}],
    }
    chunks = create_chunks(document)

    assert chunks
    assert chunks[0]["chunk_id"].startswith("chunk_")
    assert chunks[0]["metadata"]["document_id"] == "doc-123"
    assert chunks[0]["metadata"]["page_number"] == 2
