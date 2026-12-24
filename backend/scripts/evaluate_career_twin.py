"""Deterministic 5,000+ scenario Career Twin benchmark (Phase 11).

Usage:
    python -m scripts.evaluate_career_twin
"""

import json
import math
import random
import time

from utils.twin_decay import classify_freshness, compute_recency_weight, get_half_life_days
from utils.twin_priority import compute_improvement_priority
from utils.twin_scoring import (
    compute_evidence_confidence,
    compute_proficiency_triple,
    detect_ambiguous_combined_skill,
)
from utils.twin_velocity import classify_trend, compute_learning_velocity


def main() -> None:
    t0 = time.perf_counter()
    rng = random.Random(20261224)
    total = 0
    passed = 0
    failed = 0
    latencies: list[float] = []

    # 1. Exact worked example check
    ex = compute_proficiency_triple(self_reported_score=80.0, assessment_score=70.0, interview_score=60.0)
    assert ex["demonstrated_score"] == 65.33, f"Expected 65.33, got {ex['demonstrated_score']}"
    assert ex["estimated_score"] == 67.78, f"Expected 67.78, got {ex['estimated_score']}"

    # 2. Decay half-life exact checks
    assert compute_recency_weight(0, 180) == 1.0
    assert compute_recency_weight(180, 180) == 0.5
    assert compute_recency_weight(360, 180) == 0.25

    # 3. Learning velocity exact check: 50 -> 65 in 21 days = +5.0 pp/week
    assert compute_learning_velocity(50.0, 65.0, 21.0) == 5.0

    # 4. Ambiguous combined skill check
    assert len(detect_ambiguous_combined_skill("SQL, React, Java, DSA")) == 4
    assert detect_ambiguous_combined_skill("CI/CD") == []

    # 5. Run 5,000 randomized deterministic scenarios
    categories = ["Programming Languages", "Frameworks", "Databases", "Core CS", "Cloud", "Tools", "Behavioral"]
    for _ in range(5000):
        s0 = time.perf_counter()
        self_r = rng.choice([None, round(rng.uniform(0, 100), 2)])
        assess = rng.choice([None, round(rng.uniform(0, 100), 2)])
        interv = rng.choice([None, round(rng.uniform(0, 100), 2)])
        proj = rng.choice([None, None, round(rng.uniform(0, 100), 2)])
        cat = rng.choice(categories)
        age = rng.choice([None, rng.randint(0, 600)])

        triple = compute_proficiency_triple(
            self_reported_score=self_r,
            assessment_score=assess,
            interview_score=interv,
            project_score=proj,
        )
        hl = get_half_life_days(cat)
        rec_w = compute_recency_weight(age, hl) if age is not None else 0.0
        fresh = classify_freshness(age, hl)
        div = sum(1 for v in (assess, interv, proj) if v is not None)
        ind = div * rng.randint(1, 3) if div else 0
        conf = compute_evidence_confidence(
            independent_evidence_count=ind,
            source_diversity_count=div,
            avg_recency_weight=rec_w,
            avg_topic_coverage=rng.uniform(0.3, 1.0) if div else 0.0,
            avg_quality_weight=rng.uniform(0.5, 1.0) if div else 0.0,
            has_demonstrated_evidence=triple["is_demonstrated"],
        )
        prio = compute_improvement_priority(
            role_importance=rng.uniform(0.2, 1.0),
            demonstrated_score=triple["demonstrated_score"],
            estimated_score=triple["estimated_score"],
            confidence_score=conf["confidence_score"],
            freshness_status=fresh,
        )
        ok = True
        for k in ("self_reported_score", "demonstrated_score", "estimated_score"):
            v = triple[k]
            if v is not None and (math.isnan(v) or math.isinf(v) or v < 0.0 or v > 100.0):
                ok = False
        if math.isnan(conf["confidence_score"]) or not (0.0 <= conf["confidence_score"] <= 100.0):
            ok = False
        if math.isnan(prio["priority_score"]) or not (0.0 <= prio["priority_score"] <= 100.0):
            ok = False
        if div == 0 and triple["demonstrated_score"] is not None:
            ok = False
        if div == 0 and conf["confidence_score"] >= 25.0:
            ok = False
        _ = classify_trend([50.0, 60.0], 2.0)

        latencies.append((time.perf_counter() - s0) * 1000.0)
        total += 1
        if ok:
            passed += 1
        else:
            failed += 1

    latencies.sort()
    report = {
        "benchmark": "phase_11_career_twin_deterministic",
        "total_scenarios": total,
        "passed": passed,
        "failed": failed,
        "worked_example_demonstrated": ex["demonstrated_score"],
        "worked_example_estimated": ex["estimated_score"],
        "median_latency_ms": round(latencies[len(latencies) // 2], 4),
        "p95_latency_ms": round(latencies[int(len(latencies) * 0.95)], 4),
        "max_latency_ms": round(max(latencies), 4),
        "total_elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
    print(json.dumps(report, indent=2))
    if failed > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
