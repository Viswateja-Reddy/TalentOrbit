"""Deterministic 10,000-scenario Career Scenario Simulation benchmark (Phase 12).

Usage:
    python -m scripts.evaluate_scenarios
"""

import json
import math
import random
import time

from utils.scenario_projection import (
    LEARNING_STRATEGIES,
    compute_skill_sensitivity,
    compute_study_capacity,
    project_skill_gain,
    simulate_strategy_outcome,
)


def main() -> None:
    t0 = time.perf_counter()
    rng = random.Random(202612242)

    # Exact capacity worked example: 12 wks × 5 days × 120 min = 7,200 min = 120 hrs
    cap = compute_study_capacity(12, 5, 120, pace_buffer_ratio=0.15)
    assert cap["total_minutes"] == 7200 and cap["total_hours"] == 120.0

    # Zero-hour proof: strictly zero gain
    assert project_skill_gain(55.0, 85.0, 0.0) == 55.0

    strategies = list(LEARNING_STRATEGIES.keys())
    total = 0
    passed = 0
    failed = 0
    latencies: list[float] = []

    for _ in range(10000):
        s0 = time.perf_counter()
        n = rng.randint(2, 8)
        reqs = [
            {
                "skill_id": f"sk-{i}",
                "skill_name": f"Skill {i}",
                "target_proficiency": rng.choice([60, 70, 75, 80, 90]),
                "importance_weight": rng.choice([0.25, 0.5, 0.75, 1.0]),
                "current_proficiency": round(rng.uniform(0, 90), 2),
            }
            for i in range(n)
        ]
        orig_copy = [dict(r) for r in reqs]
        strat = rng.choice(strategies)
        usable = rng.uniform(0.0, 240.0)

        out = simulate_strategy_outcome(requirements=reqs, strategy_id=strat, usable_hours=usable)
        if total < 200:
            _ = compute_skill_sensitivity(reqs)

        # Verify zero mutation of baseline inputs
        unmutated = all(reqs[i]["current_proficiency"] == orig_copy[i]["current_proficiency"] for i in range(n))
        bounded = (
            0.0 <= out["baseline_score"] <= 100.0
            and 0.0 <= out["projected_score"] <= 100.0
            and 0.0 <= out["conservative_score"] <= 100.0
            and 0.0 <= out["optimistic_score"] <= 100.0
            and not math.isnan(out["projected_score"])
        )
        ordered = out["conservative_score"] <= out["projected_score"] + 0.01 <= out["optimistic_score"] + 0.02
        zero_ok = (usable > 0.0) or (out["projected_improvement_pts"] == 0.0)

        ok = unmutated and bounded and ordered and zero_ok
        latencies.append((time.perf_counter() - s0) * 1000.0)
        total += 1
        if ok:
            passed += 1
        else:
            failed += 1

    latencies.sort()
    print(json.dumps({
        "benchmark": "phase_12_scenarios_deterministic",
        "total_scenarios": total,
        "passed": passed,
        "failed": failed,
        "capacity_example_hours": cap["total_hours"],
        "median_latency_ms": round(latencies[len(latencies) // 2], 4),
        "p95_latency_ms": round(latencies[int(len(latencies) * 0.95)], 4),
        "max_latency_ms": round(max(latencies), 4),
        "total_elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }, indent=2))
    if failed > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
