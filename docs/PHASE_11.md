# Phase 11 — Career Twin Engine

## Database Backup, Migration & Backfill
- **Consistent SQLite Backup:** `backend/storage/backups/talentorbit_pre_phase11.db.bak` (`8,253,440` bytes, `integrity: ok`, `fk: []`).
- **Incremental Alembic Migration:** `4c5c67cf642a` (`add_career_twin_phase11_tables`, parent `48f410f8f7d5`).
- **New Physical Tables (+5, total 46):**
  - `career_twin_skills`
  - `career_twin_snapshots`
  - `career_twin_events`
  - `career_twin_insights`
  - `career_twin_sync_states`
- **Reused Authoritative Tables:** `career_twins`, `user_skills`, `skill_evidence`, `practice_tests`, `interviews`, `roadmaps`, `resumes`.
- **Idempotent Existing-User Backfill:**
  - `--dry-run`: `users_found: 3`
  - Run #1: `users_processed: 3, twins_created: 3, snapshots_created: 3`
  - Run #2: `twins_created: 0, twins_updated: 3, snapshots_created: 0`
- **Preserved Existing Data:** `users: 3`, `user_skills: 20`, `skills: 118`, `resumes: 3`, `career_twins: 3`, `career_twin_skills: 20`, `career_twin_snapshots: 3`, `skill_evidence: 11`, `practice_tests: 13`, `interviews: 17`, `interview_responses: 94`, `roadmaps: 5`, `assessment_question_bank: 2265`, `interview_questions: 1234`, `knowledge_documents: 389`.
- **Integrity:** `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`, `alembic check = No new upgrade operations detected.`

## Architecture & Key Files
- **Models:** `backend/models/career_twin_extensions.py`
- **Deterministic Math Utilities:**
  - `backend/utils/twin_scoring.py` — 3-score proficiency model, evidence confidence, ambiguous combined skill detector.
  - `backend/utils/twin_decay.py` — exponential recency weighting & freshness bands.
  - `backend/utils/twin_velocity.py` — percentage-points/week learning velocity & conservative trend classification.
  - `backend/utils/twin_priority.py` — 5-factor improvement priority engine.
- **Agent & Service:**
  - `backend/ai/agents/career_twin_agent.py` — `BaseAgent` implementation with deterministic fallback + consent-gated Groq insights.
  - `backend/services/career_twin_service.py` — idempotent sync, overview, skill inventory/detail/explanation, evidence center, analytics, snapshots/compare, timeline, insights cache, split preview, formula-safe CSV/JSON exports.
- **Router:** `backend/routers/career_twin.py` (`/career-twin/*`)
- **CLI Scripts:** `backend/scripts/backfill_career_twins.py`, `backend/scripts/evaluate_career_twin.py`
- **Frontend:** `frontend/src/services/careerTwinService.js`, `frontend/src/pages/CareerTwin.jsx` (`/career-twin`, enabled in sidebar under **Insights → Career Twin**).

## Verification Results
- `pip check`: `No broken requirements found.`
- `alembic current`: `4c5c67cf642a (head)` | `alembic check`: `No new upgrade operations detected.`
- `pytest -v tests/test_career_twin_phase11.py`: **7/7 passed** (`7.22s`).
- `python -m scripts.evaluate_career_twin`: **5,000/5,000 passed** (`0.0884 ms` median, `worked_example_demonstrated: 65.33`, `worked_example_estimated: 67.78`).
- `python -m scripts.ingest_knowledge --verify`: `389/389` vectors, `consistent: true`, `BAAI/bge-small-en-v1.5`, `bge_278b1179d2009908`.
- Frontend `npm.cmd run lint`: Passed (`0` errors).
- Frontend `npm.cmd run test`: **13/13 test files, 44/44 tests passed** (`37.49s`).
- Frontend `npm.cmd run build`: Passed (`2,369` modules, `12.58s`).

## Limitations / Not Verified
- Interactive browser screenshots across viewports (`320px`–`1920px`), print/PDF styling, and live Groq AI insight call were not executed in this turn.
- Live PostgreSQL execution remains deferred (verified on local SQLite dev DB).
- Vite bundle-size warning (`index.js > 500 kB`) remains; route-level `React.lazy` splitting can be added later.
- Dashboard/Profile/Assessment/Interview inline summary widgets were left untouched to preserve verified layouts; Career Twin is directly accessible via the sidebar under **Insights → Career Twin**.
