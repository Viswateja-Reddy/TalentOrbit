# Phase 8.1 — Intelligent Roadmap Generation, Curriculum Expansion & Adaptive Scheduling Refinement

## Overview

Phase 8.1 resolves the roadmap quality and scheduling defects observed during manual browser testing of Phase 8—specifically empty trailing weeks, repetitive 2-topic-per-skill curriculum entries, generic `(Part 2)` task splits, greedy front-loading, and uninformative `"& more"` weekly headings—while preserving 100% AI-independent deterministic generation.

All previously completed Phases 1–8 functionality, user accounts, database records, existing roadmaps, and Qdrant vectors remain preserved. No database schema migration was required (`alembic head` remains `09ae35b74ee7`).

## Backup & Preservation

- **SQLite backup created prior to verification:** `backend/storage/backups/talentorbit_pre_phase8_1.db.bak` (`2,207,744` bytes, `PRAGMA integrity_check = ok`).
- Existing user roadmaps were **not** deleted or automatically regenerated.
- Existing Qdrant collection (`talentorbit_knowledge_bge_v1`) was **not** rebuilt or modified.

## Root Causes Identified

1. **Shallow curriculum dataset:** `data/knowledge_base/learning_topics.json` contained only `224` topics (`2` per skill across `112` skills), capping role plans at ~`2,520` minutes regardless of selected duration.
2. **Greedy front-loading:** The prior `_next_slot()` loop packed every learning unit into the earliest available days until the queue emptied, leaving later weeks blank.
3. **Generic task splitting:** Multi-session splits reused `(Part 2)` suffixes instead of meaningful continuation titles.
4. **No role-specific projects or spaced revision:** Extra study capacity in longer roadmaps (8–16+ weeks) had no structured multi-stage project or spaced recall activities referencing actual earlier topics.
5. **Generic weekly titles:** Headings such as `"Week 1: Feature Engineering & more"` did not communicate concrete weekly goals.

## Key Changes Implemented

### 1. Expanded Curriculum & Project Datasets
- Added [`backend/scripts/build_curriculum_v2.py`](../backend/scripts/build_curriculum_v2.py) to deterministically rebuild:
  - `data/knowledge_base/learning_topics.json`: expanded from `224` to **`626` specific learning units across `112` catalog skills** (5–13 hand-crafted specific units for high-frequency core skills including Python, JavaScript, React, SQL, FastAPI, Machine Learning, Feature Engineering, Linear Algebra, Matplotlib, RAG, LLMs, GenAI, Prompt Engineering, Embeddings, Vector DBs, NLP, Hugging Face, Model Evaluation, Docker, Embedded C, and MQTT; 5 distinct units for all remaining skills).
  - `data/knowledge_base/roadmap_projects.json`: added **`30` multi-stage role-specific practical projects** (`2` per career role across all `15` career roles, `5` concrete deliverable stages each).

### 2. Balanced Duration-Aware Scheduling Engine (`v2.0`)
- Rewrote [`backend/services/roadmap_scheduling_service.py`](../backend/services/roadmap_scheduling_service.py):
  - Added `clear_curriculum_cache()` and `load_roadmap_projects()`.
  - **Proficiency-adapted depth selection:** Skips introductory units when recorded proficiency is `>= 0.40`, and skips the first half when `>= 0.65` (for skills with `> 3` units), without silently assuming full mastery.
  - **Role-specific multi-stage projects:** Appends relevant project stages when `duration_weeks >= 3` and usable capacity permits.
  - **Structured spaced revision:** Schedules recall/review tasks referencing actual previously scheduled units when capacity remains (`duration_weeks >= 2`), never before the original unit.
  - **Proportional balanced weekly distribution:** Allocates units across all active weeks proportional to eligible study days per week, plus a rebalance pass to shift tail items into any empty active week.
  - **Specific continuation titles:** Replaced `(Part 2)` with `— Practice & Verification`.
  - **Informative week titles:** `_make_week_title()` generates skill-, project-, or deep-dive-specific headings.
  - **Explicit early-completion flag:** Returns `early_completion` with a clear warning if a curriculum legitimately finishes before the deadline rather than silently emitting empty buffer weeks.
  - **Strict invariants preserved:** Respects prerequisite topological ordering, daily minute caps, excluded weekdays, deadline boundaries, unique `stable_key`s, and positive task durations.

### 3. Reproducible Benchmark Harness
- Added [`backend/scripts/evaluate_roadmaps.py`](../backend/scripts/evaluate_roadmaps.py) to evaluate all `15 roles × 52 durations (1–52 weeks) × 6 daily study times (30–240 min) = 4,680` deterministic plans with AI disabled, plus the 4 exact reported browser scenarios.

## Before vs After (AI Disabled)

| Scenario | Before Empty Weeks | Before Weekly Minutes | After Empty Weeks | After Topics / Tasks | After Scheduled / Available Min | After Weekly Minutes |
|---|---:|---|---:|---:|---:|---|
| AI Engineer (`8w × 180m/d`) | **5 / 8** | `[900, 900, 720, 0, 0, 0, 0, 0]` | **0 / 8** | `99 / 117` | `6,330 / 7,200` | `[795, 795, 840, 795, 795, 840, 900, 570]` |
| AI Engineer (`16w × 180m/d`) | **13 / 16** | `[900, 900, 720, 0, …, 0]` | **0 / 16** | `139 / 160` | `8,730 / 14,400` | `[570, 555, 585, 585, 555, 555, 555, 600, 570, 630, 570, 600, 600, 600, 540, 60]` |
| Backend Developer (`8w × 120m/d`) | **3 / 8** | `[600, 600, 600, 600, 120, 0, 0, 0]` | **0 / 8** | `61 / 79` | `4,215 / 4,800` | `[570, 570, 600, 585, 585, 570, 600, 135]` |
| Frontend Developer (`16w × 120m/d`) | **12 / 16** | `[600, 600, 600, 510, 0, …, 0]` | **0 / 16** | `113 / 141` | `7,605 / 9,600` | `[495, 495, 525, 480, 510, 510, 510, 495, 525, 510, 510, 480, 480, 480, 480, 120]` |

## Full Benchmark Summary

See [`docs/ROADMAP_EVALUATION.md`](ROADMAP_EVALUATION.md) for the complete 4,680-case benchmark report (`0` unexplained empty weeks, `0` invariant violations, `26.47 ms` median latency).

## Known Limitations / Deferred Items

- Live Groq LLM enrichment (`ai_enrichment_enabled=true`) was not executed during this deterministic refinement.
- External learning resource URLs were not live-HTTP checked (`verification_status` remains `url_not_checked`).
- Interactive browser visual inspection of the refined generated roadmaps was not re-run in this step.
