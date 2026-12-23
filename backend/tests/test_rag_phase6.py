"""Phase 6 & 6.1 automated tests for expanded datasets, BGE config, chunking, hybrid retrieval, Qdrant, security, and RAG."""

import hashlib
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import func, select

from ai.llm_engine import LLMError, LLMResult
from ai.rag.chunker import build_knowledge_chunks, split_text_with_overlap
from ai.rag.lexical import bm25_rank_chunks, tokenize_technical
from ai.rag.vector_store import QdrantVectorStore
from schemas.knowledge import (
    RAGAnswerOutput,
    RAGQueryRequest,
    RAGRetrieveRequest,
    RetrievalFilters,
    RetrievedChunk,
)
from services.knowledge_ingestion_service import run_knowledge_ingestion
from services.knowledge_loader import (
    KnowledgeValidationError,
    load_and_validate_datasets,
    upsert_structured_knowledge,
)
from services.rag_service import RAGService


class _FakeEmbedder:
    """Deterministic lightweight embedder for unit tests (real BGE benchmark runs separately)."""

    model_name = "fake-bge-test"
    dimension = 8
    is_loaded = True

    def get_fingerprint_id(self) -> str:
        return "fake_fp_v1"

    def is_model_cached_locally(self) -> bool:
        return True

    def _vec(self, text: str) -> list[float]:
        lowered = text.lower()
        buckets = [
            ("amazon" in lowered),
            ("backend" in lowered or "cgpa" in lowered),
            ("react" in lowered or "frontend" in lowered or "html" in lowered),
            ("dsa" in lowered or "algorithm" in lowered or "dynamic programming" in lowered),
            ("jwt" in lowered or "token" in lowered or "authentication" in lowered),
            ("sql" in lowered or "postgres" in lowered or "database" in lowered),
            ("docker" in lowered or "kubernetes" in lowered or "container" in lowered),
            ("python" in lowered or "fastapi" in lowered),
        ]
        vec = [1.0 if flag else 0.05 for flag in buckets]
        if not any(buckets):
            digest = hashlib.sha256(lowered.encode("utf-8")).digest()
            vec = [(b / 255.0) + 0.01 for b in digest[:8]]
        norm = sum(v * v for v in vec) ** 0.5
        return [v / norm for v in vec]

    async def embed_texts(self, texts):
        return [self._vec(t) for t in texts]

    async def embed_query(self, query):
        return self._vec(query)


def _knowledge_dir() -> Path:
    return Path(__file__).resolve().parent.parent.parent / "data" / "knowledge_base"


def test_expanded_phase6_1_datasets_meet_minimums_and_chunk_deterministically():
    datasets = load_and_validate_datasets(_knowledge_dir())
    assert len(datasets.companies) >= 20
    assert len(datasets.roles) >= 15
    assert len(datasets.skills) >= 100
    assert sum(len(r.skills) for r in datasets.roles) >= 150
    assert len(datasets.resources) >= 120
    assert len(datasets.questions) >= 200
    assert len(datasets.skill_guides) >= 15
    assert len(datasets.faqs) >= 10

    # Verify NO company eligibility record contains fabricated numeric CGPA cutoffs
    for comp in datasets.companies:
        for role in comp.roles:
            assert role.minimum_cgpa is None

    chunks_a = build_knowledge_chunks(
        companies=datasets.companies,
        roles=datasets.roles,
        skill_guides=datasets.skill_guides,
        faqs=datasets.faqs,
        resources=datasets.resources,
        questions=datasets.questions,
    )
    chunks_b = build_knowledge_chunks(
        companies=datasets.companies,
        roles=datasets.roles,
        skill_guides=datasets.skill_guides,
        faqs=datasets.faqs,
        resources=datasets.resources,
        questions=datasets.questions,
    )
    assert len(chunks_a) >= 350
    assert [c.chunk_id for c in chunks_a] == [c.chunk_id for c in chunks_b]

    # Verify private interview question reference_answers are NOT indexed into chunks
    iq_chunks = [c for c in chunks_a if c.source_type == "interview_question"]
    assert len(iq_chunks) == 200
    assert all("reference_answer" not in c.text.lower() for c in iq_chunks)


def test_dataset_validation_rejects_invalid_cgpa(tmp_path: Path):
    bad = [
        {
            "name": "InvalidCorp",
            "description": "Company with invalid minimum CGPA for testing.",
            "industry": "Software",
            "roles": [
                {
                    "role_title": "Software Development Engineer",
                    "minimum_cgpa": 12.5,
                    "eligible_branches": ["CSE"],
                }
            ],
        }
    ]
    (tmp_path / "companies.json").write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(KnowledgeValidationError):
        load_and_validate_datasets(tmp_path)


