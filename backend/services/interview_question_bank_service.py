"""Backend-only curated open-ended interview question bank loader & filter."""

import json
from pathlib import Path
from typing import Optional

from core.config import settings
from utils.skill_normalizer import canonicalize_skill

_INTERVIEW_BANK_CACHE: list[dict] | None = None

_ROLE_ID_TO_TITLE = {
    "role-sde": "Software Development Engineer",
    "role-fullstack": "Full Stack Developer",
    "role-frontend": "Frontend Developer",
    "role-backend": "Backend Developer",
    "role-python-dev": "Python Developer",
    "role-java-dev": "Java Developer",
    "role-data-analyst": "Data Analyst",
    "role-data-scientist": "Data Scientist",
    "role-ml-engineer": "Machine Learning Engineer",
    "role-ai-engineer": "AI Engineer",
    "role-devops": "DevOps Engineer",
    "role-cloud": "Cloud Engineer",
    "role-cybersecurity": "Cybersecurity Analyst",
    "role-embedded": "Embedded Software Engineer",
    "role-iot": "IoT Developer",
}

CANONICAL_ROLE_ALIASES = {
    "full-stack developer": "Full Stack Developer",
    "fullstack developer": "Full Stack Developer",
    "full stack developer": "Full Stack Developer",
    "full-stack engineer": "Full Stack Developer",
    "software engineer": "Software Development Engineer",
    "backend engineer": "Backend Developer",
    "frontend engineer": "Frontend Developer",
    "ai/ml engineer": "AI Engineer",
}

CANONICAL_ROLES = list(_ROLE_ID_TO_TITLE.values())


def normalize_role_title(raw: str) -> str:
    s = (raw or "").strip()
    if s in _ROLE_ID_TO_TITLE:
        return _ROLE_ID_TO_TITLE[s]
    return CANONICAL_ROLE_ALIASES.get(s.lower(), s)


def clear_interview_bank_cache() -> None:
    global _INTERVIEW_BANK_CACHE
    _INTERVIEW_BANK_CACHE = None


def _norm_category(raw_cat: str, q_type: str = "") -> str:
    c = (raw_cat or "").lower()
    t = (q_type or "").lower()
    if "behavioral" in c or "hr" in c or t == "behavioral":
        return "behavioral"
    if "project" in c or t == "project":
        return "project"
    if "situational" in c or t == "situational":
        return "situational"
    if "resume" in c or "career" in c or t == "resume":
        return "resume"
    return "technical"


def _normalize_item(raw: dict) -> dict:
    item = dict(raw)
    item["question_id"] = raw.get("question_id") or raw.get("id")
    item["norm_category"] = _norm_category(raw.get("category", ""), raw.get("question_type", ""))
    norm_roles: list[str] = []
    for r in raw.get("roles") or []:
        nr = normalize_role_title(r)
        if nr not in norm_roles:
            norm_roles.append(nr)
    item["norm_roles"] = norm_roles
    # Determine single canonical primary role for quota counting
    primary_role = next((r for r in norm_roles if r in CANONICAL_ROLES), None)
    item["primary_role"] = primary_role
    norm_skills: list[str] = []
    for s in raw.get("skills") or []:
        cleaned = s.replace("skill-", "").replace("-", " ") if s.startswith("skill-") else s
        _, ns, _ = canonicalize_skill(cleaned)
        norm_skills.append(ns)
    item["norm_skills"] = norm_skills
    return item


def load_interview_bank() -> list[dict]:
    """Load original 200 interview questions + all modular Phase 10 questions."""
    global _INTERVIEW_BANK_CACHE
    if _INTERVIEW_BANK_CACHE is not None:
        return _INTERVIEW_BANK_CACHE

    kb: Path = settings.knowledge_base_path
    items: list[dict] = []
    seen_ids: set[str] = set()

    # 1. Existing 200 questions (preserved verbatim)
    legacy_path = kb / "interview_questions.json"
    if legacy_path.exists():
        for raw in json.loads(legacy_path.read_text(encoding="utf-8")):
            ni = _normalize_item(raw)
            if ni["question_id"] not in seen_ids:
                seen_ids.add(ni["question_id"])
                items.append(ni)

    # 2. Expanded modular bank under data/knowledge_base/interviews/**/*.json
    mod_root = kb / "interviews"
    if mod_root.exists():
        for p in sorted(mod_root.rglob("*.json")):
            if p.name == "manifest.json":
                continue
            for raw in json.loads(p.read_text(encoding="utf-8")):
                ni = _normalize_item(raw)
                if ni["question_id"] not in seen_ids:
                    seen_ids.add(ni["question_id"])
                    items.append(ni)

    _INTERVIEW_BANK_CACHE = items
    return _INTERVIEW_BANK_CACHE


def filter_interview_bank(
    *,
    interview_type: str = "technical",
    skills: Optional[list[str]] = None,
    role_title: Optional[str] = None,
) -> list[dict]:
    bank = load_interview_bank()
    role_lc = role_title.strip().lower() if role_title else None
    norm_skills = {canonicalize_skill(s)[1] for s in (skills or []) if s and s.strip()}

    # Category filter based on interview mode
    cat_map = {
        "technical": {"technical"},
        "behavioral": {"behavioral"},
        "project": {"project"},
        "situational": {"situational"},
        "resume": {"resume", "project"},
        "mixed": {"technical", "behavioral", "project"},
        "role": {"technical", "situational"},
        "company": {"technical", "behavioral", "situational"},
        "skill_gap": {"technical"},
        "roadmap": {"technical"},
        "assessment": {"technical"},
    }
    allowed_cats = cat_map.get(interview_type, {"technical"})

    out: list[dict] = []
    for q in bank:
        if q["norm_category"] not in allowed_cats:
            continue
        if interview_type in {"behavioral", "project", "situational", "resume"}:
            out.append(q)
            continue
        if role_lc and interview_type in {"role", "company"}:
            rset = {r.lower() for r in q["norm_roles"]}
            if role_lc in rset or "all roles" in rset or q["norm_category"] == "behavioral":
                out.append(q)
            continue
        if norm_skills and q["norm_category"] == "technical":
            if set(q["norm_skills"]) & norm_skills:
                out.append(q)
            continue
        out.append(q)

    # Graceful fallback for role/skill modes if exact intersection is empty
    if not out:
        out = [q for q in bank if q["norm_category"] in allowed_cats]
    return out
