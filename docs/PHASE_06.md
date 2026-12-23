# Phase 6 — Knowledge Base, Qdrant & RAG Pipeline

## Scope Implemented

- Curated starter datasets in `data/knowledge_base/`:
  - `companies.json` (8 companies)
  - `career_roles.json` (6 career roles)
  - `skill_guides.json` (15 skill guides)
  - `career_faqs.json` (10 career FAQs)
- Validation, cleaning, skill normalization, and idempotent SQL upsert into existing Phase 2 tables (no Alembic migration required).
- Deterministic section-aware chunking with UUID5 IDs and rich metadata payloads.
- Lazy-loaded `sentence-transformers` embedding service (`all-MiniLM-L6-v2`, 384-dim).
- Qdrant vector store supporting **embedded local storage** (`backend/storage/qdrant`, zero Docker) and **Qdrant Cloud** via environment variables.
- Grounded RAG Q&A service reusing `backend/ai/llm_engine.py` with strict JSON schema output, source citations, and `insufficient_context` fallback.
- FastAPI router `backend/routers/rag.py`:
  - `GET /rag/status`
  - `POST /rag/retrieve` (auth required)
  - `POST /rag/query` (auth required)
  - `POST /rag/ingest` (auth required)
- CLI script `backend/scripts/ingest_knowledge.py` (`--dry-run`, `--reset`).
- Frontend `KnowledgeAssistant` page at `/assistant` with source filter pills, confidence badge, expandable citations, sample prompts, and error/retry UI.

## Known Limitations

- In `QDRANT_MODE=local`, only one process can open `backend/storage/qdrant` at a time.
- Live PostgreSQL runtime and interactive browser visual screenshots remain unverified in this environment.
- First live run of `all-MiniLM-L6-v2` downloads the HuggingFace model weights (~90 MB) into the local cache.
