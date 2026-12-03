"""Text chunking using LangChain's recursive character splitter."""

import hashlib
from typing import Dict, List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHUNK_OVERLAP, CHUNK_SIZE


def count_characters(text: str) -> int:
    return len(text)


def create_text_splitter(chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP):
    if chunk_size < 100:
        raise ValueError("Chunk size must be at least 100 characters.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("Chunk overlap must be non-negative and smaller than chunk size.")

    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=count_characters,
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def create_chunks(document: Dict) -> List[Dict]:
    splitter = create_text_splitter()
    chunks: List[Dict] = []
    filename = document["filename"]
    document_id = document["document_id"]

    for page in document["pages"]:
        page_number = page["page_number"]
        page_text = page["text"]
        if not page_text.strip():
            continue

        for chunk_index, chunk_text in enumerate(splitter.split_text(page_text), start=1):
            chunk_text = chunk_text.strip()
            if not chunk_text:
                continue

            stable_key = f"{document_id}:p{page_number}:c{chunk_index}"
            chunk_id = f"chunk_{hashlib.sha256(stable_key.encode('utf-8')).hexdigest()[:20]}"

            chunks.append({
                "chunk_id": chunk_id,
                "text": chunk_text,
                "metadata": {
                    "document_id": document_id,
                    "filename": filename,
                    "page_number": int(page_number),
                    "chunk_index": int(chunk_index),
                    "character_count": len(chunk_text),
                    "upload_date": document.get("upload_date", ""),
                },
            })

    return chunks
