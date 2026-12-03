"""Inspect the persistent ChromaDB collection."""

import argparse
import json

from services.document_pipeline import DocumentPipeline


def main():
    parser = argparse.ArgumentParser(description="Inspect indexed RAG chunks")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    pipeline = DocumentPipeline()
    results = pipeline.vector_store.get_all_documents()

    records = []
    for index, chunk_id in enumerate(results["ids"][:args.limit]):
        metadata = results["metadatas"][index]
        records.append({
            "chunk_id": chunk_id,
            "document_id": metadata.get("document_id") or metadata.get("filename"),
            "filename": metadata.get("filename"),
            "page_number": metadata.get("page_number"),
            "chunk_index": metadata.get("chunk_index"),
            "text_preview": results["documents"][index][:300],
        })

    report = {
        "total_indexed_chunks": len(results["ids"]),
        "documents": pipeline.vector_store.list_documents(),
        "records": records,
    }

    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    print("========== CHROMADB INSPECTION ==========")
    print("Total indexed chunks:", report["total_indexed_chunks"])
    print("Documents:", len(report["documents"]))
    for record in records:
        print("\nChunk ID:", record["chunk_id"])
        print("Document ID:", record["document_id"])
        print("Filename:", record["filename"])
        print("Page:", record["page_number"])
        print("Preview:", record["text_preview"])


if __name__ == "__main__":
    main()
