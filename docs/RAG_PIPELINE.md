# TalentOrbit RAG Pipeline

This document describes the Phase 6 Retrieval-Augmented Generation (RAG) architecture for TalentOrbit.

## End-to-End Flow

1. **Knowledge Datasets (`data/knowledge_base/`)**
   - `companies.json`: Target companies and role eligibility criteria.
   - `career_roles.json`: Career roles with required skills, target proficiency, and importance weights.
   - `skill_guides.json`: Concise skill learning & interview guides.
   - `career_faqs.json`: Placement, resume, DSA, system design, and behavioral interview FAQs.
2. **Validation & Cleaning (`backend/services/knowledge_loader.py`)**
   - Validates entries using strict Pydantic v2 schemas (`backend/schemas/knowledge.py`).
   - Normalizes skill names using `backend/utils/skill_normalizer.py`.
   - Deduplicates by natural keys (`normalized_name`, `normalized_title`, `id`).
3. **Structured Database Upsert**
   - Idempotently updates existing Phase 2 tables: `companies`, `career_roles`, `company_roles`, `skills`, `role_skill_requirements`.
4. **Document Chunking (`backend/ai/rag/chunker.py`)**
   - Splits content on sentence/word boundaries using `RAG_CHUNK_SIZE` (default `500`) and `RAG_CHUNK_OVERLAP` (default `80`).
   - Generates deterministic UUID5 IDs from `(source_type, source_id, chunk_index, content_hash)` so re-ingestion updates in place without duplicates.
5. **Embedding Generation (`backend/ai/rag/embeddings.py`)**
   - Lazily loads `sentence-transformers` with `all-MiniLM-L6-v2` (384-dimensional normalized vectors).
   - Runs encoding off the FastAPI event loop via `asyncio.to_thread`.
6. **Qdrant Vector Store (`backend/ai/rag/vector_store.py`)**
   - **Local embedded mode (default, no Docker required):** `QDRANT_MODE=local`, stored at `backend/storage/qdrant`.
   - **Qdrant Cloud mode:** set `QDRANT_MODE=cloud`, `QDRANT_URL=...`, and `QDRANT_API_KEY=...` in `backend/.env`.
   - Uses cosine distance (`Distance.COSINE`) and payload filters (`source_type`, `company`, `role`, `category`).
7. **Retrieval & Grounded Groq LLM (`backend/services/rag_service.py`)**
   - Retrieves top-K chunks above `RAG_MIN_SCORE` (`0.35`).
   - Skips the LLM and returns an honest `insufficient_context` response when no chunks pass the threshold.
   - Otherwise calls `backend/ai/llm_engine.py` with `RAG_SYSTEM_PROMPT` (`v1.0`) and strict JSON schema `RAGAnswerOutput`.
   - Maps `cited_source_ids` (`S1`, `S2`, ...) back to verified source objects with snippets and relevance scores.

## Running Ingestion

From `backend/`:

```powershell
# Validate and count chunks without writing
.\.venv\Scripts\python.exe -m scripts.ingest_knowledge --dry-run

# Full idempotent ingestion into SQL + embedded Qdrant (run while server is stopped)
.\.venv\Scripts\python.exe -m scripts.ingest_knowledge

# Recreate Qdrant collection cleanly
.\.venv\Scripts\python.exe -m scripts.ingest_knowledge --reset
```

Alternatively, trigger ingestion while the backend is running via the authenticated endpoint:

```
POST /rag/ingest?dry_run=false&reset=false
```

> **Note:** In Qdrant embedded local mode, only one process can hold the file lock on `backend/storage/qdrant`. Use `POST /rag/ingest` when the backend server is running, or stop the server before running the CLI script.
