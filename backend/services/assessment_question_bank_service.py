"""Backend-only curated assessment question bank loader and filter service."""

import json
from pathlib import Path
from typing import Optional

from core.config import settings
from utils.skill_normalizer import canonicalize_skill

_BANK_CACHE: list[dict] | None = None


def clear_question_bank_cache() -> None:
    global _BANK_CACHE
    _BANK_CACHE = None


def load_question_bank() -> list[dict]:
    """Load the private backend-only curated question bank (cached in memory)."""
    global _BANK_CACHE
    if _BANK_CACHE is not None:
        return _BANK_CACHE
    kb: Path = settings.knowledge_base_path
    q_path = kb / "assessment_questions.json"
    if not q_path.exists():
        _BANK_CACHE = []
        return _BANK_CACHE
    raw = json.loads(q_path.read_text(encoding="utf-8"))
    _BANK_CACHE = [q for q in raw if q.get("is_active", True)]
    return _BANK_CACHE


def list_available_topics() -> list[dict]:
    """Return unique (skill, topic) pairs without exposing answers."""
    seen: set[tuple[str, str]] = set()
    out: list[dict] = []
    for q in load_question_bank():
        pair = (q.get("skill", ""), q.get("topic", ""))
        if pair not in seen and pair[0] and pair[1]:
            seen.add(pair)
            out.append({"skill": pair[0], "topic": pair[1]})
    out.sort(key=lambda x: (x["skill"], x["topic"]))
    return out


def list_available_skills() -> list[str]:
    return sorted({q.get("skill", "") for q in load_question_bank() if q.get("skill")})


def filter_question_bank(
    *,
    skills: Optional[list[str]] = None,
    topics: Optional[list[str]] = None,
    role_title: Optional[str] = None,
    question_ids: Optional[set[str]] = None,
) -> list[dict]:
    """Filter curated questions by canonical skill names, topics, role, or explicit IDs."""
    bank = load_question_bank()
    if question_ids is not None:
        return [q for q in bank if q.get("id") in question_ids]

    norm_skills = {canonicalize_skill(s)[1] for s in (skills or []) if s and s.strip()}
    norm_topics = {t.strip().lower() for t in (topics or []) if t and t.strip()}
    role_lc = role_title.strip().lower() if role_title else None

    results: list[dict] = []
    for q in bank:
        q_norm = q.get("skill_normalized") or canonicalize_skill(q.get("skill", ""))[1]
        if norm_skills and q_norm not in norm_skills:
            continue
        if norm_topics and q.get("topic", "").strip().lower() not in norm_topics:
            continue
        if role_lc and not norm_skills:
            roles_lc = {r.lower() for r in (q.get("career_roles") or [])}
            if role_lc not in roles_lc:
                continue
        results.append(q)
    return results
