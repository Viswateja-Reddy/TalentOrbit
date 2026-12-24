"""Skill Agent: deterministic matching, weighted gap scoring, and priority ranking."""

from ai.agents.base_agent import BaseAgent
from schemas.agent import AgentResult
from schemas.skill_gap import ProfileSnapshot, SkillEvaluationItem, SkillRecordInput
from utils.skill_normalizer import canonicalize_skill
from utils.skill_scoring import (
    build_category_radar,
    classify_priority_group,
    compute_evidence_coverage,
    compute_skill_metrics,
    compute_weighted_alignment,
    rank_priorities,
    summarize_skills,
)


def match_user_skill(
    req_skill_id: str | None,
    req_name: str,
    user_skills: list[SkillRecordInput],
) -> tuple[SkillRecordInput | None, str | None]:
    """Match a single required skill against recorded user skills without double-counting.

    Hierarchy:
    1. Exact skill ID match
    2. Exact canonical display name
    3. Validated alias match via Phase 5.1 skill_normalizer
    """
    req_canon, req_norm, _ = canonicalize_skill(req_name)

    # 1. Exact skill ID
    if req_skill_id:
        for us in user_skills:
            if not us.is_ambiguous_combined and us.skill_id and us.skill_id == req_skill_id:
                return us, "exact_id"

    # 2. Exact canonical name
    for us in user_skills:
        if us.is_ambiguous_combined:
            continue
        if us.name.strip().lower() == req_canon.strip().lower():
            return us, "exact_canonical"

    # 3. Validated alias normalization (strictly separates Java/JS, C/C++/C#, SQL/MySQL, etc.)
    for us in user_skills:
        if us.is_ambiguous_combined:
            continue
        _, us_norm, _ = canonicalize_skill(us.name)
        if us_norm == req_norm:
            return us, "validated_alias"

    return None, None


