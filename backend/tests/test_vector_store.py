"""Isolated ChromaDB tests."""

import pytest

from services.vector_store import VectorStore


@pytest.fixture
def store(tmp_path):
    return VectorStore(
        db_path=str(tmp_path / "chroma"),
        collection_name="test_collection",
        embedding_dimension=3,
    )


def make_chunk(chunk_id, document_id, filename, vector):
    return {
        "chunk_id": chunk_id,
        "text": f"Text for {chunk_id}",
        "embedding": vector,
        "metadata": {
            "document_id": document_id,
            "filename": filename,
            "page_number": 1,
            "chunk_index": 1,
        },
    }


def test_add_search_and_delete(store):
    stored = store.add_chunks([
        make_chunk("chunk-a", "doc-a", "a.pdf", [1.0, 0.0, 0.0]),
        make_chunk("chunk-b", "doc-b", "b.pdf", [0.0, 1.0, 0.0]),
    ])

    assert stored == 2
    assert store.get_collection_count() == 2

    results = store.search([1.0, 0.0, 0.0], top_k=1)
    assert results[0]["chunk_id"] == "chunk-a"

    filtered = store.search([1.0, 0.0, 0.0], top_k=5, document_id="doc-b")
    assert len(filtered) == 1
    assert filtered[0]["chunk_id"] == "chunk-b"

    assert store.delete_document("doc-a") == 1
    assert store.get_collection_count() == 1


def test_dimension_validation(store):
    with pytest.raises(ValueError):
        store.add_chunks([
            make_chunk("bad", "doc-a", "a.pdf", [1.0, 0.0]),
        ])


def test_placeholder_document_id_is_rejected(store):
    with pytest.raises(ValueError, match="placeholder"):
        store.search([1.0, 0.0, 0.0], top_k=5, document_id="string")


def test_unknown_document_id_is_rejected(store):
    with pytest.raises(ValueError, match="was not found"):
        store.search([1.0, 0.0, 0.0], top_k=5, document_id="missing-document")


def test_empty_search(store):
    assert store.search([1.0, 0.0, 0.0], top_k=5) == []
