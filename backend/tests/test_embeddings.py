"""Tests for embedding input and batch validation."""

import numpy as np
import pytest

from services.embeddings import EmbeddingGenerator


class FakeModel:
    def encode(self, value, **kwargs):
        if isinstance(value, list):
            return np.array([[1.0, 0.0] for _ in value])
        return np.array([1.0, 0.0])

    def get_sentence_embedding_dimension(self):
        return 2


def test_empty_text_is_rejected():
    generator = EmbeddingGenerator.__new__(EmbeddingGenerator)
    generator.model = FakeModel()
    generator.model_name = "fake"

    with pytest.raises(ValueError):
        generator.generate_embedding("  ")


def test_batch_preserves_input_count():
    generator = EmbeddingGenerator.__new__(EmbeddingGenerator)
    generator.model = FakeModel()
    generator.model_name = "fake"

    vectors = generator.generate_embeddings(["first", "second"])

    assert len(vectors) == 2
    assert len(vectors[0]) == 2


def test_empty_batch_returns_empty_list():
    generator = EmbeddingGenerator.__new__(EmbeddingGenerator)
    generator.model = FakeModel()
    assert generator.generate_embeddings([]) == []
