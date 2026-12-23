"""AI resume analysis orchestration, hybrid skill extraction, and deterministic validation."""

from datetime import datetime, timezone
import re

from ai.llm_engine import LLMResult, llm_engine
from ai.prompts.resume_analysis import (
    RESUME_ANALYSIS_SYSTEM_PROMPT,
    RESUME_PROMPT_VERSION,
    build_resume_analysis_user_prompt,
)
from core.security import normalize_skill_name
from schemas.resume_analysis import (
    RESUME_SCHEMA_VERSION,
    ResumeAnalysisOutput,
)
from utils.pii_redaction import redact_pii_for_llm
from utils.skill_normalizer import canonicalize_skill

_CERT_IN_ACHIEVEMENTS_RE = re.compile(
    r"\b(?:nptel|certified|certification|certificate)\b", re.IGNORECASE
)
_SCORE_RE = re.compile(r"\(?\s*score\s*[:\-]?\s*([0-9.]+\s*/\s*[0-9.]+|[0-9.]+%?)\s*\)?", re.IGNORECASE)


def _evidence_exists_in_text(evidence: str | None, source_lower: str) -> bool:
    if not evidence or not evidence.strip():
        return False
    return evidence.strip().lower() in source_lower


def _upsert_skill(
    bucket: dict[str, dict],
    *,
    raw_name: str,
    fallback_category: str,
    evidence_type: str,
    evidence_text: str | None,
    source_section: str,
    source_lower: str,
) -> None:
    if not raw_name or not raw_name.strip():
        return
    canon_name, norm_key, category = canonicalize_skill(raw_name, fallback_category)
    if not norm_key:
        return

    verified = (
        _evidence_exists_in_text(evidence_text, source_lower)
        or (raw_name.strip().lower() in source_lower)
        or (canon_name.lower() in source_lower)
    )
    ev_entry = {
        "section": source_section,
        "type": evidence_type,
        "evidence": evidence_text or raw_name.strip(),
    }

    if norm_key not in bucket:
        bucket[norm_key] = {
            "name": canon_name,
            "normalized_name": norm_key,
            "category": category,
            "evidence_type": evidence_type,
            "evidence_text": evidence_text or raw_name.strip(),
            "source_section": source_section,
            "evidence_verified": verified,
            "evidence_sources": [ev_entry],
        }
    else:
        existing = bucket[norm_key]
        existing["evidence_verified"] = existing["evidence_verified"] or verified
        if not any(
            e["section"] == ev_entry["section"] and e["evidence"] == ev_entry["evidence"]
            for e in existing["evidence_sources"]
        ):
            existing["evidence_sources"].append(ev_entry)


def _reclassify_certifications_from_achievements(
    achievements: list[str],
    certifications: list[dict],
) -> tuple[list[str], list[dict]]:
    remaining_achievements: list[str] = []
    updated_certs = list(certifications)
    seen_cert_names = {normalize_skill_name(c.get("name") or "") for c in updated_certs if c.get("name")}

    for item in achievements:
        text = item.strip()
        if not _CERT_IN_ACHIEVEMENTS_RE.search(text):
            remaining_achievements.append(text)
            continue

        issuer = None
        distinction = None
        score = None
        name = text

        score_match = _SCORE_RE.search(text)
        if score_match:
            score = score_match.group(1).strip()
            name = _SCORE_RE.sub("", name).strip(" -–:,")

        if "nptel" in text.lower():
            issuer = "NPTEL"
            if "elite" in text.lower():
                distinction = "Elite"
            name = re.sub(r"(?i)nptel\s*(?:elite\s*)?certification\s*[:\-–]?\s*", "", name).strip()
        elif "servicenow" in text.lower():
            issuer = "ServiceNow"
            name = re.sub(r"(?i)servicenow\s*", "", name).strip()

        norm = normalize_skill_name(name)
        if norm and norm not in seen_cert_names:
            seen_cert_names.add(norm)
            updated_certs.append(
                {
                    "name": name,
                    "issuer": issuer,
                    "issued_date": None,
                    "distinction": distinction,
                    "score": score,
                    "evidence_text": text,
                }
            )

    return remaining_achievements, updated_certs


