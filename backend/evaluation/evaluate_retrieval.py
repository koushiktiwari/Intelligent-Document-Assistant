"""Baseline retrieval evaluation against manually verified labels."""

import json
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from config import DEFAULT_MAX_DISTANCE, DEFAULT_TOP_K
from services.document_pipeline import DocumentPipeline
from services.rag_pipeline import RAGPipeline


def calculate_metrics(retrieved_ids, relevant_ids, k):
    retrieved = list(retrieved_ids[:k])
    relevant = set(relevant_ids)
    hits = sum(1 for chunk_id in retrieved if chunk_id in relevant)

    precision = hits / k if k else 0.0
    recall = hits / len(relevant) if relevant else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    reciprocal_rank = 0.0
    for rank, chunk_id in enumerate(retrieved, start=1):
        if chunk_id in relevant:
            reciprocal_rank = 1.0 / rank
            break

    return {
        "precision_at_k": precision,
        "recall_at_k": recall,
        "f1_at_k": f1,
        "reciprocal_rank": reciprocal_rank,
    }


def is_answerable(item):
    """Use an explicit label when present; preserve old datasets as answerable."""
    return bool(item.get("answerable", True))


def validate_dataset_against_collection(dataset, indexed_chunk_ids):
    """Fail loudly instead of reporting scores for stale chunk labels."""
    missing_ids = sorted({
        chunk_id
        for item in dataset
        if is_answerable(item)
        for chunk_id in item.get("relevant_chunk_ids", [])
        if chunk_id not in indexed_chunk_ids
    })
    if missing_ids:
        preview = ", ".join(missing_ids[:5])
        raise ValueError(
            "Evaluation labels reference chunks that are not in the active collection. "
            "Re-index the documents and relabel evaluation_dataset.json. "
            f"Missing IDs: {preview}"
        )


def main():
    dataset_path = Path(__file__).parent / "evaluation_dataset.json"
    with dataset_path.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    pipeline = DocumentPipeline()
    rag = RAGPipeline(pipeline.embedding_generator, pipeline.vector_store)

    indexed = pipeline.vector_store.get_all_documents()
    validate_dataset_against_collection(dataset, set(indexed.get("ids", [])))

    k = DEFAULT_TOP_K
    max_distance = DEFAULT_MAX_DISTANCE
    aggregate = {
        "precision_at_k": 0.0,
        "recall_at_k": 0.0,
        "f1_at_k": 0.0,
        "reciprocal_rank": 0.0,
        "latency_ms": 0.0,
    }
    answerable_count = 0
    unanswerable_count = 0
    correctly_abstained = 0
    failures = []
    question_results = []

    for item in dataset:
        started = time.perf_counter()
        retrieved = rag.retrieve_context(
            item["question"],
            top_k=k,
            max_distance=max_distance,
        )
        latency_ms = (time.perf_counter() - started) * 1000
        retrieved_ids = [chunk["chunk_id"] for chunk in retrieved]
        relevant_ids = item["relevant_chunk_ids"]

        answerable = is_answerable(item)
        metrics = calculate_metrics(retrieved_ids, relevant_ids, k)
        if answerable:
            answerable_count += 1
            aggregate["precision_at_k"] += metrics["precision_at_k"]
            aggregate["recall_at_k"] += metrics["recall_at_k"]
            aggregate["f1_at_k"] += metrics["f1_at_k"]
            aggregate["reciprocal_rank"] += metrics["reciprocal_rank"]
        else:
            unanswerable_count += 1
            correctly_abstained += int(not retrieved_ids)
        aggregate["latency_ms"] += latency_ms

        result = {
            "question": item["question"],
            "retrieved_ids": retrieved_ids,
            "relevant_ids": relevant_ids,
            "answerable": answerable,
            "abstained": not retrieved_ids,
            "latency_ms": round(latency_ms, 2),
            **metrics,
        }
        question_results.append(result)

        if answerable and metrics["reciprocal_rank"] == 0:
            failures.append(result)

    count = len(dataset)
    if answerable_count:
        for key in ("precision_at_k", "recall_at_k", "f1_at_k", "reciprocal_rank"):
            aggregate[key] /= answerable_count
    if count:
        aggregate["latency_ms"] /= count
    aggregate["abstention_accuracy"] = (
        correctly_abstained / unanswerable_count if unanswerable_count else None
    )

    report = {
        "fixed_k": k,
        "max_cosine_distance": max_distance,
        "aggregate": aggregate,
        "answerable_questions": answerable_count,
        "unanswerable_questions": unanswerable_count,
        "questions": question_results,
        "failed_retrievals": failures,
        "suggested_areas_for_improvement": [
            "Add reranking only after baseline metrics are stable." if failures else "Baseline retrieval found relevant results; reranking is optional.",
            "Calibrate max_cosine_distance using a larger manually labelled dataset.",
        ],
    }

    print(json.dumps(report, indent=2, ensure_ascii=False))

    report_path = Path(__file__).parent / "evaluation_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
