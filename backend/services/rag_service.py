"""Hybrid semantic + lexical retrieval and grounded Groq LLM answer generation service."""

import logging
import time

from ai.llm_engine import LLMError, LLMEngine, llm_engine as default_llm
from ai.prompts.rag_qa import RAG_SYSTEM_PROMPT, build_rag_user_prompt
from ai.rag.embeddings import EmbeddingError, EmbeddingService, embedding_service as default_embedder
from ai.rag.lexical import bm25_rank_chunks, reciprocal_rank_fusion
from ai.rag.vector_store import QdrantStoreError, QdrantVectorStore, vector_store as default_store
from core.config import settings
from schemas.knowledge import (
    RAGAnswerOutput,
    RAGQueryRequest,
    RAGQueryResponse,
    RAGRetrieveRequest,
    RAGRetrieveResponse,
    RAGSourceCitation,
    RAGStatusResponse,
    RetrievedChunk,
)

logger = logging.getLogger("talentorbit.rag.service")


def _truncate_snippet(text: str, max_len: int = 240) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rsplit(" ", 1)[0] + "…"


class RAGService:
    """Coordinates hybrid BGE+BM25 retrieval and grounded Groq answer generation."""

    def __init__(
        self,
        *,
        embedder: EmbeddingService | None = None,
        store: QdrantVectorStore | None = None,
        llm: LLMEngine | None = None,
    ) -> None:
        self._embedder = embedder or default_embedder
        self._store = store or default_store
        self._llm = llm or default_llm

    def get_status(self) -> RAGStatusResponse:
        available, count, detail = self._store.health_check()
        cached = (
            self._embedder.is_model_cached_locally()
            if hasattr(self._embedder, "is_model_cached_locally")
            else False
        )
        loaded = bool(getattr(self._embedder, "is_loaded", False))
        fp_id = (
            self._embedder.get_fingerprint_id()
            if hasattr(self._embedder, "get_fingerprint_id")
            else None
        )
        active_valid = False
        if available and count > 0 and fp_id:
            existing_fps = self._store.get_existing_fingerprints()
            active_valid = not existing_fps or (fp_id in existing_fps)

        return RAGStatusResponse(
            qdrant_mode=self._store.mode,
            qdrant_available=available,
            collection=self._store.collection_name,
            indexed_chunks=count,
            embedding_model=self._embedder.model_name,
            embedding_dimension=self._embedder.dimension,
            embedding_model_cached=cached,
            embedding_service_ready=loaded or cached,
            active_index_valid=active_valid,
            retrieval_available=available and count > 0 and (loaded or cached),
            llm_configured=settings.has_groq_api_key,
            llm_model=settings.GROQ_MODEL,
            embedding_fingerprint=fp_id,
            detail=detail,
        )

    async def retrieve(self, request: RAGRetrieveRequest) -> RAGRetrieveResponse:
        start = time.perf_counter()
        min_score = (
            request.min_score
            if request.min_score is not None
            else settings.RAG_MIN_SCORE
        )
        query_vector = await self._embedder.embed_query(request.query)
        sem_limit = max(request.top_k * 2, 10) if request.mode == "hybrid" else request.top_k
        semantic_hits = self._store.search(
            query_vector,
            top_k=sem_limit,
            min_score=min_score,
            filters=request.filters,
        )

        if request.mode == "semantic":
            results = semantic_hits[: request.top_k]
        else:
            corpus = self._store.list_chunks(filters=request.filters)
            lexical_hits = bm25_rank_chunks(
                request.query,
                corpus,
                top_k=max(request.top_k * 2, 10),
                filters=request.filters,
            )
            # Only fuse lexical hits when semantic retrieval found at least one match OR
            # exact symbol/term match is strong (prevents unrelated out-of-scope leakage).
            if not semantic_hits and lexical_hits:
                strong_lexical = [h for h in lexical_hits if h.score >= 5.0]
                results = strong_lexical[: request.top_k]
            else:
                results = reciprocal_rank_fusion(
                    semantic_hits,
                    lexical_hits,
                    top_k=request.top_k,
                )

        elapsed = int((time.perf_counter() - start) * 1000)
        return RAGRetrieveResponse(
            query=request.query,
            mode=request.mode,
            count=len(results),
            min_score=min_score,
            latency_ms=elapsed,
            results=results,
        )

    async def answer_query(self, request: RAGQueryRequest) -> RAGQueryResponse:
        start = time.perf_counter()
        retrieve_res = await self.retrieve(
            RAGRetrieveRequest(
                query=request.query,
                top_k=request.top_k,
                min_score=request.min_score,
                mode="hybrid",
                filters=request.filters,
            )
        )
        chunks = retrieve_res.results

        if not chunks:
            elapsed = int((time.perf_counter() - start) * 1000)
            return RAGQueryResponse(
                query=request.query,
                answer=(
                    "I could not find enough verified information in the TalentOrbit knowledge base "
                    "to answer that reliably. Try rephrasing your question, clearing filters, or "
                    "asking about indexed companies, career roles, skills, learning resources, or interview prep."
                ),
                grounded=False,
                grounding_state="insufficient_context",
                sources=[],
                retrieved_results=[],
                follow_up_suggestions=[
                    "What skills are needed for an AI Engineer?",
                    "Where can I learn SQL as a beginner?",
                    "What should I study for a Java developer role?",
                ],
                retrieved_count=0,
                model_used=None,
                latency_ms=elapsed,
                request_id=None,
            )

        user_prompt = build_rag_user_prompt(
            request.query,
            chunks,
            max_context_chars=settings.RAG_CONTEXT_TOKEN_BUDGET * 4,
        )
        try:
            llm_result = await self._llm.generate_structured(
                system_prompt=RAG_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_model=RAGAnswerOutput,
                schema_name="talentorbit_rag_answer",
            )
        except LLMError as exc:
            # Preserve retrieved results and return a graceful retrieval_only fallback
            elapsed = int((time.perf_counter() - start) * 1000)
            logger.warning(
                "LLM generation failed (%s, req=%s); returning retrieval_only fallback",
                exc.error_code,
                exc.request_id,
            )
            return RAGQueryResponse(
                query=request.query,
                answer=(
                    f"{exc.message} Showing the most relevant knowledge base results below so you can continue exploring."
                ),
                grounded=False,
                grounding_state="retrieval_only",
                sources=[
                    RAGSourceCitation(
                        source_ref=f"S{idx}",
                        chunk_id=chunk.chunk_id,
                        source_id=chunk.source_id,
                        title=chunk.title,
                        source_type=chunk.source_type,
                        section=chunk.section,
                        category=chunk.category,
                        company=chunk.company,
                        role=chunk.role,
                        provider=chunk.provider,
                        verification_status=chunk.verification_status,
                        snippet=_truncate_snippet(chunk.text),
                        source_url=chunk.source_url,
                    )
                    for idx, chunk in enumerate(chunks, start=1)
                ],
                retrieved_results=chunks,
                follow_up_suggestions=[],
                retrieved_count=len(chunks),
                model_used=None,
                latency_ms=elapsed,
                request_id=exc.request_id,
                error_code=exc.error_code,
            )

        output: RAGAnswerOutput = llm_result.parsed  # type: ignore[assignment]
        ref_to_chunk: dict[str, RetrievedChunk] = {
            f"S{idx}": chunk for idx, chunk in enumerate(chunks, start=1)
        }

        # Strict citation validation: only accept refs pointing to actually retrieved chunks
        citations: list[RAGSourceCitation] = []
        seen_refs: set[str] = set()
        for raw_ref in output.cited_source_ids:
            ref = raw_ref.strip().upper().lstrip("[").rstrip("]")
            if ref in ref_to_chunk and ref not in seen_refs:
                seen_refs.add(ref)
                chunk = ref_to_chunk[ref]
                citations.append(
                    RAGSourceCitation(
                        source_ref=ref,
                        chunk_id=chunk.chunk_id,
                        source_id=chunk.source_id,
                        title=chunk.title,
                        source_type=chunk.source_type,
                        section=chunk.section,
                        category=chunk.category,
                        company=chunk.company,
                        role=chunk.role,
                        provider=chunk.provider,
                        verification_status=chunk.verification_status,
                        snippet=_truncate_snippet(chunk.text),
                        source_url=chunk.source_url,
                    )
                )

        effective_grounded = bool(output.grounded and output.grounding_state == "grounded" and citations)
        effective_state = "grounded" if effective_grounded else "insufficient_context"

        elapsed = int((time.perf_counter() - start) * 1000)
        return RAGQueryResponse(
            query=request.query,
            answer=output.answer,
            grounded=effective_grounded,
            grounding_state=effective_state,
            sources=citations,
            retrieved_results=chunks,
            follow_up_suggestions=output.follow_up_suggestions[:3],
            retrieved_count=len(chunks),
            model_used=llm_result.model_used,
            latency_ms=elapsed,
            request_id=llm_result.request_id,
        )


rag_service = RAGService()
