# Phase 12 — Career Readiness & Scenario Simulation

## Database Backup & Preservation
- **Consistent SQLite Backup:** `backend/storage/backups/talentorbit_pre_phase12.db.bak` (`8,466,432` bytes, `integrity: ok`, `fk: []`).
- **Schema Migrations:** **None required.** Reuses existing `readiness_history` and `career_scenarios` tables (`alembic head: 4c5c67cf642a`, `46` physical tables, `alembic check: No new upgrade operations detected.`).
- **Preserved Existing Data:** `users: 3`, `user_skills: 21`, `career_twins: 3`, `career_twin_skills: 21`, `career_twin_snapshots: 8`, `skill_evidence: 11`, `practice_tests: 13`, `interviews: 17`, `roadmaps: 5`, `assessment_question_bank: 2265`, `interview_questions: 1234`, `knowledge_documents: 389`.
- **Phase 11.1 & 11.2 Untouched:** Hybrid Metrics Overview and Collision-Free Skill Galaxy remain unchanged.

## Key Files Created / Modified
- **Pure Deterministic Engines:**
  - `backend/utils/readiness_scoring.py` (weighted readiness, role skill attainment with target saturation, preparation progress, readiness confidence, transition overlap)
  - `backend/utils/scenario_projection.py` (6 built-in learning strategies + custom allocation validation, study capacity, diminishing-returns curve, counterfactual skill sensitivity, conservative/expected/optimistic assumption band)
- **Services & Routers:**
  - `backend/services/readiness_service.py` (fixed `RoleSkillRequirement.required_proficiency` column name caught by integration test)
  - `backend/services/scenario_service.py` (strictly isolated simulations — never modifies `UserSkill`, `CareerTwin`, `SkillEvidence`, `PracticeTest`, `Interview`, or `Roadmap`)
  - `backend/routers/readiness.py` (`/readiness/*`)
  - `backend/routers/scenarios.py` (`/scenarios/*`)
  - `backend/main.py` (registered both routers)
- **Frontend:**
  - `frontend/src/services/readinessService.js`
  - `frontend/src/pages/CareerReadiness.jsx` (7-tab workspace: `Overview`, `Breakdown`, `Career Paths`, `What-If Simulator`, `Strategies`, `History & Saved`, `Insights & Report`)
  - `frontend/src/constants/routes.js`, `frontend/src/constants/navigation.js` (**Insights → Career Readiness** enabled), `frontend/src/routes/AppRoutes.jsx`
- **Benchmarks & Tests:**
  - `backend/scripts/evaluate_readiness.py` (`10,000/10,000` passed)
  - `backend/scripts/evaluate_scenarios.py` (`10,000/10,000` passed)
  - `backend/tests/test_readiness_phase12.py` (`6/6` passed)
  - `frontend/src/tests/CareerReadiness.test.jsx` (`2/2` passed)

## Verification Results
- `pip check`: `No broken requirements found.`
- `alembic current`: `4c5c67cf642a (head)` | `alembic check`: `No new upgrade operations detected.`
- `pytest -v tests/test_readiness_phase12.py`: **6/6 passed** (`4.55s`).
- `python -m scripts.evaluate_readiness`: **10,000/10,000 passed** (`worked_weighted_75_00: 75.0`, `worked_role_skills_74_57: 74.57`, median `0.2687 ms`).
- `python -m scripts.evaluate_scenarios`: **10,000/10,000 passed** (`capacity_example_hours: 120.0`, median `0.3625 ms`).
- `python -m scripts.ingest_knowledge --verify`: `389/389` vectors, `consistent: true`, `BAAI/bge-small-en-v1.5`, `bge_278b1179d2009908`.
- Frontend `npm.cmd run lint`: Passed (`0` errors).
- Frontend `npm.cmd run test`: **15/15 test files, 56/56 tests passed**.
- Frontend `npm.cmd run build`: Passed (`16.42s`, lazy `SkillGalaxyMap` chunk `26.72 kB` gzip `7.56 kB`).

## Limitations / Not Verified
- Interactive browser screenshots across viewports (`320×568`–`1920×1080`), dark/light visual QA, and print/PDF styling were not executed in this turn.
- Live Groq AI insight generation for Readiness/Scenarios was not wired/invoked in this turn; deterministic recommendations and formulas run fully offline.
- Full 140-test backend regression suite was not re-run after Phase 12 (Phase 12 tests 6/6 passed; Phase 11 full suite was 134/134 prior).
- Live PostgreSQL verification remains deferred (local SQLite dev DB used).
