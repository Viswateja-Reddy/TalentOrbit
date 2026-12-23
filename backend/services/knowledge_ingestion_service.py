"""Incremental, idempotent knowledge ingestion orchestrator with embedding reuse."""

from collections import defaultdict
import hashlib
import logging
from pathlib import Path
import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai.rag.chunker import build_knowledge_chunks
from ai.rag.embeddings import EmbeddingService, embedding_service as default_embedder
from ai.rag.vector_store import QdrantVectorStore, vector_store as default_store
from core.config import settings
from models.knowledge import KnowledgeDocument, KnowledgeIndexRun
from schemas.knowledge import KnowledgeChunk, KnowledgeIngestResponse
from services.knowledge_loader import (
    load_and_validate_datasets,
    upsert_structured_knowledge,
)

logger = logging.getLogger("talentorbit.rag.ingest")


def _doc_hash_from_chunks(doc_chunks: list[KnowledgeChunk]) -> str:
    joined = "|".join(f"{c.chunk_index}:{c.content_hash}" for c in sorted(doc_chunks, key=lambda x: x.chunk_index))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:24]


async def run_knowledge_ingestion(
    db: AsyncSession,
    *,
    knowledge_dir: Path | None = None,
    dry_run: bool = False,
    reset_collection: bool = False,
    embedder: EmbeddingService | None = None,
    store: QdrantVectorStore | None = None,
    use_tokenizer: bool = True,
) -> KnowledgeIngestResponse:
    """Validate, upsert SQL records, detect deltas, reuse unchanged embeddings, and sync Qdrant."""
    start = time.perf_counter()
    target_dir = knowledge_dir or settings.knowledge_base_path
    active_embedder = embedder or default_embedder
    active_store = store or default_store

    mode_label = "rebuild" if reset_collection else ("dry_run" if dry_run else "incremental")
    fp_id = (
        active_embedder.get_fingerprint_id()
        if hasattr(active_embedder, "get_fingerprint_id")
        else f"custom_{getattr(active_embedder, 'model_name', 'unknown')}"
    )

    datasets = load_and_validate_datasets(target_dir)
    tokenizer = None
    if not dry_run and use_tokenizer and hasattr(active_embedder, "tokenizer"):
        try:
            tokenizer = active_embedder.tokenizer
        except Exception:
            tokenizer = None

    chunks = build_knowledge_chunks(
        companies=datasets.companies,
        roles=datasets.roles,
        skill_guides=datasets.skill_guides,
        faqs=datasets.faqs,
        resources=datasets.resources,
        questions=datasets.questions,
        max_tokens=settings.RAG_CHUNK_TOKENS,
        overlap_tokens=settings.RAG_CHUNK_OVERLAP_TOKENS,
        tokenizer=tokenizer,
        embedding_fingerprint=fp_id,
    )

    chunks_by_doc: dict[str, list[KnowledgeChunk]] = defaultdict(list)
    for chunk in chunks:
        chunks_by_doc[chunk.parent_doc_id].append(chunk)

    if dry_run:
        elapsed = int((time.perf_counter() - start) * 1000)
        return KnowledgeIngestResponse(
            dry_run=True,
            mode="dry_run",
            collection=active_store.collection_name,
            qdrant_mode=active_store.mode,
            embedding_model=active_embedder.model_name,
            embedding_fingerprint=fp_id,
            companies_upserted=len(datasets.companies),
            roles_upserted=len(datasets.roles),
            company_roles_upserted=sum(len(c.roles) for c in datasets.companies),
            skills_upserted=len(datasets.skills),
            role_requirements_upserted=sum(len(r.skills) for r in datasets.roles),
            resources_upserted=len(datasets.resources),
            questions_upserted=len(datasets.questions),
            documents_scanned=len(chunks_by_doc),
            chunks_generated=len(chunks),
            duration_ms=elapsed,
        )

    sql_stats = await upsert_structured_knowledge(db, datasets)

    # Check existing KnowledgeDocument registry for incremental change detection
    existing_rows = (await db.execute(select(KnowledgeDocument))).scalars().all()
    existing_by_key = {row.doc_key: row for row in existing_rows}

    if reset_collection:
        active_store.ensure_collection(reset=True)
    else:
        active_store.ensure_collection(reset=False)

    collection_empty = active_store.count_points() == 0

    new_docs: list[str] = []
    updated_docs: list[str] = []
    unchanged_docs: list[str] = []
    chunks_to_embed: list[KnowledgeChunk] = []
    embeddings_reused = 0
    vectors_removed = 0

    for doc_key, doc_chunks in chunks_by_doc.items():
        new_hash = _doc_hash_from_chunks(doc_chunks)
        existing = existing_by_key.get(doc_key)
        if existing is None:
            new_docs.append(doc_key)
            chunks_to_embed.extend(doc_chunks)
        elif (
            not reset_collection
            and not collection_empty
            and existing.content_hash == new_hash
            and existing.embedding_fingerprint == fp_id
        ):
            unchanged_docs.append(doc_key)
            embeddings_reused += len(doc_chunks)
        else:
            updated_docs.append(doc_key)
            if not reset_collection:
                active_store.delete_by_parent_doc(doc_key)
            chunks_to_embed.extend(doc_chunks)

    # Reconcile removed documents
    removed_keys = [k for k in existing_by_key.keys() if k not in chunks_by_doc]
    for rk in removed_keys:
        if not reset_collection:
            active_store.delete_by_parent_doc(rk)
        vectors_removed += existing_by_key[rk].chunk_count
        await db.delete(existing_by_key[rk])

    # Generate embeddings ONLY for new/changed chunks
    vectors_inserted = 0
    vectors_updated = 0
    if chunks_to_embed:
        vectors = await active_embedder.embed_texts([c.text for c in chunks_to_embed])
        active_store.upsert_chunks(chunks_to_embed, vectors)
        new_set = set(new_docs)
        for ch in chunks_to_embed:
            if ch.parent_doc_id in new_set:
                vectors_inserted += 1
            else:
                vectors_updated += 1

    # Sync KnowledgeDocument registry
    for doc_key, doc_chunks in chunks_by_doc.items():
        first = doc_chunks[0]
        new_hash = _doc_hash_from_chunks(doc_chunks)
        existing = existing_by_key.get(doc_key)
        if existing is None:
            db.add(
                KnowledgeDocument(
                    doc_key=doc_key,
                    doc_type=first.source_type,
                    title=first.title,
                    content_hash=new_hash,
                    chunk_count=len(doc_chunks),
                    embedding_fingerprint=fp_id,
                    dataset_version=first.dataset_version,
                    verification_status=first.verification_status,
                    source_url=first.source_url,
                )
            )
        else:
            existing.doc_type = first.source_type
            existing.title = first.title
            existing.content_hash = new_hash
            existing.chunk_count = len(doc_chunks)
            existing.embedding_fingerprint = fp_id
            existing.dataset_version = first.dataset_version
            existing.verification_status = first.verification_status
            existing.source_url = first.source_url

    elapsed = int((time.perf_counter() - start) * 1000)
    total_indexed = active_store.count_points()

    db.add(
        KnowledgeIndexRun(
            collection_name=active_store.collection_name,
            embedding_model=active_embedder.model_name,
            embedding_fingerprint=fp_id,
            mode=mode_label,
            documents_scanned=len(chunks_by_doc),
            documents_new=len(new_docs),
            documents_updated=len(updated_docs),
            documents_unchanged=len(unchanged_docs),
            documents_removed=len(removed_keys),
            chunks_generated=len(chunks),
            embeddings_generated=len(chunks_to_embed),
            embeddings_reused=embeddings_reused,
            duration_ms=elapsed,
            status="completed",
        )
    )
    await db.commit()

    logger.info(
        "Knowledge ingestion complete: mode=%s new=%d updated=%d unchanged=%d removed=%d embedded=%d reused=%d total_vectors=%d duration_ms=%d",
        mode_label,
        len(new_docs),
        len(updated_docs),
        len(unchanged_docs),
        len(removed_keys),
        len(chunks_to_embed),
        embeddings_reused,
        total_indexed,
        elapsed,
    )
    return KnowledgeIngestResponse(
        dry_run=False,
        mode=mode_label,
        collection=active_store.collection_name,
        qdrant_mode=active_store.mode,
        embedding_model=active_embedder.model_name,
        embedding_fingerprint=fp_id,
        companies_upserted=sql_stats["companies_upserted"],
        roles_upserted=sql_stats["roles_upserted"],
        company_roles_upserted=sql_stats["company_roles_upserted"],
        skills_upserted=sql_stats["skills_upserted"],
        role_requirements_upserted=sql_stats["role_requirements_upserted"],
        resources_upserted=sql_stats["resources_upserted"],
        questions_upserted=sql_stats["questions_upserted"],
        documents_scanned=len(chunks_by_doc),
        documents_new=len(new_docs),
        documents_updated=len(updated_docs),
        documents_unchanged=len(unchanged_docs),
        documents_removed=len(removed_keys),
        chunks_generated=len(chunks),
        embeddings_generated=len(chunks_to_embed),
        embeddings_reused=embeddings_reused,
        vectors_inserted=vectors_inserted,
        vectors_updated=vectors_updated,
        vectors_removed=vectors_removed,
        chunks_indexed=total_indexed,
        duration_ms=elapsed,
    )
