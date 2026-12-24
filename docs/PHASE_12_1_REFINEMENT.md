# Phase 12.1 — Advanced Career Transition Intelligence, Readiness History, Scenario Management, AI Insights & Professional Career Reporting

## Overview

Phase 12.1 resolves all three user-reported issues from manual testing of Phase 12 while preserving the existing Phase 1–12 database schema (Alembic head `4c5c67cf642a`, 45 ORM tables / 46 physical SQLite tables) and Phase 11.1 / 11.2 Career Twin visualizations.

## Summary of Fixes

### Problem 1 — Career Transition Analyzer (A1–A10)
- **Backend (`backend/utils/transition_engine.py`, `backend/services/readiness_service.py`)**:
  - Returns complete individual skill sets for Shared ($C \cap T$), New Required ($T - C$), and Transferable Unique ($C - T$).
  - Enriches every skill with canonical ID, category, importance weight, current/target requirements, Career Twin self-reported/demonstrated/estimated proficiency, confidence, freshness, gap, status, missing prerequisites (from `data/knowledge_base/skill_prerequisites.json`), and estimated hours.
  - Computes an explainable **Transition Complexity Index** (35% unmet target weight / 25% new skill ratio / 20% gap magnitude / 10% prerequisite depth / 10% unverified evidence).
  - Builds an **effort & timeline calculator** (`5/10/15/20 hrs/wk` + custom slider) and a **prerequisite-aware 7-stage learning sequence** linked to `learning_topics.json` and `roadmap_projects.json`.
  - Adds consent-gated **AI Transition Advisor** (`POST /readiness/career-paths/transition/advisor`) with deterministic fallback.
- **Frontend (`frontend/src/components/readiness/transition/TransitionAnalyzer.jsx`)**:
  - 5 internal sub-tabs: Transition Overview, Skill Comparison, Transition Path, Effort & Timeline, AI Advisor.
  - Interactive SVG Venn diagram (click regions to filter skill lists/table), 3-column full skill lists, category flow chart, personalized comparison table, timeline slider, and cross-module links.

### Problem 2 — Readiness History Persistence & Clickable Saved Scenarios (B1–B10)
- **Root Cause Found**:
  - `backend/storage/talentorbit.db` contained 4 real `readiness_history` rows across multiple roles and companies, but the UI defaulted to filtering by the currently selected `role_id`, and `handleCalculate()` unconditionally displayed `"Readiness calculated and snapshot recorded."` even when deduplication or missing evidence skipped creating a new snapshot.
  - `career_scenarios` contained 3 real rows including `"90 day impact (Copy) (Copy)"` caused by unconditional `" (Copy)"` concatenation.
- **Fixes**:
  - `POST /readiness/calculate` now returns explicit `calculated`, `snapshot_created`, `snapshot_id`, `existing_snapshot_reused`, `persistence_status`, `exclusion_reason`, and `persistence_message`.
  - Dedup matching now includes `company_id` scope (`None` vs specific company).
  - Added `GET /readiness/history/{id}` and `POST /readiness/history/compare`, plus `role_id` / `company_scope` (`all`, `general`, `specific`) / `date_from` / `date_to` filters. UI defaults to **All Roles / All Companies**.
  - Added full scenario CRUD: `GET /scenarios/{id}`, `PATCH /scenarios/{id}` (rename/edit + version history in `assumptions.version_history`), smart duplicate numbering (`(Copy 1)`, `(Copy 2)`, never nested), `POST /scenarios/compare` (2–4 scenarios), `POST /scenarios/{id}/rebase-preview` & `/rebase`, `GET /scenarios/{id}/projection-vs-actual`, `POST /scenarios/{id}/roadmap-preview`, and `GET /scenarios/{id}/export` (JSON/CSV with formula injection escaping).
- **Frontend (`frontend/src/components/readiness/history/HistoryAndScenariosPanel.jsx`)**:
  - 4 internal sub-tabs: Readiness History, Saved Scenarios, Compare Scenarios, Projection vs Actual.
  - Clicking any saved scenario opens its editable detail view with version history, rebase preview/confirm, export, and delete confirmation modal.

### Problem 3 — Personalized Insights, Action Plans & Multi-Page PDF Report (C1–C15)
- **Backend**:
  - `backend/services/readiness_insight_service.py`: builds real data-grounded Executive Summary (deterministic + optional consent-gated Groq AI), Scorecard, Verified Strengths, Weaknesses & Root Cause, 2×2 Priority Matrix, 7/14/30-Day Action Plans, Matched Portfolio Projects & Learning Resources, Assessment/Interview/Roadmap Performance Intelligence, Alternative Career Paths, and Historical Trend.
  - `backend/services/readiness_report_service.py`: generates genuine multi-page A4 vector PDF reports using already-installed **PyMuPDF (`pymupdf`)** (no new dependencies), plus formula-escaped CSV and JSON exports.
- **Frontend (`frontend/src/components/readiness/insights/InsightsAndReportPanel.jsx`)**:
  - 5 internal sub-tabs: Executive Summary, Performance Intelligence, Improvement Plan, Career Recommendations, Report Center (Download Multi-Page PDF / CSV / JSON / Print View).

## Zero Schema Migrations
All Phase 12.1 enhancements reuse existing `readiness_history` and `career_scenarios` JSON columns, keeping all existing user snapshots and saved scenarios intact and backward-compatible.