def post_process_and_validate_analysis(
    output: ResumeAnalysisOutput,
    *,
    original_text: str,
) -> tuple[dict, list[dict]]:
    """Deterministically normalize, merge project/experience skills, verify evidence,
    reclassify formal certifications, and guard grade scales.
    """
    source_lower = original_text.lower()
    warnings = list(output.extraction_warnings)
    tech_bucket: dict[str, dict] = {}

    # 1. Explicitly extracted technical skills
    for skill in output.technical_skills:
        _upsert_skill(
            tech_bucket,
            raw_name=skill.name,
            fallback_category=skill.category,
            evidence_type=skill.evidence_type,
            evidence_text=skill.evidence_text,
            source_section=skill.source_section or "Skills",
            source_lower=source_lower,
        )

    # 2. Hybrid extraction: merge technologies listed in projects (no extra LLM call!)
    for proj in output.projects:
        for tech in proj.technologies:
            _upsert_skill(
                tech_bucket,
                raw_name=tech,
                fallback_category="Other Skills",
                evidence_type="demonstrated",
                evidence_text=proj.title or proj.evidence_text or tech,
                source_section="Projects",
                source_lower=source_lower,
            )

    # 3. Hybrid extraction: merge technologies listed in experience/internships
    for exp in output.experience:
        section = "Internships" if exp.employment_type == "internship" else "Experience"
        for tech in exp.technologies:
            _upsert_skill(
                tech_bucket,
                raw_name=tech,
                fallback_category="Other Skills",
                evidence_type="demonstrated",
                evidence_text=exp.role or exp.organization or tech,
                source_section=section,
                source_lower=source_lower,
            )

    clean_tech = list(tech_bucket.values())
    for sk in clean_tech:
        if not sk["evidence_verified"]:
            warnings.append(f"We found '{sk['name']}' that needs your confirmation.")

    # Deduplicate soft skills
    seen_soft: set[str] = set()
    clean_soft: list[dict] = []
    for skill in output.soft_skills:
        canon_name, norm, _ = canonicalize_skill(skill.name, "Soft Skills")
        if not norm or norm in seen_soft:
            continue
        seen_soft.add(norm)
        verified = _evidence_exists_in_text(skill.evidence_text, source_lower) or (
            skill.name.strip().lower() in source_lower
        )
        clean_soft.append(
            {
                "name": canon_name,
                "normalized_name": norm,
                "evidence_type": skill.evidence_type,
                "evidence_text": skill.evidence_text,
                "source_section": skill.source_section or "Skills",
                "evidence_verified": verified,
            }
        )

    # Validate education entries (never auto-convert percentages to CGPA)
    clean_education: list[dict] = []
    for edu in output.education:
        item = edu.model_dump()
        if item["grade_value"] is not None:
            if item["grade_type"] == "percentage" and (item["grade_value"] < 0 or item["grade_value"] > 100):
                warnings.append("Education percentage fell outside 0–100 and requires review.")
                item["grade_value"] = None
            elif item["grade_type"] == "cgpa" and (item["grade_value"] < 0 or item["grade_value"] > 10):
                warnings.append("Education CGPA fell outside 0–10 and requires review.")
                item["grade_value"] = None
        if (
            item["start_year"] is not None
            and item["end_year"] is not None
            and item["end_year"] < item["start_year"]
        ):
            warnings.append("Education end year preceded start year and was flagged for review.")
        clean_education.append(item)

    # Deduplicate certifications and reclassify any formal certs misplaced in achievements
    seen_certs: set[str] = set()
    base_certs: list[dict] = []
    for cert in output.certifications:
        key = normalize_skill_name(cert.name or "")
        if key and key in seen_certs:
            continue
        if key:
            seen_certs.add(key)
        base_certs.append(cert.model_dump())

    clean_achievements, clean_certs = _reclassify_certifications_from_achievements(
        output.achievements, base_certs
    )

    analysis_dict = {
        "professional_summary": output.professional_summary,
        "technical_skills": clean_tech,
        "soft_skills": clean_soft,
        "education": clean_education,
        "experience": [e.model_dump() for e in output.experience],
        "projects": [p.model_dump() for p in output.projects],
        "certifications": clean_certs,
        "achievements": clean_achievements,
        "languages": output.languages,
        "resume_strengths": output.resume_strengths,
        "improvement_suggestions": [s.model_dump() for s in output.improvement_suggestions],
        "extraction_warnings": warnings,
    }
    return analysis_dict, clean_tech


async def run_resume_llm_analysis(extracted_text: str) -> tuple[dict, list[dict], dict]:
    """Minimize PII, invoke centralized Groq LLM engine, and validate results."""
    redacted_text, redaction_notes = redact_pii_for_llm(extracted_text)
    user_prompt = build_resume_analysis_user_prompt(redacted_text)

    llm_result: LLMResult = await llm_engine.generate_structured(
        system_prompt=RESUME_ANALYSIS_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=ResumeAnalysisOutput,
        schema_name="talentorbit_resume_analysis",
    )

    assert isinstance(llm_result.parsed, ResumeAnalysisOutput)
    analysis_dict, clean_tech = post_process_and_validate_analysis(
        llm_result.parsed,
        original_text=extracted_text,
    )

    metadata = {
        "model_used": llm_result.model_used,
        "used_fallback": llm_result.used_fallback,
        "request_id": llm_result.request_id,
        "attempts": llm_result.attempts,
        "finish_reason": llm_result.finish_reason,
        "prompt_version": RESUME_PROMPT_VERSION,
        "schema_version": RESUME_SCHEMA_VERSION,
        "latency_ms": llm_result.latency_ms,
        "prompt_tokens": llm_result.prompt_tokens,
        "completion_tokens": llm_result.completion_tokens,
        "total_tokens": llm_result.total_tokens,
        "redaction_notes": redaction_notes,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
    }
    return analysis_dict, clean_tech, metadata
