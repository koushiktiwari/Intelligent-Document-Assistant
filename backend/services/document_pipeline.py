"""PDF document ingestion pipeline."""

import hashlib
from datetime import datetime, timezone
from typing import Dict

from config import CHROMA_DB_PATH, CHROMA_COLLECTION, EMBEDDING_MODEL
from services.pdf_processor import extract_pdf_content
from services.chunking import create_chunks
from services.embeddings import EmbeddingGenerator
from services.vector_store import VectorStore


class DocumentPipeline:
    def __init__(
        self,
        db_path: str = CHROMA_DB_PATH,
        collection_name: str = CHROMA_COLLECTION,
    ):
        self.embedding_generator = EmbeddingGenerator(model_name=EMBEDDING_MODEL)
        self.vector_store = VectorStore(
            db_path=db_path,
            collection_name=collection_name,
            embedding_dimension=self.embedding_generator.get_embedding_dimension(),
        )

    def process_document(self, pdf_bytes: bytes, filename: str) -> Dict:
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Filename is required.")

        document_id = hashlib.sha256(
            f"{filename.strip()}:{hashlib.sha256(pdf_bytes).hexdigest()}".encode("utf-8")
        ).hexdigest()[:24]
        uploaded_at = datetime.now(timezone.utc).isoformat()

        document = extract_pdf_content(pdf_bytes, filename.strip())
        document["document_id"] = document_id
        document["upload_date"] = uploaded_at

        chunks = create_chunks(document)
        if not chunks:
            raise ValueError("No text chunks could be generated from this PDF.")

        chunk_texts = [chunk["text"] for chunk in chunks]
        embeddings = self.embedding_generator.generate_embeddings(chunk_texts)

        for chunk, embedding in zip(chunks, embeddings):
            chunk["embedding"] = embedding

        existing = self.vector_store.get_document(document_id)
        if existing:
            stored_count = self.vector_store.replace_document_chunks(document_id, chunks)
        else:
            stored_count = self.vector_store.add_chunks(chunks)

        return {
            "document_id": document_id,
            "filename": filename.strip(),
            "total_pages": document["total_pages"],
            "total_chunks": len(chunks),
            "stored_chunks": stored_count,
            "indexed_chunk_count": stored_count,
            "successfully_indexed_chunks": stored_count,
            "embedding_dimension": self.embedding_generator.get_embedding_dimension(),
            "ocr_required": document["ocr_required"],
            "scanned_pages": document["scanned_pages"],
            "processing_status": "completed",
            "uploaded_at": uploaded_at,
        }
