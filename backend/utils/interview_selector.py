"""Deterministic open-ended interview question selector."""

import random
from typing import Optional


def select_interview_questions(
    pool: list[dict],
    *,
    interview_type: str,
    requested_count: int,
    difficulty: str = "mixed",
    seen_ids: Optional[set[str]] = None,
    seed: int = 42,
) -> dict:
    """Select unique open-ended questions matching mode and difficulty constraints."""
    rng = random.Random(seed)
    seen = seen_ids or set()

    # Deduplicate by question_id and normalized stem
    deduped: list[dict] = []
    used_ids: set[str] = set()
    used_stems: set[str] = set()
    for q in pool:
        qid = q.get("question_id") or q.get("id")
        stem = " ".join(str(q.get("question", "")).lower().split())
        if not qid or not stem or qid in used_ids or stem in used_stems:
            continue
        used_ids.add(qid)
        used_stems.add(stem)
        deduped.append(q)

    # Strict difficulty filter when single difficulty chosen
    if difficulty in {"easy", "medium", "hard"}:
        eligible = [q for q in deduped if str(q.get("difficulty", "")).lower() == difficulty]
    else:
        eligible = list(deduped)

    available = len(eligible)
    if available == 0:
        return {
            "selected": [],
            "available_count": 0,
            "insufficient_inventory": True,
        }

    def _rank(q: dict) -> tuple:
        qid = q.get("question_id") or q.get("id")
        return (1 if qid in seen else 0, rng.random(), str(qid))

    target = min(requested_count, available)

    # For mixed interviews, balance technical (50%), behavioral (25%), project (25%) when present
    if interview_type == "mixed" and available >= target:
        tech = sorted([q for q in eligible if q.get("norm_category") == "technical"], key=_rank)
        beh = sorted([q for q in eligible if q.get("norm_category") == "behavioral"], key=_rank)
        proj = sorted([q for q in eligible if q.get("norm_category") == "project"], key=_rank)
        want_tech = max(1, round(target * 0.50))
        want_beh = max(1 if target >= 3 else 0, round(target * 0.25))
        want_proj = max(0, target - want_tech - want_beh)

        picked: list[dict] = []
        picked_ids: set[str] = set()
        for bucket, need in ((tech, want_tech), (beh, want_beh), (proj, want_proj)):
            for item in bucket[:need]:
                qid = item.get("question_id") or item.get("id")
                if qid not in picked_ids:
                    picked.append(item)
                    picked_ids.add(qid)
        if len(picked) < target:
            for item in sorted(eligible, key=_rank):
                qid = item.get("question_id") or item.get("id")
                if qid not in picked_ids:
                    picked.append(item)
                    picked_ids.add(qid)
                if len(picked) >= target:
                    break
        return {
            "selected": picked[:target],
            "available_count": available,
            "insufficient_inventory": available < requested_count,
        }

    ordered = sorted(eligible, key=_rank)
    selected = ordered[:target]
    return {
        "selected": selected,
        "available_count": available,
        "insufficient_inventory": available < requested_count,
    }
