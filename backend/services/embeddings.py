"""Sentence Transformer embedding service."""

from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingGenerator:
    """Generates normalized embeddings with a single loaded model instance."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def generate_embedding(self, text: str) -> List[float]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Text cannot be empty.")

        try:
            embedding = self.model.encode(text, normalize_embeddings=True)
        except Exception as error:
            raise RuntimeError("Embedding generation failed.") from error

        vector = embedding.astype(float).tolist() if isinstance(embedding, np.ndarray) else embedding.tolist()
        self._validate_dimension(vector)
        return vector

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("All texts must be non-empty strings.")

        try:
            embeddings = self.model.encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                normalize_embeddings=True,
            )
        except Exception as error:
            raise RuntimeError("Batch embedding generation failed.") from error

        vectors = embeddings.tolist()
        if len(vectors) != len(texts):
            raise RuntimeError("Embedding count does not match input chunk count.")

        for vector in vectors:
            self._validate_dimension(vector)
        return vectors

    def _validate_dimension(self, vector: List[float]) -> None:
        expected = self.get_embedding_dimension()
        if len(vector) != expected:
            raise RuntimeError(
                f"Invalid embedding dimension: expected {expected}, received {len(vector)}."
            )

    def get_embedding_dimension(self) -> int:
        return int(self.model.get_sentence_embedding_dimension())
