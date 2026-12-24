# Career Twin Scoring, Confidence, Freshness & Priority Formulas

> Note: All weights below are **configurable initial engineering heuristics**, not scientifically validated psychometric weights.

## 1. Three Separate Proficiency Values (0–100 Scale)
1. **Self-Reported Proficiency** — explicit rating from `user_skills` (manual or resume self-rated). **Never overwritten.**
2. **Demonstrated Proficiency** — excludes self-reports; aggregates eligible scored evidence (`assessment`, `interview`, `project`). `null` when none exists (distinct from a real score of `0`).
3. **Career Twin Estimated Proficiency** — combines all available sources with weight re-normalization across available sources only.

### Source Weights
- Self-reported: `15%`
- Practice assessment: `40%`
- Mock interview: `35%`
- Evaluated practical project: `10%`

### Worked Example
- Self-reported: `80%` | Assessment: `70%` | Interview: `60%` | No project
- **Demonstrated:** `(70 × 0.40 + 60 × 0.35) / (0.40 + 0.35) = 49 / 0.75 = 65.33%`
- **Combined Estimate:** `(80 × 0.15 + 70 × 0.40 + 60 × 0.35) / (0.15 + 0.40 + 0.35) = 61 / 0.90 = 67.78%`

## 2. Evidence Confidence (0–100 Scale)
- Volume (`30%`, diminishing returns `1 - exp(-n / 2.2)`), Source diversity (`20%`), Recency (`20%`), Topic coverage (`20%`), Quality (`10%`).
- Self-reported-only skills are capped at `very_low` (`"Unverified — no demonstrated evidence"`).
- Bands: `0–24 very_low`, `25–49 low`, `50–74 moderate`, `75–89 high`, `90–100 very_high`.

## 3. Exponential Recency Weighting & Freshness
`recency_weight = 2 ^ (-days_since_evidence / half_life_days)`
- Age `0` days → `1.0`, `1× half-life` → `0.5`, `2× half-life` → `0.25`.
- Default half-lives: Programming `180d`, Databases `180d`, Core CS `240d`, Frameworks `120d`, Cloud `120d`, Tools `120d`, Behavioral `180d`.

## 4. Learning Velocity
`velocity = (current_score - previous_score) / elapsed_days * 7` (percentage points/week).
- Example: `50% → 65%` in `21` days = `+5.0` pp/week.

## 5. Improvement Priority (0–100 Scale)
- Role importance `30%`, Skill gap severity `30%`, Recurring weakness `15%`, Revision urgency `15%`, Evidence uncertainty `10%`.
