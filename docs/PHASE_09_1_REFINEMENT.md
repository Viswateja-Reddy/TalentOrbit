# Phase 9.1 — Assessment Intelligence, Question Bank Expansion, Reliability & Cross-Phase Integration

## Summary

Phase 9.1 resolves the Phase 9 inventory shortage and completes modular authoring, idempotent DB bank ingestion, real-time availability checks, feasible mixed quota adjustment, RAG retrieval wiring, evidence confidence hardening, and cross-phase integrations across Phases 1–8.1—without starting Phase 10.

## Backup & Preservation

- **SQLite backup:** `backend/storage/backups/talentorbit_pre_phase9_1.db.bak` (`2,895,872` bytes, `PRAGMA integrity_check = ok`).
- **Alembic revision:** `defa506ca1f9 (head)` (no schema migration required).
- **Existing user data & Qdrant collection:** 100% preserved (`389 / 389` vectors, `talentorbit_knowledge_bge_v1`, `bge_278b1179d2009908`).

## Key Improvements

### 1. Modular 2,265-Question Curated Bank (`data/knowledge_base/assessments/`)
- Split authoritative source into **112 per-skill JSON files** across 10 domain folders with `assessments/manifest.json` (schema v2.0, dataset v9.1.0, SHA-256 checksums).
- Compiled deterministically into `data/knowledge_base/assessment_questions.json` via [`backend/scripts/compile_assessment_bank.py`](../backend/scripts/compile_assessment_bank.py).
- **Total unique MCQs:** **`2,265`** (**`755` Easy / `755` Medium / `755` Hard**) — **0** below quota across all **112** catalog skills and **15** career roles:
  - **16 high-demand skills (`825` total):** `DSA` (90: 30E/30M/30H), `Python` (60), `Java` (60), `JavaScript` (60), `SQL` (60), `DBMS` (60), `Machine Learning` (60), `Operating Systems` (45), `Computer Networks` (45), `OOP` (45), `React.js` (45), `Node.js` (45), `C` (45), `C++` (45), `HTML` (30), `CSS` (30).
  - **96 remaining skills (`1,440` total):** exact `5E / 5M / 5H = 15` each.
- **Quality & bias checks:** `a: 562`, `b: 573`, `c: 569`, `d: 561`; `0` exact duplicates; `0` near-duplicates; `0` invalid options/answers/explanations; `0` structural errors.
- **Honest review status:** Items are marked `original_unreviewed` (or pre-existing `curated_original_unreviewed`) pending human SME review.

### 2. Idempotent Question Bank Ingestion
- Added [`backend/scripts/ingest_assessment_bank.py`](../backend/scripts/ingest_assessment_bank.py) supporting `--validate-only`, `--dry-run`, incremental upsert, idempotent re-import (`0` inserted / `0` updated / `2,265` unchanged), and `--verify` (`json_count == db_count == 2265`).

### 3. Real-Time Inventory, Feasible Quotas & Real RAG Wiring
- Added [`backend/services/assessment_inventory_service.py`](../backend/services/assessment_inventory_service.py) and `POST /assessments/availability`.
- Added `compute_feasible_distribution()` in [`backend/utils/assessment_selector.py`](../backend/utils/assessment_selector.py) to satisfy mixed requests (e.g., 15 mixed from `5E/5M/5H`) cleanly instead of failing.
- Refined `classify_confidence()` in [`backend/services/assessment_evidence_service.py`](../backend/services/assessment_evidence_service.py) (`no_evidence` for 0, `stronger` requires `>= 20` distinct eligible questions across `>= 2` independent assessments).
- Wired real `rag_service.retrieve(RAGRetrieveRequest(...))` inside [`backend/services/assessment_service.py`](../backend/services/assessment_service.py) strictly when `ai_generation_enabled and ai_consent` (zero LLM/RAG calls when disabled).

### 4. Cross-Phase Frontend Integrations
- `Dashboard.jsx`: Added **Practice Tests** action button.
- `SkillGapAnalysis.jsx`: Added **Practice weak skills** linked to `/practice-tests/create?mode=skill_gap&analysis_id=...`.
- `LearningRoadmap.jsx`: Added **Take roadmap assessment** linked to `/practice-tests/create?mode=roadmap&roadmap_id=...`.
- `CreateAssessment.jsx`: Added **live real-time availability bar** showing Easy/Medium/Hard/Unseen counts and warning on insufficient supply before start.

## Before vs. After Benchmark (3,810 Scenarios, AI Disabled)

| Metric | Phase 9 (400 MCQs) | Phase 9.1 (2,265 MCQs) |
|---|---:|---:|
| Total curated MCQs | 400 | **2,265** |
| Skills meeting full quota | 1 / 112 | **112 / 112** |
| Fully generated assessments | 336 (8.82%) | **1,650 (43.31%)** |
| Valid insufficient-inventory responses | 3,474 | **2,160** |
| Unexpected failures | 0 | **0** |
| Duplicate / answer-key / difficulty violations | 0 / 0 / 0 | **0 / 0 / 0** |
| Median / P95 selector latency | 0.077 ms / 0.363 ms | **0.154 ms / 1.035 ms** |

## Known Limitations / Deferred Items

- Live Groq LLM MCQ generation was not executed (mocked fallback & RAG gating verified).
- Interactive browser visual testing (light/dark/mobile) was not re-run in this session.
- Human SME technical review of all 2,265 original items remains pending.
