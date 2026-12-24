# TalentOrbit Assessment Scoring & Evidence Policy

## Deterministic Scoring (`standard_v1`)

Scoring is performed strictly server-side without any LLM involvement:

- **Correct answer:** `+1` mark
- **Incorrect answer:** `0` marks (default)
- **Unanswered / cleared:** `0` marks
- **Score percentage:** `round(clamp((earned_marks / total_questions) * 100, 0, 100), 2)`
- **Attempt rate:** `round((attempted / total_questions) * 100, 2)`
- **Attempted accuracy:** `round((correct / attempted) * 100, 2)` if `attempted > 0`, else `null` (`N/A`)

### Optional Negative Marking (`negative_marking_v1`)

Only applied when explicitly enabled before starting an attempt:
- Correct: `+1`, Incorrect: `-0.25`, Unanswered: `0`
- Raw `earned_marks` is preserved; displayed percentage is clamped to `[0, 100]`.

### Verified Worked Examples

| Scenario | Correct | Incorrect | Unanswered | Earned Marks | Score % | Attempt Accuracy |
|---|---:|---:|---:|---:|---:|---:|
| 10q all unanswered | 0 | 0 | 10 | 0.0 | 0.0% | `null` |
| 20q (25% correct) | 5 | 15 | 0 | 5.0 | 25.0% | 25.0% |
| 10q (50% correct) | 5 | 5 | 0 | 5.0 | 50.0% | 50.0% |
| 20q (75% correct) | 15 | 3 | 2 | 15.0 | 75.0% | 83.33% |
| 10q (100% correct) | 10 | 0 | 0 | 10.0 | 100.0% | 100.0% |
| 10q negative marking | 7 | 2 | 1 | 6.5 | 65.0% | 77.78% |

## Skill Evidence Policy (`assessment_evidence_v1`)

- Original `manual` and `resume` self-ratings in `user_skills.proficiency_level` are **never overwritten**.
- Assessment evidence is recorded separately in `skill_evidence` with a partial unique index preventing duplicates per `(user_skill_id, practice_test_id)`.
- Excluded from independent fresh evidence:
  - Abandoned attempts
  - `retry_incorrect` revision attempts (`counts_for_evidence = false`)
  - Repeated `question_bank_id` values previously assessed by the same user
  - Unreviewed AI-generated questions
- Product-heuristic confidence bands:
  - `< 5` distinct eligible questions: `insufficient`
  - `5–9`: `preliminary`
  - `10–19`: `moderate`
  - `>= 20`: `stronger`
