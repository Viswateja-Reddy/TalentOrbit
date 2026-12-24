# TalentOrbit Assessment Evaluation Report (Phase 9.1)

## Question Bank Validation (`scripts.validate_assessment_bank`)

| Metric | Phase 9 | Phase 9.1 |
|---|---:|---:|
| Total unique curated MCQs | 400 | **2,265** |
| Easy / Medium / Hard | 134 / 136 / 130 | **755 / 755 / 755** |
| Catalog skills covered | 112 / 112 | **112 / 112** |
| Skills meeting quota | 1 / 112 | **112 / 112** |
| Career roles covered | 15 / 15 | **15 / 15** |
| Answer position counts (`a/b/c/d`) | 98/94/107/101 | **562/573/569/561** |
| Exact / near duplicates | 0 / 0 | **0 / 0** |
| Structural errors | 0 | **0** |
| DB ingestion (`assessment_question_bank`) | 0 rows | **2,265 rows (`consistent: true`)** |

## Deterministic Selection & Scoring Benchmark (`scripts.evaluate_assessments`)

Matrix: `112 skills × 6 counts (5,10,15,20,30,50) × 5 difficulties = 3,360` + `15 roles × 6 counts × 5 difficulties = 450` = **`3,810` scenarios** (AI disabled).

| Metric | Phase 9 | Phase 9.1 |
|---|---:|---:|
| Total scenarios | 3,810 | **3,810** |
| Fully generated assessments | 336 (8.82%) | **1,650 (43.31%)** |
| Valid insufficient-inventory responses | 3,474 | **2,160** |
| Unexpected failures | 0 | **0** |
| Duplicate / answer-key / difficulty violations | 0 / 0 / 0 | **0 / 0 / 0** |
| Avg / Median / P95 / Max latency | 0.12 / 0.077 / 0.363 / 1.609 ms | **0.283 / 0.154 / 1.035 / 23.274 ms** |

## Deterministic Scoring Checks

| Case | Earned Marks | Score % | Attempted | Attempt Accuracy |
|---|---:|---:|---:|---:|
| `0_pct_all_unanswered` (10q) | 0.0 | 0.0% | 0 | `null` |
| `25_pct` (20q) | 5.0 | 25.0% | 20 | 25.0% |
| `50_pct` (10q) | 5.0 | 50.0% | 10 | 50.0% |
| `75_pct` (20q) | 15.0 | 75.0% | 18 | 83.33% |
| `100_pct` (10q) | 10.0 | 100.0% | 10 | 100.0% |
| `negative_marking_10q_7c_2w_1u` | 6.5 | 65.0% | 9 | 77.78% |
