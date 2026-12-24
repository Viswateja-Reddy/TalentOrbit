# Phase 9 — AI Practice Tests & Assessment Engine

## Overview

Phase 9 adds a complete, deterministic-first Practice Tests and Assessment Engine to TalentOrbit. All core capabilities — question selection, timing, answer persistence, deterministic scoring, explanations, analytics, and skill evidence recording — function fully without AI enrichment. Optional RAG-based AI question generation is gated behind explicit user consent and falls back cleanly to the curated question bank.

## Architecture & Key Modules

### Database (`defa506ca1f9`, revises `09ae35b74ee7`)
- **Reused & extended** `practice_tests` and `practice_test_questions` for immutable attempt snapshots, timing, scoring policy, and answer state.
- **Reused & extended** `skill_evidence` with assessment evidence metadata and a partial unique index `uq_skill_evidence_user_skill_practice_test` (SQLite + PostgreSQL compatible).
- **Added** `assessment_question_bank` (optional DB-backed private bank) and `assessment_question_reports` (user issue flagging).

### Backend Services & Agent
- [`backend/ai/agents/assessment_agent.py`](../backend/ai/agents/assessment_agent.py) — `AssessmentAgent` extending `BaseAgent`.
- [`backend/services/assessment_question_bank_service.py`](../backend/services/assessment_question_bank_service.py) — backend-only cached loader & filter.
- [`backend/utils/assessment_selector.py`](../backend/utils/assessment_selector.py) — deterministic seeded selector with mixed/adaptive difficulty quotas and duplicate prevention.
- [`backend/utils/assessment_timer.py`](../backend/utils/assessment_timer.py) — server-authoritative UTC timing utilities.
- [`backend/services/assessment_scoring_service.py`](../backend/services/assessment_scoring_service.py) — pure deterministic scoring engine (standard + optional negative marking).
- [`backend/services/assessment_evidence_service.py`](../backend/services/assessment_evidence_service.py) — versioned skill evidence recording (`assessment_evidence_v1`) preserving manual and resume self-ratings.
- [`backend/services/assessment_generation_service.py`](../backend/services/assessment_generation_service.py) — optional bounded Groq structured MCQ generation with strict citation validation and fallback.
- [`backend/services/assessment_analytics_service.py`](../backend/services/assessment_analytics_service.py) — overview, recommendations, paginated history, and real trend analytics.
- [`backend/services/assessment_service.py`](../backend/services/assessment_service.py) — full lifecycle orchestration.
- [`backend/routers/assessments.py`](../backend/routers/assessments.py) — authenticated REST API under `/assessments`.

### Frontend Workspace
- Activated **Practice Tests** in the sidebar (removed Coming Soon).
- Added protected routes: `/practice-tests`, `/practice-tests/create`, `/practice-tests/:id`, `/practice-tests/:id/results`, `/practice-tests/history`, `/practice-tests/analytics`.
- Built pages: `PracticeTests.jsx`, `CreateAssessment.jsx`, `AssessmentSession.jsx`, `AssessmentResults.jsx`, `AssessmentHistory.jsx`, `AssessmentAnalytics.jsx`.
- Added API client: `frontend/src/services/assessmentService.js`.

## Private Answer Key Protection

- Active delivery schemas (`QuestionDeliveryResponse`, `AssessmentSessionResponse`) enforce `extra="forbid"` and **never** include `correct_option_id`, `correct_answer`, `explanation`, `distractor_explanations`, or `is_correct`.
- `GET /assessments/{id}/review` returns `403 Forbidden` until an attempt is finalized (`submitted` or `expired`).
- The curated question bank resides strictly in backend-only storage (`data/knowledge_base/assessment_questions.json`) and is never bundled into the frontend or indexed into public Qdrant payloads.
- **Security note:** If this repository is hosted publicly, the static JSON bank is visible in source control; higher-integrity deployments should provision private questions via `assessment_question_bank`.

## Commands

```powershell
# Rebuild & validate curated question bank (from backend/)
.\.venv\Scripts\python.exe -m scripts.build_assessment_bank
.\.venv\Scripts\python.exe -m scripts.validate_assessment_bank

# Run deterministic assessment benchmark (3,810 scenarios + scoring checks)
.\.venv\Scripts\python.exe -m scripts.evaluate_assessments
```

## Known Limitations

- Curated bank contains **400 original distinct MCQs** covering **112/112 catalog skills** (Easy, Medium, Hard for every skill) and **15/15 roles**, with a `1,280`-item shortfall below the optional `1,680` stretch target. Items are labeled `curated_original_unreviewed` pending human SME review.
- Live Groq AI MCQ generation was not executed during automated testing (mocked fallback verified).
- Interactive browser visual testing was not re-run in this phase.
