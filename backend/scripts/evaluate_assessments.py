"""Reproducible Phase 9 deterministic assessment selection & scoring benchmark.

Base matrix (AI disabled):
  - 112 skills x 6 question counts x 5 difficulty modes = 3,360 scenarios
  - 15 career roles x 6 question counts x 5 difficulty modes = 450 scenarios
  - Total base scenarios = 3,810

Plus deterministic scoring benchmark (0%, 25%, 50%, 75%, 100%, unanswered, negative marking).

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.evaluate_assessments
"""

import json
import math
import time
from types import SimpleNamespace

from core.config import settings
from services.assessment_question_bank_service import (
    filter_question_bank,
    list_available_skills,
    load_question_bank,
)
from services.assessment_scoring_service import evaluate_assessment
from utils.assessment_selector import select_questions


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil(p / 100.0 * len(s))) - 1))
    return round(s[idx], 3)


def _run_scoring_benchmarks() -> dict:
    def _mk_qs(total: int, n_correct: int, n_wrong: int) -> list:
        out = []
        for i in range(total):
            if i < n_correct:
                sel, status = "a", "answered"
            elif i < n_correct + n_wrong:
                sel, status = "b", "answered"
            else:
                sel, status = None, "unanswered"
            out.append(
                SimpleNamespace(
                    id=i + 1,
                    selected_option_id=sel,
                    correct_option_id="a",
                    answer_status=status,
                    difficulty="medium",
                    skill_name="Python",
                    skill_id=None,
                    topic="Core",
                )
            )
        return out

    cases = {
        "0_pct_all_unanswered": evaluate_assessment(_mk_qs(10, 0, 0)),
        "25_pct": evaluate_assessment(_mk_qs(20, 5, 15)),
        "50_pct": evaluate_assessment(_mk_qs(10, 5, 5)),
        "75_pct": evaluate_assessment(_mk_qs(20, 15, 3)),
        "100_pct": evaluate_assessment(_mk_qs(10, 10, 0)),
        "negative_marking_10q_7c_2w_1u": evaluate_assessment(
            _mk_qs(10, 7, 2), negative_marking_enabled=True, negative_mark_penalty=0.25
        ),
    }
    assert cases["0_pct_all_unanswered"]["score"] == 0.0
    assert cases["0_pct_all_unanswered"]["attempt_accuracy"] is None
    assert cases["25_pct"]["score"] == 25.0
    assert cases["50_pct"]["score"] == 50.0
    assert cases["75_pct"]["score"] == 75.0
    assert cases["100_pct"]["score"] == 100.0
    assert cases["negative_marking_10q_7c_2w_1u"]["earned_marks"] == 6.5
    assert cases["negative_marking_10q_7c_2w_1u"]["score"] == 65.0

    return {
        k: {
            "score": v["score"],
            "earned_marks": v["earned_marks"],
            "attempted": v["attempted_questions"],
            "attempt_accuracy": v["attempt_accuracy"],
        }
        for k, v in cases.items()
    }


def main() -> None:
    kb = settings.knowledge_base_path
    load_question_bank()
    skills = list_available_skills()
    roles = [r["title"] for r in json.loads((kb / "career_roles.json").read_text(encoding="utf-8"))]
    counts = [5, 10, 15, 20, 30, 50]
    diffs = ["easy", "medium", "hard", "mixed", "adaptive"]

    total = 0
    full_ok = 0
    insufficient_handled = 0
    unexpected_fail = 0
    dup_violations = 0
    invalid_ans_violations = 0
    diff_violations = 0
    latencies: list[float] = []

    def _eval_one(pool: list[dict], cnt: int, diff: str, seed: int) -> None:
        nonlocal total, full_ok, insufficient_handled, unexpected_fail, dup_violations, invalid_ans_violations, diff_violations
        total += 1
        t0 = time.perf_counter()
        res = select_questions(pool, requested_count=cnt, difficulty=diff, seed=seed)
        latencies.append((time.perf_counter() - t0) * 1000.0)
        selected = res["selected"]

        seen: set[str] = set()
        for q in selected:
            if q["id"] in seen:
                dup_violations += 1
            seen.add(q["id"])
            opt_ids = {o["id"] for o in q.get("options", [])}
            if q.get("correct_option_id") not in opt_ids:
                invalid_ans_violations += 1
            if diff in {"easy", "medium", "hard"} and q.get("difficulty") != diff:
                diff_violations += 1

        if res["insufficient_inventory"]:
            if len(selected) == res["available_count"]:
                insufficient_handled += 1
            else:
                unexpected_fail += 1
        elif len(selected) == cnt:
            full_ok += 1
        else:
            unexpected_fail += 1

    seed_counter = 1
    for sk in skills:
        pool = filter_question_bank(skills=[sk])
        for c in counts:
            for d in diffs:
                _eval_one(pool, c, d, seed_counter)
                seed_counter += 1

    for rt in roles:
        pool = filter_question_bank(role_title=rt)
        for c in counts:
            for d in diffs:
                _eval_one(pool, c, d, seed_counter)
                seed_counter += 1

    report = {
        "total_scenarios": total,
        "skill_scenarios": len(skills) * len(counts) * len(diffs),
        "role_scenarios": len(roles) * len(counts) * len(diffs),
        "fully_generated_assessments": full_ok,
        "valid_insufficient_inventory_responses": insufficient_handled,
        "unexpected_failures": unexpected_fail,
        "duplicate_question_violations": dup_violations,
        "invalid_answer_key_violations": invalid_ans_violations,
        "difficulty_violations": diff_violations,
        "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 3),
        "median_latency_ms": _pct(latencies, 50),
        "p95_latency_ms": _pct(latencies, 95),
        "max_latency_ms": round(max(latencies), 3) if latencies else 0.0,
        "scoring_benchmarks": _run_scoring_benchmarks(),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
