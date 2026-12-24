"""Validate the curated TalentOrbit assessment question bank.

Checks:
- Unique question IDs
- Exact duplicate questions (normalized stem hash)
- Near-duplicate question stems (token Jaccard >= 0.85)
- Catalog skill coverage (all 112 skills) & role coverage (all 15 roles)
- Difficulty distribution per skill & globally
- Exactly 4 distinct non-empty options per question
- Valid correct_option_id reference
- Non-empty explanations
- Answer-position balance (a/b/c/d)

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.validate_assessment_bank
"""

from collections import Counter
import json
import re
import sys

from core.config import settings
from utils.skill_normalizer import canonicalize_skill

STRETCH_PER_SKILL = 15
STRETCH_TOTAL = 1680


def _stem_tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2}


def main() -> None:
    kb = settings.knowledge_base_path
    q_path = kb / "assessment_questions.json"
    if not q_path.exists():
        print(f"ERROR: Missing question bank at {q_path}")
        sys.exit(1)

    questions = json.loads(q_path.read_text(encoding="utf-8"))
    roles = json.loads((kb / "career_roles.json").read_text(encoding="utf-8"))
    topics = json.loads((kb / "learning_topics.json").read_text(encoding="utf-8"))
    catalog_skills = sorted({t["skill_name"] for t in topics})
    catalog_norms = {canonicalize_skill(s)[1]: s for s in catalog_skills}

    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    exact_dups = 0
    invalid_options = 0
    invalid_answers = 0
    missing_explanations = 0
    invalid_skills: list[str] = []
    diff_counter: Counter[str] = Counter()
    pos_counter: Counter[str] = Counter()
    per_skill: Counter[str] = Counter()
    per_skill_diff: dict[str, Counter[str]] = {}
    stems_by_skill: dict[str, list[tuple[str, set[str]]]] = {}
    near_dups: list[tuple[str, str]] = []

    for q in questions:
        qid = q.get("id", "<missing>")
        if qid in seen_ids:
            errors.append(f"Duplicate ID: {qid}")
        seen_ids.add(qid)

        ch = q.get("content_hash", "")
        if ch in seen_hashes:
            exact_dups += 1
            errors.append(f"Exact duplicate content: {qid}")
        seen_hashes.add(ch)

        opts = q.get("options", [])
        opt_ids = [o.get("id") for o in opts]
        opt_texts = [str(o.get("text", "")).strip() for o in opts]
        if len(opts) != 4 or len(set(opt_ids)) != 4 or any(not t for t in opt_texts) or len({t.lower() for t in opt_texts}) != 4:
            invalid_options += 1
            errors.append(f"Invalid options on {qid}")

        cid = q.get("correct_option_id")
        if cid not in opt_ids:
            invalid_answers += 1
            errors.append(f"Invalid correct_option_id '{cid}' on {qid}")
        else:
            pos_counter[cid] += 1

        if not str(q.get("explanation", "")).strip():
            missing_explanations += 1
            errors.append(f"Missing explanation on {qid}")

        sk = q.get("skill", "")
        _, norm, _ = canonicalize_skill(sk)
        if norm not in catalog_norms:
            invalid_skills.append(f"{qid}: {sk}")
        per_skill[norm] += 1
        d = q.get("difficulty", "")
        diff_counter[d] += 1
        per_skill_diff.setdefault(norm, Counter())[d] += 1

        toks = _stem_tokens(q.get("question", ""))
        for prev_id, prev_toks in stems_by_skill.get(norm, []):
            union = len(toks | prev_toks)
            if union and (len(toks & prev_toks) / union) >= 0.85:
                near_dups.append((prev_id, qid))
        stems_by_skill.setdefault(norm, []).append((qid, toks))

    uncovered_skills = [name for norm, name in sorted(catalog_norms.items(), key=lambda x: x[1]) if per_skill[norm] == 0]
    skills_below_stretch = [
        name for norm, name in sorted(catalog_norms.items(), key=lambda x: x[1]) if per_skill[norm] < STRETCH_PER_SKILL
    ]
    missing_diff_skills = [
        name
        for norm, name in sorted(catalog_norms.items(), key=lambda x: x[1])
        if any(per_skill_diff.get(norm, Counter())[d] == 0 for d in ("easy", "medium", "hard"))
    ]

    role_coverage = {}
    for role in roles:
        count = 0
        for sk in role["skills"]:
            _, norm, _ = canonicalize_skill(sk["name"])
            count += per_skill[norm]
        role_coverage[role["title"]] = count

    report = {
        "total_questions": len(questions),
        "stretch_target_total": STRETCH_TOTAL,
        "stretch_shortfall": max(0, STRETCH_TOTAL - len(questions)),
        "catalog_skills_total": len(catalog_skills),
        "covered_skills": len(catalog_skills) - len(uncovered_skills),
        "uncovered_skills": uncovered_skills,
        "skills_missing_any_difficulty": missing_diff_skills,
        "skills_below_stretch_15": len(skills_below_stretch),
        "covered_roles": sum(1 for v in role_coverage.values() if v > 0),
        "total_roles": len(roles),
        "role_question_counts": role_coverage,
        "difficulty_counts": dict(diff_counter),
        "answer_position_counts": dict(sorted(pos_counter.items())),
        "exact_duplicates": exact_dups,
        "near_duplicates": near_dups,
        "invalid_options": invalid_options,
        "invalid_answers": invalid_answers,
        "missing_explanations": missing_explanations,
        "invalid_skill_references": invalid_skills,
        "structural_errors": len(errors),
        "review_note": "Structural checks passed where structural_errors == 0. Domain/factual accuracy of individual items is marked 'curated_original_unreviewed' until human SME review.",
    }
    print(json.dumps(report, indent=2))
    if errors or uncovered_skills or invalid_skills:
        sys.exit(1)


if __name__ == "__main__":
    main()
