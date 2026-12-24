"""Compile modular per-skill assessment JSON files into consolidated bank + manifest.

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.compile_assessment_bank
"""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from core.config import settings
from utils.skill_normalizer import canonicalize_skill

OPTION_IDS = ["a", "b", "c", "d"]

HIGH_DEMAND_QUOTAS = {
    "Python": 20,
    "Java": 20,
    "JavaScript": 20,
    "SQL": 20,
    "Data Structures and Algorithms": 30,
    "Database Management Systems": 20,
    "Operating Systems": 15,
    "Computer Networks": 15,
    "Object-Oriented Programming": 15,
    "React.js": 15,
    "Machine Learning": 20,
    "HTML": 10,
    "CSS": 10,
    "Node.js": 15,
    "C": 15,
    "C++": 15,
}


def required_per_diff(skill_name: str) -> int:
    return HIGH_DEMAND_QUOTAS.get(skill_name, 5)


def _content_hash(question: str, options: list[str]) -> str:
    norm = "||".join([re.sub(r"\s+", " ", question.strip().lower())] + sorted(o.strip().lower() for o in options))
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def main() -> None:
    kb: Path = settings.knowledge_base_path
    root = kb / "assessments"
    roles = json.loads((kb / "career_roles.json").read_text(encoding="utf-8"))
    roles_by_skill: dict[str, list[str]] = {}
    for role in roles:
        for sk in role.get("skills", []):
            _, norm, _ = canonicalize_skill(sk["name"])
            roles_by_skill.setdefault(norm, []).append(role["title"])

    files = sorted(p for p in root.rglob("*.json") if p.name != "manifest.json")
    all_questions: list[dict] = []
    file_checksums: dict[str, str] = {}
    per_skill_diff: dict[str, Counter] = {}
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    pos_counts: Counter = Counter()
    diff_counts: Counter = Counter()
    topic_counts: Counter = Counter()

    for fpath in files:
        raw = fpath.read_bytes()
        rel = str(fpath.relative_to(root)).replace("\\", "/")
        file_checksums[rel] = hashlib.sha256(raw).hexdigest()
        items = json.loads(raw.decode("utf-8"))
        for q in items:
            qid = q["id"]
            if qid in seen_ids:
                raise ValueError(f"Duplicate question ID across modular bank: {qid} ({rel})")
            seen_ids.add(qid)
            opts = q.get("options", [])
            if len(opts) != 4:
                raise ValueError(f"Question {qid} in {rel} must have exactly 4 options")
            ch = _content_hash(q["question"], [o["text"] for o in opts])
            if ch in seen_hashes:
                raise ValueError(f"Duplicate question content across modular bank: {qid} ({rel})")
            seen_hashes.add(ch)

            _, norm, _ = canonicalize_skill(q["skill"])
            q["skill_normalized"] = norm
            q["content_hash"] = ch
            q["career_roles"] = sorted(set(roles_by_skill.get(norm, [])))
            q.setdefault("version", 1)
            q.setdefault("secondary_skills", [])
            q.setdefault("company_tags", [])
            q.setdefault("category", "conceptual")
            q.setdefault("question_type", "single_choice")
            q.setdefault("source_type", "talentorbit_curated")
            q.setdefault("source_references", [])
            q.setdefault("verification_status", "original_unreviewed")
            q.setdefault("estimated_seconds", 45 if q["difficulty"] == "easy" else (60 if q["difficulty"] == "medium" else 90))
            q.setdefault("is_active", True)

            all_questions.append(q)
            per_skill_diff.setdefault(q["skill"], Counter())[q["difficulty"]] += 1
            diff_counts[q["difficulty"]] += 1
            pos_counts[q["correct_option_id"]] += 1
            topic_counts[q.get("topic", "General")] += 1

    out_path = kb / "assessment_questions.json"
    out_path.write_text(json.dumps(all_questions, indent=2, ensure_ascii=False), encoding="utf-8")

    shortfalls = {}
    for sk_name, dc in sorted(per_skill_diff.items()):
        req = required_per_diff(sk_name)
        miss = {d: max(0, req - dc[d]) for d in ("easy", "medium", "hard") if dc[d] < req}
        if miss:
            shortfalls[sk_name] = {"have": dict(dc), "required_each": req, "missing": miss}

    manifest = {
        "schema_version": "2.0",
        "dataset_version": "9.1.0",
        "total_questions": len(all_questions),
        "unique_questions": len(seen_hashes),
        "skills_count": len(per_skill_diff),
        "topics_count": len(topic_counts),
        "difficulty_counts": dict(diff_counts),
        "answer_position_counts": dict(sorted(pos_counts.items())),
        "quota_target_total": 2265,
        "skills_meeting_quota": len(per_skill_diff) - len(shortfalls),
        "skills_below_quota": len(shortfalls),
        "provenance": "talentorbit_curated_original",
        "verification_status": "original_unreviewed",
        "file_count": len(files),
        "file_checksums": file_checksums,
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "compiled_total": len(all_questions),
        "skills_count": len(per_skill_diff),
        "difficulty_counts": dict(diff_counts),
        "skills_meeting_quota": manifest["skills_meeting_quota"],
        "skills_below_quota": manifest["skills_below_quota"],
    }, indent=2))


if __name__ == "__main__":
    main()
