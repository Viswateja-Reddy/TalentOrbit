"""Validation utilities for curated and AI-generated assessment questions."""

import hashlib
import re
from typing import Iterable


def normalize_stem(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def compute_question_hash(question: str, option_texts: list[str]) -> str:
    payload = "||".join([normalize_stem(question)] + sorted(t.strip().lower() for t in option_texts))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_mcq_dict(
    item: dict,
    *,
    allowed_source_refs: Iterable[str] | None = None,
    check_answer_leakage: bool = True,
) -> tuple[bool, str | None]:
    """Validate an MCQ dictionary structurally and guard against common defects."""
    q_text = str(item.get("question") or "").strip()
    if len(q_text) < 10:
        return False, "Question stem is too short."

    options = item.get("options") or []
    if len(options) != 4:
        return False, "Exactly four options are required."

    opt_ids: list[str] = []
    opt_texts: list[str] = []
    for o in options:
        oid = str(o.get("id") or "").strip().lower()
        ot = str(o.get("text") or "").strip()
        if not oid or not ot:
            return False, "Options must have non-empty id and text."
        opt_ids.append(oid)
        opt_texts.append(ot)

    if len(set(opt_ids)) != 4:
        return False, "Option IDs must be unique."
    if len({t.lower() for t in opt_texts}) != 4:
        return False, "Option texts must be distinct."

    cid = str(item.get("correct_option_id") or "").strip().lower()
    if cid not in opt_ids:
        return False, "correct_option_id must reference one of the four options."

    explanation = str(item.get("explanation") or "").strip()
    if len(explanation) < 5:
        return False, "Explanation is required."

    if check_answer_leakage:
        lower_q = q_text.lower()
        if "correct answer is" in lower_q or "correct option is" in lower_q:
            return False, "Question stem leaks the answer."

    if allowed_source_refs is not None:
        allowed = set(allowed_source_refs)
        refs = item.get("source_references") or []
        if any(r not in allowed for r in refs):
            return False, "Question references an unverified citation."

    return True, None
