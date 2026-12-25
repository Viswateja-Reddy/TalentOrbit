# TalentOrbit Phase 13 Analytics Scoring & Mathematical Formulas

All formulas are implemented purely in `backend/utils/analytics_math.py` and verified against `backend/scripts/evaluate_analytics.py` (`10,000+` deterministic scenarios).

1. **Assessment Accuracy (Weighted vs Unweighted)**
   - Weighted question-level accuracy: `sum(correct) / sum(total_questions) * 100`.
     - Example: Test A `8/10` + Test B `15/20` → `23/30 = 76.67%`.
   - Unweighted average test accuracy: `mean(test_accuracy_pct)`.
     - Example: `(80 + 75) / 2 = 77.50%`.

2. **Period Comparison (Absolute pp vs Relative %)**
   - Absolute change: `current - previous` (e.g., `75 - 60 = +15.0 pts`).
   - Relative improvement: `(current - previous) / |previous| * 100` (e.g., `+25.0%`). Returns `None` when `previous == 0`.

3. **Scheduled-Day Adherence**
   - `completed_scheduled_days / scheduled_days * 100` (e.g., `8 / 10 = 80.0%`). Planned rest days are excluded.

4. **Effort-Weighted Roadmap Progress**
   - `completed_minutes / total_minutes * 100` (e.g., `(30 + 60) / 300 = 30.0%`).

5. **Goal Progress**
   - Higher-is-better: `(current - start) / (target - start) * 100` clamped to `[0, 100]` (e.g., `(60 - 40) / (80 - 40) = 50.0%`).
   - Lower-is-better: `(start - current) / (start - target) * 100` clamped to `[0, 100]`.

6. **Evaluated Interview Average (Excluding Unavailable Evaluations)**
   - `[80, None, 60]` → average `70.0%`, coverage `66.67%` (`None` is never converted to `0`).

7. **Safe Pearson Correlation**
   - Computed only when `paired_observations >= 5` and both series have non-zero variance. Correlation never implies causation.

8. **Action Center Ranking Weights**
   - Target role relevance `25%`, proficiency gap `20%`, evidence weakness `15%`, urgency/overdue `15%`, improvement potential `15%`, effort feasibility `10%`.
