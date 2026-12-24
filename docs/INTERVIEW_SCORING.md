# TalentOrbit Interview Scoring & Rubric Architecture (v1 & v2)

## Versioned Rubrics
Historical interviews retain their original `rubric_version` (`interview_rubric_v1`) and are **never silently recomputed**. All new Phase 10.3 evaluations use `interview_rubric_v2`.

### `interview_rubric_v2` (Active Default)
- **Technical (100%):** `technical_correctness` 30%, `conceptual_depth` 15%, `problem_solving_reasoning` 15%, `relevance` 10%, `completeness` 10%, `practical_understanding` 10%, `communication` 5%, `answer_structure` 5%.
- **HR / Behavioral (100%):** `situation_clarity` 15%, `task_understanding` 15%, `actions_decision_making` 25%, `results_impact` 20%, `communication` 15%, `relevance` 10%.
- **Project (100%):** `architecture_understanding` 20%, `technical_implementation` 20%, `individual_contribution` 15%, `technology_selection` 10%, `problem_solving` 15%, `tradeoffs_scalability` 10%, `communication` 10%.
- **Situational (100%):** `problem_understanding` 20%, `decision_making` 20%, `reasoning` 20%, `practicality` 15%, `risk_awareness` 15%, `communication` 10%.
- **Resume (100%):** `relevance` 20%, `authenticity_depth` 20%, `reasoning` 15%, `individual_contribution` 15%, `practical_understanding` 15%, `communication` 15%.

## Deterministic Weight Normalization
The LLM scores individual dimensions on a `0–10` scale (or `null` when genuinely non-applicable). The backend deterministically computes:

`score = sum(dim_score * weight for applicable dims) / sum(weight for applicable dims)`

### Worked Examples
- **v1 Technical:** `8*0.35 + 7*0.20 + 6*0.20 + 9*0.15 + 8*0.10 = 7.55` (`75.50%`)
- **v2 Technical:** `8*0.30 + 7*0.15 + 6*0.15 + 9*0.10 + 7*0.10 + 8*0.10 + 8*0.05 + 7*0.05 = 7.50` (`75.00%`)

## Performance Bands
- `strong`: ≥ 85% (`8.5/10`)
- `good`: 70%–84.9%
- `developing`: 50%–69.9%
- `needs_practice`: < 50%
- `not_evaluated`: score is `null` (never displayed as `0`)

## Weakness Prioritization Thresholds
- `< 2` evaluated questions: `insufficient_evidence`
- `avg < 4.5/10` (or `avg < 6.0` with `≥ 3` recurring mistakes): `critical`
- `avg < 6.0/10`: `high`
- `avg < 7.5/10`: `medium`
- `avg ≥ 7.5/10`: `low`
