"""Build the curated TalentOrbit assessment question bank JSON from original modules.

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.build_assessment_bank
"""

import hashlib
import json
from pathlib import Path
import re

from core.config import settings
from scripts.assessment_bank_data_part1 import QUESTIONS_PART_1
from scripts.assessment_bank_data_part2 import QUESTIONS_PART_2
from utils.skill_normalizer import canonicalize_skill

OPTION_IDS = ["a", "b", "c", "d"]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _content_hash(question: str, options: list[str]) -> str:
    norm = "||".join([re.sub(r"\s+", " ", question.strip().lower())] + [o.strip().lower() for o in sorted(options)])
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def build() -> None:
    kb: Path = settings.knowledge_base_path
    roles = json.loads((kb / "career_roles.json").read_text(encoding="utf-8"))

    # Map canonical skill -> career roles requiring/recommending it
    roles_by_skill: dict[str, list[str]] = {}
    for role in roles:
        for sk in role.get("skills", []):
            _, norm, _ = canonicalize_skill(sk["name"])
            roles_by_skill.setdefault(norm, []).append(role["title"])

    raw_items = QUESTIONS_PART_1 + QUESTIONS_PART_2
    counters: dict[str, int] = {}
    questions: list[dict] = []

    for idx, (skill, topic, difficulty, category, q_text, opts, correct_idx, explanation) in enumerate(raw_items):
        _, norm, _ = canonicalize_skill(skill)
        key_prefix = f"{_slug(skill)}-{_slug(topic)}-{difficulty}"
        counters[key_prefix] = counters.get(key_prefix, 0) + 1
        qid = f"{key_prefix}-{counters[key_prefix]:03d}"

        # Deterministic rotation to eliminate answer-position bias (~25% per a/b/c/d)
        shift = idx % 4
        rotated_opts = opts[shift:] + opts[:shift]
        new_correct_idx = (correct_idx - shift) % 4
        options_payload = [
            {"id": OPTION_IDS[i], "text": rotated_opts[i]} for i in range(4)
        ]

        est_sec = 45 if difficulty == "easy" else (60 if difficulty == "medium" else 90)
        questions.append(
            {
                "id": qid,
                "version": 1,
                "skill": skill,
                "skill_normalized": norm,
                "secondary_skills": [],
                "topic": topic,
                "difficulty": difficulty,
                "category": category,
                "question_type": "single_choice",
                "question": q_text,
                "options": options_payload,
                "correct_option_id": OPTION_IDS[new_correct_idx],
                "explanation": explanation,
                "career_roles": sorted(set(roles_by_skill.get(norm, []))),
                "company_tags": [],
                "estimated_seconds": est_sec,
                "source_type": "talentorbit_curated",
                "source_references": [],
                "verification_status": "curated_original_unreviewed",
                "content_hash": _content_hash(q_text, rotated_opts),
                "is_active": True,
            }
        )

    out_path = kb / "assessment_questions.json"
    out_path.write_text(json.dumps(questions, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(questions)} curated questions to {out_path}")


if __name__ == "__main__":
    build()
