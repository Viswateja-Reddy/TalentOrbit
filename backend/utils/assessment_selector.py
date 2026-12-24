"""Deterministic, seeded question selection engine for Phase 9 assessments."""

import random
from typing import Optional

from utils.skill_normalizer import canonicalize_skill

MIXED_RATIOS = {"easy": 0.30, "medium": 0.50, "hard": 0.20}


def compute_difficulty_quotas(
    count: int,
    difficulty: str,
    *,
    prior_accuracy: Optional[float] = None,
    self_rating: Optional[float] = None,
) -> dict[str, int]:
    """Compute exact integer quotas per difficulty summing to ``count``."""
    if difficulty in {"easy", "medium", "hard"}:
        return {"easy": count if difficulty == "easy" else 0, "medium": count if difficulty == "medium" else 0, "hard": count if difficulty == "hard" else 0}

    ratios = dict(MIXED_RATIOS)
    if difficulty == "adaptive":
        estimate = prior_accuracy if prior_accuracy is not None else (self_rating if self_rating is not None else 0.35)
        if estimate < 0.45:
            ratios = {"easy": 0.60, "medium": 0.30, "hard": 0.10}
        elif estimate < 0.75:
            ratios = {"easy": 0.25, "medium": 0.50, "hard": 0.25}
        else:
            ratios = {"easy": 0.15, "medium": 0.40, "hard": 0.45}

    raw = {k: count * v for k, v in ratios.items()}
    quotas = {k: int(v) for k, v in raw.items()}
    rem = count - sum(quotas.values())
    # Deterministic largest-remainder rounding
    order = sorted(raw.keys(), key=lambda k: (-(raw[k] - quotas[k]), k))
    for i in range(rem):
        quotas[order[i % len(order)]] += 1
    return quotas


def compute_feasible_distribution(
    *,
    target_count: int,
    ideal_quotas: dict[str, int],
    available_by_diff: dict[str, int],
    strict_difficulty: bool = False,
) -> tuple[dict[str, int], bool]:
    """Adjust mixed/adaptive quotas deterministically when exact percentages exceed supply."""
    if strict_difficulty:
        dist = {
            k: min(ideal_quotas.get(k, 0), available_by_diff.get(k, 0))
            for k in ("easy", "medium", "hard")
        }
        return dist, dist != ideal_quotas

    assigned = {
        k: min(ideal_quotas.get(k, 0), available_by_diff.get(k, 0))
        for k in ("easy", "medium", "hard")
    }
    remaining = target_count - sum(assigned.values())
    adjusted = remaining > 0
    if remaining > 0:
        for k in ("medium", "easy", "hard"):
            spare = available_by_diff.get(k, 0) - assigned[k]
            if spare > 0:
                take = min(spare, remaining)
                assigned[k] += take
                remaining -= take
            if remaining <= 0:
                break
    return assigned, adjusted


def select_questions(
    pool: list[dict],
    *,
    requested_count: int,
    difficulty: str = "mixed",
    skill_weights: Optional[dict[str, float]] = None,
    seen_ids: Optional[set[str]] = None,
    prior_accuracy: Optional[float] = None,
    self_rating: Optional[float] = None,
    shuffle_questions: bool = True,
    shuffle_options: bool = True,
    seed: Optional[int] = None,
) -> dict:
    """Deterministically select unique questions respecting quotas and inventory."""
    rng = random.Random(seed if seed is not None else 42)
    seen = seen_ids or set()

    # Deduplicate input pool by id and content_hash
    deduped: list[dict] = []
    used_ids: set[str] = set()
    used_hashes: set[str] = set()
    for q in pool:
        qid = q.get("id")
        ch = q.get("content_hash") or q.get("question", "")
        if qid in used_ids or ch in used_hashes:
            continue
        used_ids.add(qid)
        used_hashes.add(ch)
        deduped.append(q)

    # Filter strictly by difficulty when a single level was requested
    if difficulty in {"easy", "medium", "hard"}:
        eligible = [q for q in deduped if q.get("difficulty") == difficulty]
    else:
        eligible = list(deduped)

    available = len(eligible)
    if available == 0:
        return {
            "selected": [],
            "available_count": 0,
            "insufficient_inventory": True,
            "difficulty_distribution": {"easy": 0, "medium": 0, "hard": 0},
        }

    target_n = min(requested_count, available)
    quotas = compute_difficulty_quotas(
        target_n,
        difficulty,
        prior_accuracy=prior_accuracy,
        self_rating=self_rating,
    )

    # Rank candidates: unseen first, then higher skill weight, then deterministic tie-breaker
    norm_weights = {}
    if skill_weights:
        for k, v in skill_weights.items():
            norm_weights[canonicalize_skill(k)[1]] = float(v)

    def _sort_key(q: dict) -> tuple:
        sk_norm = q.get("skill_normalized") or canonicalize_skill(q.get("skill", ""))[1]
        is_seen = 1 if q.get("id") in seen else 0
        w = -norm_weights.get(sk_norm, 1.0)
        return (is_seen, w, rng.random() if shuffle_questions else 0.0, q.get("id", ""))

    # Pick within difficulty quotas first
    selected: list[dict] = []
    picked_ids: set[str] = set()
    for level in ("easy", "medium", "hard"):
        need = quotas[level]
        if need <= 0:
            continue
        level_pool = sorted([q for q in eligible if q.get("difficulty") == level], key=_sort_key)
        for q in level_pool[:need]:
            selected.append(q)
            picked_ids.add(q["id"])

    # Fill any shortfall from remaining eligible items (when difficulty is mixed/adaptive)
    if len(selected) < target_n and difficulty in {"mixed", "adaptive"}:
        leftover = sorted([q for q in eligible if q["id"] not in picked_ids], key=_sort_key)
        for q in leftover[: target_n - len(selected)]:
            selected.append(q)
            picked_ids.add(q["id"])

    if shuffle_questions:
        rng.shuffle(selected)

    # Optionally shuffle options while preserving correct_option_id mapping cleanly
    final_items: list[dict] = []
    diff_dist = {"easy": 0, "medium": 0, "hard": 0}
    opt_labels = ["a", "b", "c", "d"]

    for q in selected:
        item = dict(q)
        diff_dist[item.get("difficulty", "medium")] = diff_dist.get(item.get("difficulty", "medium"), 0) + 1
        opts = [dict(o) for o in item.get("options", [])]
        if shuffle_options and len(opts) == 4:
            orig_cid = item["correct_option_id"]
            rng.shuffle(opts)
            remapped_opts = []
            new_cid = orig_cid
            for idx, o in enumerate(opts):
                new_id = opt_labels[idx]
                if o["id"] == orig_cid:
                    new_cid = new_id
                remapped_opts.append({"id": new_id, "text": o["text"]})
            item["options"] = remapped_opts
            item["correct_option_id"] = new_cid
        final_items.append(item)

    return {
        "selected": final_items,
        "available_count": available,
        "insufficient_inventory": available < requested_count,
        "difficulty_distribution": diff_dist,
    }