class SkillAgent(BaseAgent):
    name = "skill_agent"
    timeout_seconds = 10.0

    async def execute(self, context: dict) -> AgentResult:
        profile: ProfileSnapshot = context["profile"]
        requirements: list[dict] = context.get("role_requirements", [])
        company_extra_skills: list[str] = context.get("company_extra_skills", [])

        warnings: list[str] = []
        evaluations: list[SkillEvaluationItem] = []
        matched_user_skill_ids: set[str] = set()
        seen_req_norms: set[str] = set()

        for req in requirements:
            req_name = req["name"]
            req_canon, req_norm, req_cat = canonicalize_skill(
                req_name, fallback_category=req.get("category") or "Other Skills"
            )
            if req_norm in seen_req_norms:
                continue
            seen_req_norms.add(req_norm)

            target = float(req["required_proficiency"])
            weight = float(req["importance_weight"])
            req_type = "required" if req.get("is_mandatory", True) else "recommended"

            matched, method = match_user_skill(
                req.get("skill_id"),
                req_canon,
                profile.skills,
            )

            if matched is None:
                abs_gap, fulf, rel_gap, w_gap = compute_skill_metrics(
                    user_proficiency=None,
                    target_proficiency=target,
                    weight=weight,
                )
                item = SkillEvaluationItem(
                    skill_id=req.get("skill_id"),
                    name=req_canon,
                    category=req_cat,
                    requirement_type=req_type,
                    match_method="unmatched",
                    user_proficiency=None,
                    target_proficiency=target,
                    absolute_gap=abs_gap,
                    relative_gap=rel_gap,
                    fulfillment=fulf,
                    importance_weight=weight,
                    priority_score=w_gap,
                    status="missing",
                    reason=f"No recorded profile skill matched {req_canon}.",
                )
            elif matched.proficiency_level is None:
                item = SkillEvaluationItem(
                    skill_id=req.get("skill_id"),
                    name=req_canon,
                    category=req_cat,
                    requirement_type=req_type,
                    match_method=method,
                    user_proficiency=None,
                    target_proficiency=target,
                    absolute_gap=round(target, 4),
                    relative_gap=1.0,
                    fulfillment=0.0,
                    importance_weight=weight,
                    priority_score=round(weight, 4),
                    status="unrated",
                    source=matched.source,
                    reason="Skill is listed without a confirmed proficiency rating.",
                )
                if matched.user_skill_id:
                    matched_user_skill_ids.add(matched.user_skill_id)
            else:
                u_val = float(matched.proficiency_level)
                abs_gap, fulf, rel_gap, w_gap = compute_skill_metrics(
                    user_proficiency=u_val,
                    target_proficiency=target,
                    weight=weight,
                )
                if u_val >= target:
                    st = "sufficient"
                    reason = f"Meets the target proficiency ({int(round(target * 100))}%)."
                elif u_val == 0.0:
                    st = "recorded_zero"
                    reason = "Explicitly rated at 0% proficiency."
                else:
                    st = "needs_improvement"
                    reason = (
                        f"Current rating ({int(round(u_val * 100))}%) is below target "
                        f"({int(round(target * 100))}%)."
                    )
                item = SkillEvaluationItem(
                    skill_id=req.get("skill_id"),
                    name=req_canon,
                    category=req_cat,
                    requirement_type=req_type,
                    match_method=method,
                    user_proficiency=u_val,
                    target_proficiency=target,
                    absolute_gap=abs_gap,
                    relative_gap=rel_gap,
                    fulfillment=fulf,
                    importance_weight=weight,
                    priority_score=w_gap,
                    status=st,
                    source=matched.source,
                    reason=reason,
                )
                if matched.user_skill_id:
                    matched_user_skill_ids.add(matched.user_skill_id)

            item.priority_group = classify_priority_group(item)
            evaluations.append(item)

        # Surface company-specific requirements without numeric targets as unscored items
        for extra in company_extra_skills:
            c_name, c_norm, c_cat = canonicalize_skill(extra)
            if c_norm in seen_req_norms:
                continue
            seen_req_norms.add(c_norm)
            evaluations.append(
                SkillEvaluationItem(
                    name=c_name,
                    category=c_cat,
                    requirement_type="company_unscored",
                    status="needs_review",
                    priority_group="Needs Review",
                    reason="Mentioned in company source without an official numeric proficiency target.",
                )
            )

        # Additional user skills outside the selected role's requirements (never penalized)
        for us in profile.skills:
            if us.user_skill_id and us.user_skill_id in matched_user_skill_ids:
                continue
            evaluations.append(
                SkillEvaluationItem(
                    skill_id=us.skill_id,
                    name=us.name,
                    category=us.category,
                    requirement_type="additional",
                    user_proficiency=us.proficiency_level,
                    status="needs_review" if us.is_ambiguous_combined else "additional",
                    source=us.source,
                    priority_group="Needs Review" if us.is_ambiguous_combined else "Already Satisfied",
                    reason=(
                        "Combined skill entry preserved for manual review."
                        if us.is_ambiguous_combined
                        else "Additional recorded skill outside this role's scored requirements."
                    ),
                )
            )

        alignment = compute_weighted_alignment(evaluations)
        coverage = compute_evidence_coverage(evaluations)
        req_align = compute_weighted_alignment(
            [e for e in evaluations if e.requirement_type == "required"]
        )
        rec_align = compute_weighted_alignment(
            [e for e in evaluations if e.requirement_type == "recommended"]
        )
        summary = summarize_skills(evaluations)
        priorities = rank_priorities(evaluations)
        radar = build_category_radar(evaluations)

        if alignment is None:
            warnings.append("No scorable role requirements were available for alignment scoring.")
        elif not profile.skills:
            warnings.append(
                "No recorded skills were found; alignment reflects available profile evidence only."
            )

        return AgentResult(
            agent_name=self.name,
            status="completed" if alignment is not None else "partial",
            data={
                "skill_alignment": alignment,
                "evidence_coverage": coverage,
                "required_skill_alignment": req_align,
                "recommended_skill_alignment": rec_align,
                "summary": summary,
                "skills": evaluations,
                "priority_skills": priorities,
                "category_radar": radar,
            },
            warnings=warnings,
            data_freshness="calculated_live",
        )
