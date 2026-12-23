# TalentOrbit — Database Schema Reference

TalentOrbit uses **SQLAlchemy 2.x** (async) with **Alembic** migrations. Local development uses **SQLite** (`sqlite+aiosqlite:///./storage/talentorbit.db`), and production supports **PostgreSQL** (`postgresql+asyncpg://...`).

- **Application tables:** 20
- **Migration tracking table:** 1 (`alembic_version`)
- **Primary keys:** Portable UUID (`Uuid(as_uuid=True)`) on all application tables
- **Timestamps:** Timezone-aware UTC (`DateTime(timezone=True)`)
- **Naming convention:** Explicit constraint/index naming in `backend/models/base.py` for Alembic compatibility

---

## Tables Overview

| Table | Purpose | Key Constraints & Indexes |
|---|---|---|
| `users` | User accounts & academic/career profile | Unique `email`; `cgpa` in `[0,10]`; `experience_years >= 0`; `graduation_year` in `[1950,2100]`; nullable `target_company_id`, `target_role_id` (`SET NULL`) |
| `skills` | Reusable catalog of technical/professional skills | Unique `normalized_name`; indexed `category` |
| `user_skills` | User's current skill proficiency (single source of truth) | Unique `(user_id, skill_id)`; `proficiency_level` in `[0.0,1.0]`; `user_id` `CASCADE`, `skill_id` `RESTRICT` |
| `resumes` | Resume file metadata & extracted JSON | `file_size >= 0`; `user_id` `CASCADE`; indexed `processing_status` |
| `companies` | Target company catalog | Unique `normalized_name`; indexed `industry` |
| `career_roles` | Target career role catalog | Unique `normalized_title`; indexed `category` |
| `company_roles` | Company–Role eligibility association | Unique `(company_id, role_id)`; `minimum_cgpa` in `[0,10]`; `minimum_experience >= 0`; both FKs `RESTRICT` |
| `role_skill_requirements` | Role skill baseline & importance weight | Unique `(role_id, skill_id)`; `required_proficiency` in `(0.0,1.0]`; `importance_weight > 0`; both FKs `RESTRICT` |
| `skill_gap_analyses` | Historical skill gap snapshots | `match_score` in `[0,100]`; JSON `existing_skills`, `missing_skills`, `recommended_skills`, `analysis_details` |
| `roadmaps` | Personalized career preparation roadmaps | `total_weeks > 0`; `current_week` in `[1,total_weeks]`; `target_end_date >= start_date`; `status` in `('active','completed','paused','archived')` |
| `roadmap_topics` | Weekly learning topics & milestones | `week_number > 0`; `estimated_hours >= 0`; `display_order >= 0`; nullable `skill_id` (`SET NULL`) |
| `roadmap_progress` | Topic completion state (1:0..1 with topic) | Unique `roadmap_topic_id` (`CASCADE`); CHECK `(completed = true AND completed_at IS NOT NULL) OR (completed = false AND completed_at IS NULL)` |
| `practice_tests` | Practice MCQ sessions & scores | `total_questions > 0`; `correct_answers` in `[0,total_questions]`; `score` in `[0,100]` |
| `practice_test_questions` | Individual MCQ items & answers | Unique `(practice_test_id, question_number)`; `question_number > 0`; JSON `options` |
| `interviews` | Mock interview sessions & rubric scores | All 5 scores nullable in `[0.0,10.0]` (`technical`, `communication`, `problem_solving`, `cultural_fit`, `overall`) |
| `interview_responses` | Interview Q&A, evaluation & follow-ups | Unique `(interview_id, question_number)`; composite FK `(parent_response_id, interview_id)` enforces follow-ups belong to the same interview; `answer_score` in `[0,10]` |
| `career_twins` | One-to-one evolving learner profile | Unique `user_id` (`CASCADE`); `twin_version > 0`; delegates current proficiency to `user_skills` |
| `skill_evidence` | Historical evidence behind proficiency updates | `previous_proficiency`, `evidence_score`, `updated_proficiency`, `evidence_weight` all in `[0.0,1.0]`; nullable source FKs (`SET NULL`) |
| `readiness_history` | Historical readiness calculations | `role_readiness_score` in `[0.0,1.0]`; `preparation_progress_score` in `[0.0,100.0]`; JSON `skill_snapshot` |
| `career_scenarios` | Simulated career strategy projections | `baseline_readiness`, `predicted_readiness` in `[0.0,1.0]`; `estimated_duration_weeks > 0`; simulated levels kept separate from `user_skills` |

---

## Scoring Scales & Units
- **Skill proficiency / evidence / readiness (`role_readiness_score`, `baseline_readiness`, `predicted_readiness`):** Normalized `0.0` – `1.0`.
- **Percentages (`match_score`, `practice_tests.score`, `preparation_progress_score`):** `0.0` – `100.0`.
- **Academic CGPA (`users.cgpa`, `company_roles.minimum_cgpa`):** `0.0` – `10.0`.
- **Interview rubric scores (`interviews.*_score`, `interview_responses.answer_score`):** `0.0` – `10.0`.

---

## Database vs. Application-Level Integrity
- **Enforced by database:** Primary keys, foreign keys (including `PRAGMA foreign_keys=ON` on SQLite), unique pairs, numeric range checks, roadmap status/date checks, `roadmap_progress` timestamp consistency, and same-interview follow-up links via composite FK on `interview_responses`.
- **Requires application-level validation (future phases):** Email/skill/company/role normalization before insert, cross-user ownership checks linking `skill_evidence` source FKs (`practice_test_id`, `interview_id`, `roadmap_topic_id`, `resume_id`) to the same user as `user_skill_id`, and hiding `practice_test_questions.correct_answer` from public API responses.

---

## SQLite vs. PostgreSQL Differences
- **UUIDs & JSON:** SQLAlchemy portable `Uuid(as_uuid=True)` and `JSON` map cleanly to `CHAR(32)`/`JSON` on SQLite and native `UUID`/`JSON` on PostgreSQL.
- **Pooling:** PostgreSQL uses `pool_size=5`, `max_overflow=10`, `pool_pre_ping=True`, `pool_recycle=1800`. SQLite uses `check_same_thread=False` with no pool size arguments.
- **Foreign keys:** Explicitly enabled per SQLite connection via `PRAGMA foreign_keys=ON`. PostgreSQL enforces foreign keys by default.
- **Boolean checks:** `roadmap_progress` uses SQL standard `completed = true` / `completed = false`, supported in both PostgreSQL and SQLite 3.23+.
- **Alembic batch mode:** `render_as_batch=True` is enabled automatically only for SQLite.

---

## Company-Specific Skill Overrides (Future)
Generic baseline requirements live in `role_skill_requirements`. Future company-specific overrides can be introduced as a separate normalized table referencing `company_roles.id` and `skills.id` without duplicating or conflicting with generic role baselines.
