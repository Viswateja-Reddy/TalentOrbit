"""Deterministic 10,000-scenario Career Readiness benchmark (Phase 12).

Usage:
    python -m scripts.evaluate_readiness
"""

import json
import math
import random
import time

from utils.readiness_scoring import (
    READINESS_COMPONENT_WEIGHTS,
    classify_readiness_band,
    compute_preparation_progress,
    compute_readiness_confidence,
    compute_role_skill_readiness,
    compute_weighted_readiness,
)


def main() -> None:
    t0 = time.perf_counter()
    rng = random.Random(202612241)

    # 1. Exact worked readiness example = 75.00%
    assert abs(sum(READINESS_COMPONENT_WEIGHTS.values()) - 1.0) < 1e-6
    ex_w = compute_weighted_readiness({
        "skills": 75.0, "assessments": 80.0, "interviews": 70.0,
        "roadmap": 60.0, "projects": 85.0, "consistency": 90.0,
    })
    assert ex_w["observed_readiness_score"] == 75.0, f"Expected 75.0, got {ex_w['observed_readiness_score']}"

    # 2. Exact worked role-skill readiness example = 74.57%
    ex_s = compute_role_skill_readiness([
        {"skill_id": "py", "skill_name": "Python", "target_proficiency": 80, "importance_weight": 1.0, "current_proficiency": 70},
        {"skill_id": "sql", "skill_name": "SQL", "target_proficiency": 75, "importance_weight": 0.8, "current_proficiency": 60},
        {"skill_id": "dk", "skill_name": "Docker", "target_proficiency": 50, "importance_weight": 0.5, "current_proficiency": 20},
    ])
    assert ex_s["score"] == 74.57, f"Expected 74.57, got {ex_s['score']}"

    # 3. 10,000 randomized deterministic scenarios
    total = 0
    passed = 0
    failed = 0
    latencies: list[float] = []

    for _ in range(10000):
        s0 = time.perf_counter()
        n_reqs = rng.randint(1, 10)
        reqs = []
        for i in range(n_reqs):
            reqs.append({
                "skill_id": f"sk-{i}",
                "skill_name": f"Skill {i}",
                "target_proficiency": rng.choice([50, 60, 70, 75, 80, 90]),
                "importance_weight": rng.choice([0.25, 0.5, 0.75, 1.0]),
                "current_proficiency": rng.choice([None, round(rng.uniform(0, 100), 2)]),
            })
        sr = compute_role_skill_readiness(reqs)
        wr = compute_weighted_readiness({
            "skills": sr["evaluated_only_score"],
            "assessments": rng.choice([None, round(rng.uniform(0, 100), 2)]),
            "interviews": rng.choice([None, round(rng.uniform(0, 100), 2)]),
            "roadmap": rng.choice([None, round(rng.uniform(0, 100), 2)]),
            "projects": rng.choice([None, None, round(rng.uniform(0, 100), 2)]),
            "consistency": rng.choice([None, round(rng.uniform(0, 100), 2)]),
        })
        prep = compute_preparation_progress(
            roadmap_effort_pct=rng.choice([None, rng.uniform(0, 100)]),
            assessment_coverage_pct=rng.uniform(0, 100),
            interview_coverage_pct=rng.uniform(0, 100),
        )
        conf = compute_readiness_confidence(
            skill_coverage_pct=sr["coverage_pct"],
            independent_evidence_count=rng.randint(0, 20),
            avg_freshness_score=rng.uniform(0, 100),
            source_diversity_count=rng.randint(0, 4),
            reliability_score=rng.uniform(0, 100),
        )
        _ = classify_readiness_band(wr["observed_readiness_score"], conf["confidence_score"])

        # Monotonicity check: raising first skill cannot lower full score
        bumped = [dict(r) for r in reqs]
        base_v = bumped[0]["current_proficiency"] or 0.0
        bumped[0]["current_proficiency"] = min(100.0, base_v + 10.0)
        sr2 = compute_role_skill_readiness(bumped)

        ok = True
        obs = wr["observed_readiness_score"]
        if obs is not None and (math.isnan(obs) or math.isinf(obs) or not (0.0 <= obs <= 100.0)):
            ok = False
        if not (0.0 <= sr["score"] <= 100.0) or sr2["score"] < sr["score"]:
            ok = False
        if not (0.0 <= prep["preparation_progress_score"] <= 100.0):
            ok = False
        if not (0.0 <= conf["confidence_score"] <= 100.0):
            ok = False

        latencies.append((time.perf_counter() - s0) * 1000.0)
        total += 1
        if ok:
            passed += 1
        else:
            failed += 1

    latencies.sort()
    print(json.dumps({
        "benchmark": "phase_12_readiness_deterministic",
        "total_scenarios": total,
        "passed": passed,
        "failed": failed,
        "worked_weighted_75_00": ex_w["observed_readiness_score"],
        "worked_role_skills_74_57": ex_s["score"],
        "median_latency_ms": round(latencies[len(latencies) // 2], 4),
        "p95_latency_ms": round(latencies[int(len(latencies) * 0.95)], 4),
        "max_latency_ms": round(max(latencies), 4),
        "total_elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }, indent=2))
    if failed > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
