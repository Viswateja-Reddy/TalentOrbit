"""Deterministic benchmark across 10,000+ Phase 13 analytics math scenarios."""

from datetime import date, timedelta
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils.analytics_math import (
    compute_assessment_accuracies,
    compute_conservative_projection,
    compute_effort_weighted_progress,
    compute_evaluated_average,
    compute_goal_progress,
    compute_period_delta,
    compute_safe_pearson,
    compute_scheduled_adherence,
    compute_streaks,
)


def main() -> None:
    rng = random.Random(20261224)
    total = 0
    passed = 0

    def check(label: str, cond: bool) -> None:
        nonlocal total, passed
        total += 1
        if not cond:
            raise AssertionError(f"FAILED: {label}")
        passed += 1

    # --- Exact worked examples from Phase 13 specification ---
    ex1 = compute_assessment_accuracies([{"correct": 8, "total": 10}, {"correct": 15, "total": 20}])
    check("ex1 weighted 76.67", ex1["weighted_question_accuracy_pct"] == 76.67)
    check("ex1 unweighted 77.50", ex1["unweighted_average_test_accuracy_pct"] == 77.5)

    ex2 = compute_period_delta(60.0, 75.0)
    check("ex2 abs +15", ex2["absolute_change"] == 15.0)
    check("ex2 rel +25", ex2["relative_change_pct"] == 25.0)

    check("ex3 adherence 80", compute_scheduled_adherence(8, 10) == 80.0)
    check("ex4 effort 30", compute_effort_weighted_progress(30 + 60, 300) == 30.0)
    check("ex5 goal 50", compute_goal_progress(40, 80, 60) == 50.0)

    ex6 = compute_evaluated_average([80.0, None, 60.0])
    check("ex6 avg 70", ex6["average_score"] == 70.0)
    check("ex6 cov 66.67", ex6["coverage_pct"] == 66.67)

    # Edge cases: zero denominators & constants
    check("zero denom adherence", compute_scheduled_adherence(0, 0) is None)
    check("zero denom effort", compute_effort_weighted_progress(10, 0) is None)
    check("delta zero prev", compute_period_delta(0.0, 20.0)["relative_change_pct"] is None)
    check("constant pearson", compute_safe_pearson([5, 5, 5, 5, 5], [1, 2, 3, 4, 5])["status"] == "constant_values")
    check("small pearson", compute_safe_pearson([1, 2, 3], [2, 4, 6])["status"] == "insufficient_samples")
    check("lower is better goal", compute_goal_progress(100, 50, 75, lower_is_better=True) == 50.0)

    # 10,000 randomized stress scenarios
    base_day = date(2026, 1, 1)
    for _ in range(2500):
        # 1. Assessment accuracies bounds
        atts = [{"correct": rng.randint(0, 20), "total": rng.randint(1, 20)} for _ in range(rng.randint(1, 6))]
        r = compute_assessment_accuracies(atts)
        w, u = r["weighted_question_accuracy_pct"], r["unweighted_average_test_accuracy_pct"]
        check("acc bounds", (0 <= w <= 100) and (0 <= u <= 100) and not math.isnan(w))

        # 2. Goal progress bounds
        s = rng.uniform(0, 100)
        t = rng.uniform(0, 100)
        c = rng.uniform(-10, 110)
        gp = compute_goal_progress(s, t, c, lower_is_better=rng.choice([True, False]))
        check("goal bounds", 0.0 <= gp <= 100.0 and not math.isnan(gp))

        # 3. Streaks monotonicity
        days = {base_day + timedelta(days=rng.randint(0, 60)) for _ in range(rng.randint(0, 25))}
        st = compute_streaks(days)
        check("streak invariant", 0 <= st["current_streak"] <= st["longest_streak"] <= st["active_days"])

        # 4. Projection bounds
        cur = rng.uniform(0, 100)
        vel = rng.uniform(-5, 10)
        pr = compute_conservative_projection(cur, vel, horizon_weeks=8, min_observations=2, observation_count=5)
        check("proj bounds", pr["available"] and all(0 <= p["conservative"] <= 100 and 0 <= p["expected"] <= 100 and 0 <= p["optimistic"] <= 100 for p in pr["points"]))

    print(f"Analytics math benchmark: {passed}/{total} scenarios passed")


if __name__ == "__main__":
    main()
