"""Context-aware education abbreviation and numeric equivalence matching."""

import re
from typing import Any, Literal

SyncComparisonStatus = Literal[
    "up_to_date",
    "equivalent",
    "new",
    "different",
    "needs_review",
]

_DEGREE_EQUIVALENCES: dict[str, str] = {
    "btech": "bachelor of technology",
    "b.tech": "bachelor of technology",
    "b tech": "bachelor of technology",
    "bachelor of technology": "bachelor of technology",
    "be": "bachelor of engineering",
    "b.e": "bachelor of engineering",
    "b.e.": "bachelor of engineering",
    "bachelor of engineering": "bachelor of engineering",
    "mtech": "master of technology",
    "m.tech": "master of technology",
    "master of technology": "master of technology",
    "bsc": "bachelor of science",
    "b.sc": "bachelor of science",
    "bachelor of science": "bachelor of science",
    "msc": "master of science",
    "m.sc": "master of science",
    "master of science": "master of science",
}

_BRANCH_EQUIVALENCES: dict[str, str] = {
    "it": "information technology",
    "information technology": "information technology",
    "cse": "computer science and engineering",
    "computer science and engineering": "computer science and engineering",
    "cs": "computer science",
    "computer science": "computer science",
    "ece": "electronics and communication engineering",
    "electronics and communication engineering": "electronics and communication engineering",
    "eee": "electrical and electronics engineering",
    "electrical and electronics engineering": "electrical and electronics engineering",
}

_INSTITUTION_EQUIVALENCES: dict[str, str] = {
    "mlrit": "mlr institute of technology",
    "mlr institute of technology": "mlr institute of technology",
}


def _norm_text(value: Any) -> str:
    text = str(value or "").strip().lower()
    return re.sub(r"\s+", " ", text)


def _norm_compact(value: Any) -> str:
    return re.sub(r"[.\-_, ]+", "", _norm_text(value))


def compare_education_field(
    field: str,
    current_value: Any,
    resume_value: Any,
) -> SyncComparisonStatus:
    """Compare a profile field value against a resume-extracted value safely."""
    if resume_value is None or str(resume_value).strip() == "":
        return "needs_review"

    if current_value is None or str(current_value).strip() == "":
        return "new"

    # Numeric comparison for CGPA and graduation_year
    if field in {"cgpa", "graduation_year"}:
        try:
            cur_num = float(current_value)
            res_num = float(resume_value)
            if abs(cur_num - res_num) < 1e-6:
                return "up_to_date"
            return "different"
        except (ValueError, TypeError):
            return "needs_review"

    cur_norm = _norm_text(current_value)
    res_norm = _norm_text(resume_value)
    if cur_norm == res_norm:
        return "up_to_date"

    mapping = {
        "degree": _DEGREE_EQUIVALENCES,
        "branch": _BRANCH_EQUIVALENCES,
        "college": _INSTITUTION_EQUIVALENCES,
    }.get(field, {})

    cur_canon = mapping.get(cur_norm) or mapping.get(_norm_compact(cur_norm))
    res_canon = mapping.get(res_norm) or mapping.get(_norm_compact(res_norm))
    if cur_canon and res_canon and cur_canon == res_canon:
        return "equivalent"

    # Strictly avoid merging B.E. vs B.Tech or CS vs IT
    return "different"
