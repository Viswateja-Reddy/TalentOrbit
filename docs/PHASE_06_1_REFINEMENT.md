# Phase 6.1 — Knowledge Base Expansion, RAG Refinement & Real Integration Verification

## Key Changes

1. **Locked Embedding Model Restored:** Switched default from `all-MiniLM-L6-v2` to `BAAI/bge-small-en-v1.5` (384-dim, CPU, normalized, query-only retrieval instruction) in `backend/ai/rag/embeddings.py` with versioned collection `talentorbit_knowledge_bge_v1` and embedding fingerprint `bge_278b1179d2009908`.
2. **Expanded Curated Datasets (`data/knowledge_base/`):**
   - `companies.json`: 20 companies (no fabricated CGPA/backlog/salary defaults; drive-specific criteria remain `null`).
   - `career_roles.json`: 15 roles (including independent Embedded Software Engineer and IoT Developer) with 168 heuristic role-skill mappings.
   - `skills.json`: 112 unique normalized skills across all categories.
   - `learning_resources.json`: 129 unique resources (0 duplicate URLs; marked `url_not_checked` offline).
   - `interview_questions.json`: 200 original questions across 20 categories (private answer keys excluded from vectors & public APIs).
   - `skill_guides.json`: 15 guides preserved.
   - `career_faqs.json`: 10 FAQs preserved.
   - `evaluation/retrieval_queries.json`: 40 evaluation queries (20 calibration, 20 held-out).
   - `manifest.json`: SHA-256 checksums and counts.
3. **Database Migration:** Added `8e75cf9eec11` (`add_knowledge_base_tables`: `learning_resources`, `interview_questions`, `knowledge_documents`, `knowledge_index_runs`). Existing user data preserved (`3` users, `2` resumes, `11` user skills).
4. **Tokenizer-Aware Chunking & Incremental Indexing:** Upgraded `chunker.py` and `knowledge_ingestion_service.py` with content-hash + fingerprint tracking, unchanged-embedding reuse, stale cleanup, and CLI flags (`--dry-run`, `--incremental`, `--verify`, `--rebuild`).
5. **Hybrid Retrieval:** Added `backend/ai/rag/lexical.py` (symbol-preserving BM25 + weighted Reciprocal Rank Fusion) and calibrated `RAG_MIN_SCORE = 0.58`.
6. **API Security:** Restricted `POST /rag/ingest` (`403` for ordinary authenticated users; CLI-only by default). Added protected catalog browsing endpoints (`/rag/companies`, `/rag/roles`, `/rag/resources`, `/rag/interview-questions` without private answer keys).
7. **Frontend Refinement:** Updated `KnowledgeAssistant.jsx` with distinct **Search Knowledge** (no Groq tokens) and **Ask AI** actions, expanded source filters, `Free only` toggle, clear filters, `retrieval_only` fallback, and removed raw cosine percentages.
8. **Windows Setup Script:** Added `scripts/setup_knowledge.bat`.
