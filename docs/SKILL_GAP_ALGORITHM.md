# Skill Gap Algorithm

Internal proficiency values use `[0.0, 1.0]`. Display percentages (`0–100%`) are formatted only in the UI.

## Per-Skill Formulas

- `absolute_gap_i = max(0, R_i - U_i)`
- `fulfillment_i = min(U_i / R_i, 1.0)`
- `relative_gap_i = 1.0 - fulfillment_i`
- `priority_score_i = W_i * relative_gap_i`

## Overall Skill Alignment

```
Skill Alignment (%) = 100 * sum(W_i * fulfillment_i) / sum(W_i)
```

- Missing, `unrated`, and `needs_review` skills receive `0` recorded credit and remain visible separately from confirmed zero proficiency (`recorded_zero`).
- When there are no scorable requirements, the score is returned as `null` (`N/A`), never `0%` or `100%`.
- Evidence coverage reports the percentage of scorable skills with a confirmed numeric rating.

## Worked Example (`59.17%`)

- Python: `0.80 / 0.90`, weight `3`
- SQL: `0.70 / 0.80`, weight `2`
- FastAPI: `0.40 / 0.80`, weight `3`
- Docker: missing (`0`), weight `2`
- Result: `100 * (3*(0.8/0.9) + 2*(0.7/0.8) + 3*(0.4/0.8) + 0) / 10 = 59.17%`
