"""Reproducible retrieval benchmark using REAL BGE embeddings and persistent Qdrant storage.

Usage from backend/ (stop the backend server first in QDRANT_MODE=local):
    .\\.venv\\Scripts\\python.exe -m scripts.evaluate_retrieval
"""

import asyncio
import json
import math
from pathlib import Path
import time

from ai.rag.embeddings import embedding_service
from ai.rag.vector_store import vector_store
from core.config import settings
from schemas.knowledge import RAGRetrieveRequest, RetrievalFilters
from services.rag_service import rag_service


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(math.ceil(pct / 100.0 * len(ordered))) - 1))
    return round(ordered[idx], 2)


async def _evaluate_mode(queries: list[dict], mode: str) -> dict:
    hits_at_5 = 0
    mrr_sum = 0.0
    precision_sum = 0.0
    recall_sum = 0.0
    answerable = 0
    filter_checked = 0
    filter_passed = 0
    oos_total = 0
    oos_rejected = 0
    latencies: list[float] = []
    failures: list[dict] = []

    for item in queries:
        filters = RetrievalFilters(**item["filters"]) if item.get("filters") else None
        t0 = time.perf_counter()
        res = await rag_service.retrieve(
            RAGRetrieveRequest(
                query=item["query"],
                top_k=5,
                mode=mode,  # type: ignore[arg-type]
                filters=filters,
            )
        )
        latencies.append((time.perf_counter() - t0) * 1000.0)
        returned_ids = [r.source_id for r in res.results]
        expected_ids = list(item.get("expected_ids") or [])

        if filters and filters.source_type:
            filter_checked += 1
            if all(r.source_type == filters.source_type for r in res.results):
                filter_passed += 1

        if item.get("type") == "out_of_scope":
            oos_total += 1
            if not res.results:
                oos_rejected += 1
            continue

        answerable += 1
        matched = [eid for eid in expected_ids if eid in returned_ids]
        if matched:
            hits_at_5 += 1
            first_rank = min(returned_ids.index(eid) + 1 for eid in matched)
            mrr_sum += 1.0 / first_rank
        else:
            failures.append(
                {
                    "query_id": item["query_id"],
                    "query": item["query"],
                    "expected": expected_ids,
                    "got": returned_ids[:5],
                }
            )
        precision_sum += len(matched) / 5.0
        recall_sum += len(matched) / max(1, len(expected_ids))

    return {
        "mode": mode,
        "answerable_queries": answerable,
        "hit_rate_at_5": round(hits_at_5 / max(1, answerable), 4),
        "mrr": round(mrr_sum / max(1, answerable), 4),
        "precision_at_5": round(precision_sum / max(1, answerable), 4),
        "recall_at_5": round(recall_sum / max(1, answerable), 4),
        "metadata_filter_accuracy": round(filter_passed / max(1, filter_checked), 4)
        if filter_checked
        else 1.0,
        "out_of_scope_rejection_rate": round(oos_rejected / max(1, oos_total), 4)
        if oos_total
        else 1.0,
        "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 2),
        "p95_latency_ms": _percentile(latencies, 95),
        "failed_queries": failures,
    }


async def main() -> None:
    try:
        eval_path = settings.knowledge_base_path / "evaluation" / "retrieval_queries.json"
        queries = json.loads(eval_path.read_text(encoding="utf-8"))
        # Warm model once before timing retrieval latency
        await embedding_service.embed_query("warmup query")

        semantic = await _evaluate_mode(queries, "semantic")
        hybrid = await _evaluate_mode(queries, "hybrid")
        report = {
            "embedding_model": embedding_service.model_name,
            "embedding_fingerprint": embedding_service.get_fingerprint_id(),
            "collection": vector_store.collection_name,
            "indexed_vectors": vector_store.count_points(),
            "total_queries": len(queries),
            "min_score_threshold": settings.RAG_MIN_SCORE,
            "semantic": semantic,
            "hybrid": hybrid,
        }
        print(json.dumps(report, indent=2))
    finally:
        vector_store.close()


if __name__ == "__main__":
    asyncio.run(main())
