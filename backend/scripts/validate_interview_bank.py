"""Validate the expanded open-ended TalentOrbit interview question bank (750+ Qs).

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.validate_interview_bank
"""

from collections import Counter
import json
import re
import sys

from services.interview_question_bank_service import (
    clear_interview_bank_cache,
    load_interview_bank,
)


def _norm_stem(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def main() -> None:
    clear_interview_bank_cache()
    items = load_interview_bank()
    seen_ids: set[str] = set()
    seen_stems: set[str] = set()
    dup_ids = 0
    dup_stems = 0
    empty_q = 0
    missing_criteria = 0
    cat_counts: Counter = Counter()
    diff_counts: Counter = Counter()
    role_counts: Counter = Counter()

    for q in items:
        qid = q["question_id"]
        if qid in seen_ids:
            dup_ids += 1
        seen_ids.add(qid)

        qtext = str(q.get("question") or "").strip()
        if not qtext:
            empty_q += 1
        stem = _norm_stem(qtext)
        if stem in seen_stems:
            dup_stems += 1
        seen_stems.add(stem)

        if not (q.get("expected_key_points") or []):
            missing_criteria += 1

        cat_counts[q["norm_category"]] += 1
        diff_counts[str(q.get("difficulty") or "medium").lower()] += 1
        for r in q.get("norm_roles") or []:
            role_counts[r] += 1

    report = {
        "total_questions": len(items),
        "category_counts": dict(cat_counts),
        "difficulty_counts": dict(diff_counts),
        "role_counts": dict(sorted(role_counts.items())),
        "duplicate_ids": dup_ids,
        "duplicate_stems": dup_stems,
        "empty_questions": empty_q,
        "missing_expected_key_points": missing_criteria,
        "meets_750_target": len(items) >= 750,
    }
    print(json.dumps(report, indent=2))
    if empty_q or dup_ids:
        sys.exit(1)


if __name__ == "__main__":
    main()
