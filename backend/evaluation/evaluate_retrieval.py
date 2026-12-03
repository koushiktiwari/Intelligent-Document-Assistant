"""Baseline retrieval evaluation against manually verified labels."""

import json
import time
from pathlib import Path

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


def main():
    dataset_path = Path(__file__).parent / "evaluation_dataset.json"
    with dataset_path.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    pipeline = DocumentPipeline()
    rag = RAGPipeline(pipeline.embedding_generator, pipeline.vector_store)

    k = 5
    max_distance = 1.00
    aggregate = {
        "precision_at_k": 0.0,
        "recall_at_k": 0.0,
        "f1_at_k": 0.0,
        "reciprocal_rank": 0.0,
        "latency_ms": 0.0,
    }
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

        metrics = calculate_metrics(retrieved_ids, relevant_ids, k)
        aggregate["precision_at_k"] += metrics["precision_at_k"]
        aggregate["recall_at_k"] += metrics["recall_at_k"]
        aggregate["f1_at_k"] += metrics["f1_at_k"]
        aggregate["reciprocal_rank"] += metrics["reciprocal_rank"]
        aggregate["latency_ms"] += latency_ms

        result = {
            "question": item["question"],
            "retrieved_ids": retrieved_ids,
            "relevant_ids": relevant_ids,
            "latency_ms": round(latency_ms, 2),
            **metrics,
        }
        question_results.append(result)

        if metrics["reciprocal_rank"] == 0:
            failures.append(result)

    count = len(dataset)
    if count:
        for key in aggregate:
            aggregate[key] /= count

    report = {
        "fixed_k": k,
        "max_cosine_distance": max_distance,
        "aggregate": aggregate,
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
