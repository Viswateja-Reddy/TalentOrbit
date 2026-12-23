"""CLI entrypoint to validate, incrementally ingest, verify, or rebuild TalentOrbit knowledge.

Usage from backend/ (stop the running backend server first when using local embedded Qdrant):
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_knowledge
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_knowledge --dry-run
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_knowledge --incremental
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_knowledge --verify
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_knowledge --rebuild
"""

import argparse
import asyncio
import json

from sqlalchemy import func, select

from ai.rag.embeddings import embedding_service
from ai.rag.vector_store import vector_store
from core.database import AsyncSessionLocal, dispose_engine
from models.knowledge import KnowledgeDocument
from services.knowledge_ingestion_service import run_knowledge_ingestion


async def _verify() -> None:
    try:
        async with AsyncSessionLocal() as db:
            doc_count = await db.scalar(select(func.count()).select_from(KnowledgeDocument))
            chunk_sum = await db.scalar(select(func.coalesce(func.sum(KnowledgeDocument.chunk_count), 0)))
        available, vec_count, detail = vector_store.health_check()
        fps = sorted(vector_store.get_existing_fingerprints()) if available and vec_count else []
        report = {
            "qdrant_available": available,
            "qdrant_mode": vector_store.mode,
            "collection": vector_store.collection_name,
            "sql_documents": int(doc_count or 0),
            "sql_expected_chunks": int(chunk_sum or 0),
            "qdrant_vectors": vec_count,
            "consistent": bool(available and vec_count == int(chunk_sum or 0)),
            "embedding_model": embedding_service.model_name,
            "active_fingerprints": fps,
            "detail": detail,
        }
        print(json.dumps(report, indent=2))
        if not report["consistent"]:
            raise SystemExit(1)
    finally:
        vector_store.close()
        await dispose_engine()


async def _ingest(dry_run: bool, rebuild: bool) -> None:
    try:
        async with AsyncSessionLocal() as db:
            result = await run_knowledge_ingestion(
                db,
                dry_run=dry_run,
                reset_collection=rebuild,
            )
            print(json.dumps(result.model_dump(), indent=2))
    finally:
        vector_store.close()
        await dispose_engine()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest, verify, or rebuild TalentOrbit knowledge datasets in SQL + Qdrant."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate datasets and count chunks without modifying SQL or Qdrant.",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Run incremental ingestion reusing unchanged embeddings (default mode).",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify SQL document counts against Qdrant vector counts and fingerprints.",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Explicitly recreate the active Qdrant collection and re-embed all documents.",
    )
    args = parser.parse_args()
    if args.verify:
        asyncio.run(_verify())
    else:
        asyncio.run(_ingest(dry_run=args.dry_run, rebuild=args.rebuild))


if __name__ == "__main__":
    main()
