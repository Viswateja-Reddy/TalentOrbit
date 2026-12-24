"""Reproducible Phase 10 deterministic interview selection & scoring benchmark.

Base role matrix:
  15 career roles x 5 difficulty modes x 6 counts (3,5,7,10,15,20) x 3 experience levels
  = 1,350 scenarios (AI disabled).

Plus deterministic rubric scoring verification including the exact 75.50% worked example.

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.evaluate_interviews
"""

import json
import math
import time

from core.config import settings
from services.interview_question_bank_service import (
    clear_interview_bank_cache,
    filter_interview_bank,
)
from utils.interview_rubrics import RUBRIC_VERSION_V1, compute_weighted_rubric_score
from utils.interview_selector import select_interview_questions


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil(p / 100.0 * len(s))) - 1))
    return round(s[idx], 3)


def main() -> None:
    clear_interview_bank_cache()
    kb = settings.knowledge_base_path
    roles = [r["title"] for r in json.loads((kb / "career_roles.json").read_text(encoding="utf-8"))]
    diffs = ["easy", "medium", "hard", "mixed", "adaptive"]
    counts = [3, 5, 7, 10, 15, 20]
    exps = ["fresher", "junior", "intermediate"]

    total = 0
    full_ok = 0
    insufficient = 0
    unexpected_fail = 0
    dup_viol = 0
    diff_viol = 0
    latencies: list[float] = []

    seed = 1
    for role in roles:
        pool = filter_interview_bank(interview_type="role", role_title=role)
        for d in diffs:
            for c in counts:
                for _exp in exps:
                    total += 1
                    t0 = time.perf_counter()
                    res = select_interview_questions(
                        pool,
                        interview_type="role",
                        requested_count=c,
                        difficulty=d,
                        seed=seed,
                    )
                    latencies.append((time.perf_counter() - t0) * 1000.0)
                    seed += 1
                    sel = res["selected"]
                    seen: set[str] = set()
                    for q in sel:
                        qid = q.get("question_id")
                        if qid in seen:
                            dup_viol += 1
                        seen.add(qid)
                        if d in {"easy", "medium", "hard"} and str(q.get("difficulty", "")).lower() != d:
                            diff_viol += 1
                    if res["insufficient_inventory"]:
                        if len(sel) == res["available_count"]:
                            insufficient += 1
                        else:
                            unexpected_fail += 1
                    elif len(sel) == c:
                        full_ok += 1
                    else:
                        unexpected_fail += 1

    # Exact worked technical rubric example: 8*0.35 + 7*0.20 + 6*0.20 + 9*0.15 + 8*0.10 = 7.55 (75.50%)
    worked = compute_weighted_rubric_score(
        "technical",
        {
            "technical_correctness": 8,
            "concept_coverage": 7,
            "reasoning": 6,
            "relevance": 9,
            "communication_clarity": 8,
        },
        rubric_version=RUBRIC_VERSION_V1,
    )
    assert worked == 7.55, f"Expected 7.55, got {worked}"

    report = {
        "total_scenarios": total,
        "fully_assembled": full_ok,
        "valid_insufficient_inventory": insufficient,
        "unexpected_failures": unexpected_fail,
        "duplicate_violations": dup_viol,
        "difficulty_violations": diff_viol,
        "median_latency_ms": _pct(latencies, 50),
        "p95_latency_ms": _pct(latencies, 95),
        "max_latency_ms": round(max(latencies), 3) if latencies else 0.0,
        "scoring_worked_example_75_5": worked,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
