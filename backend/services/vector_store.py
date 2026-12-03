"""Persistent ChromaDB vector store."""

from pathlib import Path
from typing import Dict, List, Optional

import chromadb


class VectorStore:
    def __init__(
        self,
        db_path: str = "./chroma_db",
        collection_name: str = "document_collection",
        embedding_dimension: int = 384,
    ):
        Path(db_path).mkdir(parents=True, exist_ok=True)
        self.db_path = str(db_path)
        self.embedding_dimension = embedding_dimension
        self.client = chromadb.PersistentClient(path=db_path)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: List[Dict]) -> int:
        if not chunks:
            return 0

        ids: List[str] = []
        documents: List[str] = []
        embeddings: List[List[float]] = []
        metadatas: List[Dict] = []

        for chunk in chunks:
            if not chunk.get("chunk_id") or not chunk.get("text", "").strip():
                raise ValueError("Chunk ID and non-empty text are required.")
            embedding = chunk.get("embedding")
            if not embedding:
                raise ValueError("Chunk embedding is required.")
            if len(embedding) != self.embedding_dimension:
                raise ValueError(
                    f"Embedding dimension must be {self.embedding_dimension}."
                )

            metadata = dict(chunk["metadata"])
            for key, value in list(metadata.items()):
                if value is None:
                    metadata[key] = ""

            ids.append(chunk["chunk_id"])
            documents.append(chunk["text"])
            embeddings.append(embedding)
            metadatas.append(metadata)

        dimensions = {len(vector) for vector in embeddings}
        if len(dimensions) != 1:
            raise ValueError("Inconsistent embedding dimensions.")

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(ids)

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> List[Dict]:
        if not query_embedding:
            raise ValueError("Query embedding cannot be empty.")
        if top_k < 1:
            raise ValueError("top_k must be at least 1.")
        if len(query_embedding) != self.embedding_dimension:
            raise ValueError(
                f"Query embedding dimension must be {self.embedding_dimension}."
            )

        document_id = document_id and document_id.strip()
        if document_id and document_id.lower() == "string":
            raise ValueError(
                "document_id='string' is a placeholder; provide a real document ID or use null."
            )

        total = self.collection.count()
        if total == 0:
            if document_id:
                raise ValueError(
                    f"Document ID '{document_id}' was not found in the empty vector store."
                )
            return []

        where = None
        matching_count = total
        if document_id:
            document_id = document_id.strip()
            if not document_id:
                document_id = None
            elif document_id.lower() == "string":
                raise ValueError(
                    "document_id='string' is a placeholder; provide a real document ID or use null."
                )
            else:
                existing = self.collection.get(
                    where={"document_id": document_id},
                    include=["metadatas"],
                )
                if existing.get("ids"):
                    where = {"document_id": document_id}
                    matching_count = len(existing["ids"])
                else:
                    existing = self.collection.get(
                        where={"filename": document_id},
                        include=["metadatas"],
                    )
                    if existing.get("ids"):
                        where = {"filename": document_id}
                        matching_count = len(existing["ids"])
                    else:
                        raise ValueError(
                            f"Document ID '{document_id}' was not found in the vector store."
                        )

        if matching_count == 0:
            return []

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, matching_count),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        retrieved: List[Dict] = []
        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        seen = set()
        for index, chunk_id in enumerate(ids):
            if chunk_id in seen:
                continue
            seen.add(chunk_id)
            retrieved.append({
                "chunk_id": chunk_id,
                "text": documents[index],
                "metadata": metadatas[index],
                "distance": float(distances[index]),
            })
        return retrieved

    def delete_document(self, document_id: str) -> int:
        if not document_id:
            raise ValueError("document_id is required.")
        existing = self.collection.get(
            where={"document_id": document_id},
            include=["metadatas"],
        )
        count = len(existing.get("ids", []))
        if count:
            self.collection.delete(where={"document_id": document_id})
            return count

        # Compatibility with records created before document_id metadata existed.
        existing = self.collection.get(
            where={"filename": document_id},
            include=["metadatas"],
        )
        count = len(existing.get("ids", []))
        if count:
            self.collection.delete(where={"filename": document_id})
        return count

    def delete_document_by_filename(self, filename: str) -> int:
        if not filename:
            raise ValueError("filename is required.")
        existing = self.collection.get(
            where={"filename": filename},
            include=["metadatas"],
        )
        count = len(existing.get("ids", []))
        if count:
            self.collection.delete(where={"filename": filename})
        return count

    def get_collection_count(self) -> int:
        return int(self.collection.count())

    def get_all_documents(self) -> Dict:
        if self.collection.count() == 0:
            return {"ids": [], "documents": [], "metadatas": []}
        return self.collection.get(include=["documents", "metadatas"])

    def list_documents(self) -> List[Dict]:
        results = self.get_all_documents()
        documents: Dict[str, Dict] = {}

        for index, chunk_id in enumerate(results.get("ids", [])):
            metadata = results.get("metadatas", [])[index] or {}
            document_id = metadata.get("document_id") or metadata.get("filename")
            if not document_id:
                continue

            record = documents.setdefault(document_id, {
                "document_id": document_id,
                "filename": metadata.get("filename", "Unknown"),
                "total_pages": 0,
                "uploaded_at": metadata.get("upload_date", ""),
                "indexed_chunk_count": 0,
                "status": "completed",
            })
            record["indexed_chunk_count"] += 1
            record["total_pages"] = max(
                record["total_pages"],
                int(metadata.get("page_number", 0) or 0),
            )

        return sorted(
            documents.values(),
            key=lambda item: item["uploaded_at"],
            reverse=True,
        )

    def get_document(self, document_id: str) -> Optional[Dict]:
        for document in self.list_documents():
            if document["document_id"] == document_id:
                return document
        return None

    def replace_document_chunks(self, document_id: str, chunks: List[Dict]) -> int:
        """Upsert chunks, then remove stale IDs for the same document."""
        if not chunks:
            raise ValueError("At least one replacement chunk is required.")

        stored = self.add_chunks(chunks)
        desired_ids = {chunk["chunk_id"] for chunk in chunks}
        existing = self.collection.get(
            where={"document_id": document_id},
            include=["metadatas"],
        )
        stale_ids = [
            chunk_id
            for chunk_id in existing.get("ids", [])
            if chunk_id not in desired_ids
        ]
        if stale_ids:
            self.collection.delete(ids=stale_ids)
        return stored
