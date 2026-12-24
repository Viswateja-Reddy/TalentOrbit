# Career Readiness & Scenario Simulation Scoring Reference

> All weights and learning-rate curves below are **configurable initial engineering heuristics** — NOT validated hiring probabilities or employment guarantees.

## 1. Weighted Career Readiness (`readiness_v1`)
- Role-specific demonstrated skills: `45%`
- Assessments: `20%`
- Interviews: `15%`
- Roadmap effort completion: `10%`
- Evaluated practical projects: `5%`
- Learning consistency: `5%`

Unavailable components are **excluded** (never converted to `0`) and remaining weights are normalized so `observed_readiness_score = SUM(score * weight) / SUM(available_weights)`.

### Worked Example (All Available)
`75×0.45 + 80×0.20 + 70×0.15 + 60×0.10 + 85×0.05 + 90×0.05 = 75.00%`

## 2. Role-Specific Skill Readiness (Target Saturation)
`attainment = MIN(current / target, 1.0)`
`role_skill_readiness = 100 × SUM(attainment × importance) / SUM(importance)`

### Worked Example
- Python: `70/80 × 1.0 = 0.875`
- SQL: `60/75 × 0.8 = 0.640`
- Docker: `20/50 × 0.5 = 0.200`
- **Total:** `1.715 / 2.3 × 100 = 74.57%`

## 3. Preparation Progress (Separate from Readiness)
`35% roadmap effort + 20% topic coverage + 15% milestones + 15% assessment coverage + 15% interview coverage`.

## 4. Conditional Scenario Projection Curve
`P(h) = P0 + (Ptarget - P0) × (1 - exp(-k × h))`
- Zero hours (`h = 0`) strictly produces `P0`.
- Study capacity example: `12 weeks × 5 days × 120 min = 7,200 min = 120 hrs` (`102 hrs` usable with 15% pace buffer).
- Assumption bands: Conservative (`0.65×`), Expected (`1.0×`), Optimistic (`1.35×`).