def test_lexical_tokenizer_preserves_programming_symbols():
    tokens = tokenize_technical("Compare C, C++, C#, .NET, Node.js, React.js, JWT, and I2C")
    assert "c" in tokens
    assert "c++" in tokens
    assert "c#" in tokens
    assert ".net" in tokens
    assert "node.js" in tokens
    assert "react.js" in tokens
    assert "jwt" in tokens
    assert "i2c" in tokens


def test_lexical_bm25_separates_csharp_from_c():
    corpus = [
        RetrievedChunk(
            chunk_id="1",
            source_id="res-c-01",
            score=0.0,
            text="C language pointers and memory management reference.",
            source_type="learning_resource",
            title="C Reference",
        ),
        RetrievedChunk(
            chunk_id="2",
            source_id="res-csharp-01",
            score=0.0,
            text="C# and .NET programming documentation with LINQ and async.",
            source_type="learning_resource",
            title="C# Documentation",
        ),
    ]
    hits = bm25_rank_chunks("C# programming", corpus, top_k=2)
    assert hits and hits[0].source_id == "res-csharp-01"


def test_split_text_with_overlap_preserves_content():
    text = (
        "First sentence explains databases and indexing. "
        "Second sentence explains ACID transactions and foreign keys. "
        "Third sentence explains query optimization and EXPLAIN plans. "
        "Fourth sentence explains migrations with Alembic."
    )
    pieces = split_text_with_overlap(text, chunk_size=120, chunk_overlap=25)
    assert len(pieces) >= 2
    assert "databases" in pieces[0]
    assert "Alembic" in pieces[-1]


@pytest.mark.asyncio
async def test_incremental_ingestion_reuses_unchanged_embeddings(db_session, tmp_path: Path):
    from models.career_role import CareerRole
    from models.company import Company, CompanyRole
    from models.knowledge import InterviewQuestion, LearningResource
    from models.skill import Skill

    embedder = _FakeEmbedder()
    store = QdrantVectorStore(
        mode="local",
        local_path=tmp_path / "qdrant_inc",
        collection_name="test_inc",
        dimension=embedder.dimension,
    )
    try:
        first = await run_knowledge_ingestion(
            db_session,
            knowledge_dir=_knowledge_dir(),
            embedder=embedder,
            store=store,
            use_tokenizer=False,
        )
        assert first.documents_new == first.documents_scanned
        assert first.embeddings_generated == first.chunks_generated
        assert first.embeddings_reused == 0

        second = await run_knowledge_ingestion(
            db_session,
            knowledge_dir=_knowledge_dir(),
            embedder=embedder,
            store=store,
            use_tokenizer=False,
        )
        assert second.documents_new == 0
        assert second.documents_updated == 0
        assert second.documents_unchanged == second.documents_scanned
        assert second.embeddings_generated == 0
        assert second.embeddings_reused == second.chunks_generated

        assert (await db_session.scalar(select(func.count()).select_from(Company))) == 20
        assert (await db_session.scalar(select(func.count()).select_from(CareerRole))) == 15
        assert (await db_session.scalar(select(func.count()).select_from(CompanyRole))) >= 20
        assert (await db_session.scalar(select(func.count()).select_from(Skill))) >= 100
        assert (await db_session.scalar(select(func.count()).select_from(LearningResource))) >= 120
        assert (await db_session.scalar(select(func.count()).select_from(InterviewQuestion))) == 200
    finally:
        store.close()


@pytest.mark.asyncio
async def test_qdrant_embedded_store_filter_and_delete(tmp_path: Path):
    datasets = load_and_validate_datasets(_knowledge_dir())
    chunks = build_knowledge_chunks(
        companies=datasets.companies,
        roles=datasets.roles,
        skill_guides=datasets.skill_guides,
        faqs=datasets.faqs,
    )
    embedder = _FakeEmbedder()
    vectors = await embedder.embed_texts([c.text for c in chunks])
    store = QdrantVectorStore(
        mode="local",
        local_path=tmp_path / "qdrant_filter",
        collection_name="test_filter",
        dimension=embedder.dimension,
    )
    try:
        store.upsert_chunks(chunks, vectors)
        qvec = await embedder.embed_query("Amazon Backend Developer")
        hits = store.search(
            qvec,
            top_k=3,
            min_score=0.2,
            filters=RetrievalFilters(source_type="company"),
        )
        assert len(hits) >= 1
        assert all(h.source_type == "company" for h in hits)
        assert any(h.company == "Amazon" for h in hits)

        store.delete_by_parent_doc("company:comp-amazon")
        assert store.count_points() == len(chunks) - 1
    finally:
        store.close()


