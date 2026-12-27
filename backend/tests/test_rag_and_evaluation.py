"""Retrieval and evaluation metric tests."""

import pytest

from services.rag_pipeline import RAGPipeline
from evaluation.evaluate_retrieval import (
    calculate_metrics,
    validate_dataset_against_collection,
)


class FakeEmbedding:
    def generate_embedding(self, text):
        if not text.strip():
            raise ValueError("Question cannot be empty.")
        return [1.0, 0.0]


class FakeStore:
    def get_collection_count(self):
        return 2

    def search(self, query_embedding, top_k=5, document_id=None):
        return [
            {"chunk_id": "chunk-a", "text": "Answer text", "metadata": {"document_id": "doc-a", "filename": "a.pdf", "page_number": 3}, "distance": 0.25},
            {"chunk_id": "chunk-b", "text": "Other text", "metadata": {"document_id": "doc-b", "filename": "b.pdf", "page_number": 1}, "distance": 0.90},
        ]


class EmptyStore:
    def get_collection_count(self):
        return 0

    def search(self, query_embedding, top_k=5, document_id=None):
        return []


def test_threshold_filters_by_distance():
    rag = RAGPipeline(FakeEmbedding(), FakeStore())
    results = rag.retrieve_context("What is the answer?", top_k=5, max_distance=0.80)
    assert [item["chunk_id"] for item in results] == ["chunk-a"]


def test_retrieval_diagnostics_marks_supported_context():
    diagnostics = RAGPipeline(FakeEmbedding(), FakeStore()).retrieve_with_diagnostics(
        "What is the answer?", top_k=5, max_distance=0.80
    )

    assert diagnostics["answerability"] == "supported"
    assert diagnostics["best_distance"] == pytest.approx(0.25)


def test_retrieval_diagnostics_marks_an_empty_index():
    diagnostics = RAGPipeline(FakeEmbedding(), EmptyStore()).retrieve_with_diagnostics(
        "What is the answer?", top_k=5, max_distance=0.80
    )

    assert diagnostics["answerability"] == "no_indexed_documents"
    assert diagnostics["best_distance"] is None


def test_empty_question_is_rejected():
    rag = RAGPipeline(FakeEmbedding(), FakeStore())
    with pytest.raises(ValueError):
        rag.retrieve_context("   ")


def test_literal_string_document_id_is_rejected():
    rag = RAGPipeline(FakeEmbedding(), FakeStore())
    with pytest.raises(ValueError, match="placeholder"):
        rag.retrieve_context("What is the answer?", document_id="string")


def test_context_and_citations_preserve_retrieved_metadata():
    rag = RAGPipeline(FakeEmbedding(), FakeStore())
    chunks = rag.retrieve_context("What is the answer?", max_distance=1.0)
    context, citations = rag.build_context(chunks)

    assert "Answer text" in context
    assert "S1" in context
    assert citations["S1"]["filename"] == "a.pdf"
    assert citations["S1"]["page_number"] == 3
    assert citations["S1"]["chunk_id"] == "chunk-a"


def test_fixed_k_metrics_and_mrr():
    metrics = calculate_metrics(["chunk-a", "chunk-x"], ["chunk-a", "chunk-y"], k=4)
    assert metrics["precision_at_k"] == pytest.approx(0.25)
    assert metrics["recall_at_k"] == pytest.approx(0.5)
    assert metrics["f1_at_k"] == pytest.approx(0.3333333333333333)
    assert metrics["reciprocal_rank"] == pytest.approx(1.0)


def test_evaluation_rejects_stale_chunk_labels():
    with pytest.raises(ValueError, match="Re-index the documents"):
        validate_dataset_against_collection(
            [{"answerable": True, "relevant_chunk_ids": ["missing-chunk"]}],
            {"present-chunk"},
        )


def test_evaluation_allows_unanswerable_questions_without_chunk_labels():
    validate_dataset_against_collection(
        [{"answerable": False, "relevant_chunk_ids": []}],
        set(),
    )
