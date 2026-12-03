"""Retrieval-Augmented Generation retrieval pipeline."""

import logging
import time
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class RAGPipeline:
    def __init__(self, embedding_generator, vector_store):
        self.embedding_generator = embedding_generator
        self.vector_store = vector_store

    def retrieve_context(
        self,
        question: str,
        top_k: int = 5,
        max_distance: float = 1.00,
        document_id: Optional[str] = None,
    ) -> List[Dict]:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty.")
        if not 1 <= top_k <= 20:
            raise ValueError("top_k must be between 1 and 20.")
        if not 0 <= max_distance <= 2:
            raise ValueError("max_distance must be between 0 and 2.")

        normalized_document_id = None
        if document_id is not None:
            if not isinstance(document_id, str):
                raise ValueError("document_id must be a string or null.")
            normalized_document_id = document_id.strip()
            if normalized_document_id:
                if normalized_document_id.lower() == "string":
                    raise ValueError(
                        "document_id='string' is a placeholder; provide a real document ID or use null."
                    )
            else:
                normalized_document_id = None

        question = question.strip()
        query_embedding = self.embedding_generator.generate_embedding(question)

        started = time.perf_counter()
        raw_chunks = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            document_id=normalized_document_id,
        )
        search_latency_ms = (time.perf_counter() - started) * 1000

        relevant_chunks: List[Dict] = []
        seen_ids = set()
        distances = []
        for chunk in raw_chunks:
            chunk_id = chunk["chunk_id"]
            distance = float(chunk["distance"])
            distances.append(distance)
            if chunk_id in seen_ids:
                continue
            seen_ids.add(chunk_id)
            if distance <= max_distance:
                relevant_chunks.append(chunk)

        logger.info(
            "retrieval question=%r document_id=%r collection=%r collection_count=%d "
            "embedding_dimension=%d raw_results=%d distances=%s remaining_after_filter=%d context_chunks=%d latency_ms=%.2f",
            question[:120],
            normalized_document_id,
            getattr(getattr(self.vector_store, "collection", None), "name", "unknown"),
            (
                self.vector_store.get_collection_count()
                if hasattr(self.vector_store, "get_collection_count")
                else len(raw_chunks)
            ),
            len(query_embedding),
            len(raw_chunks),
            ",".join(f"{value:.4f}" for value in distances),
            len(relevant_chunks),
            len(relevant_chunks),
            search_latency_ms,
        )

        return relevant_chunks

    def retrieve_with_diagnostics(
        self,
        question: str,
        top_k: int = 5,
        max_distance: float = 1.00,
        document_id: Optional[str] = None,
    ) -> Dict:
        started = time.perf_counter()
        retrieved = self.retrieve_context(
            question,
            top_k=top_k,
            max_distance=max_distance,
            document_id=document_id,
        )
        latency_ms = (time.perf_counter() - started) * 1000
        return {
            "chunks": retrieved,
            "retrieved_chunks": len(retrieved),
            "latency_ms": round(latency_ms, 2),
            "top_k": top_k,
            "max_distance": max_distance,
            "document_id": document_id,
        }

    def build_context(self, retrieved_chunks: List[Dict]):
        context_parts: List[str] = []
        source_mapping: Dict[str, Dict] = {}

        for index, chunk in enumerate(retrieved_chunks, start=1):
            source_id = f"S{index}"
            metadata = chunk["metadata"]

            source_mapping[source_id] = {
                "source_id": source_id,
                "document_id": metadata.get("document_id") or metadata.get("filename", ""),
                "filename": metadata.get("filename", ""),
                "page_number": metadata.get("page_number"),
                "chunk_id": chunk["chunk_id"],
                "distance": chunk["distance"],
                "text": chunk["text"],
            }

            context_parts.append(
                f"[SOURCE: {source_id}]\n"
                f"Filename: {metadata.get('filename', '')}\n"
                f"Page: {metadata.get('page_number', 'Unknown')}\n"
                f"Document ID: {metadata.get('document_id') or metadata.get('filename', '')}\n"
                f"Content:\n{chunk['text']}"
            )

        return "\n\n".join(context_parts), source_mapping

    def ask(self, question: str, top_k: int = 5, max_distance: float = 1.00, document_id: Optional[str] = None) -> Dict:
        """Return retrieved context and validated source mappings for frontend Puter generation."""
        diagnostics = self.retrieve_with_diagnostics(
            question,
            top_k=top_k,
            max_distance=max_distance,
            document_id=document_id,
        )
        context, source_mapping = self.build_context(diagnostics["chunks"])
        return {
            "question": question.strip(),
            "answer": "" if not context else None,
            "context": context,
            "citations": source_mapping,
            "sources": list(source_mapping.values()),
            "retrieved_chunks": diagnostics["retrieved_chunks"],
            "latency_ms": diagnostics["latency_ms"],
            "top_k": top_k,
            "max_distance": max_distance,
        }