@pytest.mark.asyncio
async def test_rag_service_grounded_answer_and_invalid_citation_rejection(tmp_path: Path):
    datasets = load_and_validate_datasets(_knowledge_dir())
    chunks = build_knowledge_chunks(
        companies=datasets.companies[:3],
        roles=datasets.roles[:2],
        skill_guides=[],
        faqs=[],
    )
    embedder = _FakeEmbedder()
    vectors = await embedder.embed_texts([c.text for c in chunks])
    store = QdrantVectorStore(
        mode="local",
        local_path=tmp_path / "qdrant_rag",
        collection_name="test_rag",
        dimension=embedder.dimension,
    )
    store.upsert_chunks(chunks, vectors)

    fake_llm = AsyncMock()
    fake_llm.generate_structured.return_value = LLMResult(
        parsed=RAGAnswerOutput(
            answer="Amazon focuses on DSA and system design [S1].",
            grounded=True,
            grounding_state="grounded",
            cited_source_ids=["S1", "S99_FAKE"],
            follow_up_suggestions=["What roles does Amazon offer?"],
        ),
        model_used="openai/gpt-oss-120b",
        latency_ms=410,
        request_id="req_rag_cite",
    )
    service = RAGService(embedder=embedder, store=store, llm=fake_llm)
    try:
        res = await service.answer_query(
            RAGQueryRequest(query="Amazon backend preparation", min_score=0.2)
        )
        assert res.grounded is True
        assert res.grounding_state == "grounded"
        # Fake citation S99_FAKE must be stripped
        assert [s.source_ref for s in res.sources] == ["S1"]
    finally:
        store.close()


@pytest.mark.asyncio
async def test_rag_service_returns_retrieval_only_on_llm_error(tmp_path: Path):
    datasets = load_and_validate_datasets(_knowledge_dir())
    chunks = build_knowledge_chunks(
        companies=datasets.companies[:3],
        roles=[],
        skill_guides=[],
        faqs=[],
    )
    embedder = _FakeEmbedder()
    vectors = await embedder.embed_texts([c.text for c in chunks])
    store = QdrantVectorStore(
        mode="local",
        local_path=tmp_path / "qdrant_fallback",
        collection_name="test_fb",
        dimension=embedder.dimension,
    )
    store.upsert_chunks(chunks, vectors)

    fake_llm = AsyncMock()
    fake_llm.generate_structured.side_effect = LLMError(
        "Rate limited",
        status_code=429,
        error_code="AI_RATE_LIMITED",
        retryable=True,
        request_id="req_429",
    )
    service = RAGService(embedder=embedder, store=store, llm=fake_llm)
    try:
        res = await service.answer_query(RAGQueryRequest(query="Amazon", min_score=0.0))
        assert res.grounded is False
        assert res.grounding_state == "retrieval_only"
        assert res.error_code == "AI_RATE_LIMITED"
        assert len(res.retrieved_results) >= 1
    finally:
        store.close()


@pytest.mark.asyncio
async def test_rag_endpoints_security_and_ingest_restriction(api_client):
    assert (await api_client.post("/rag/retrieve", json={"query": "Amazon"})).status_code == 401
    assert (await api_client.post("/rag/query", json={"query": "Amazon careers?"})).status_code == 401
    assert (await api_client.post("/rag/ingest")).status_code == 401
    assert (await api_client.get("/rag/companies")).status_code == 401
    assert (await api_client.get("/rag/roles")).status_code == 401
    assert (await api_client.get("/rag/resources")).status_code == 401
    assert (await api_client.get("/rag/interview-questions")).status_code == 401

    # Ordinary authenticated user must receive 403 on POST /rag/ingest
    reg = await api_client.post(
        "/auth/register",
        json={
            "full_name": "Rag Security Tester",
            "email": "rag_security_tester@example.com",
            "password": "StrongRagTestPassword!2026",
        },
    )
    assert reg.status_code in (200, 201)
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert (await api_client.post("/rag/ingest", headers=headers)).status_code == 403

    # Interview questions endpoint must never expose private answer keys
    iq_res = await api_client.get("/rag/interview-questions", headers=headers)
    assert iq_res.status_code == 200
    for item in iq_res.json():
        assert "reference_answer" not in item
        assert "expected_key_points" not in item
