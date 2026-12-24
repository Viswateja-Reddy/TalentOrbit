"""Deterministic, evidence-backed company eligibility evaluator.

Never invents cutoffs or CGPA-to-percentage formulas, and never treats missing
requirements as satisfied.
"""

from schemas.company_requirements import CompanyRequirementSnapshot
from schemas.eligibility import EligibilityCriterionResult, EligibilityEvaluation
from schemas.skill_gap import ProfileSnapshot
from utils.education_matcher import compare_education_field


def evaluate_company_eligibility(
    *,
    profile: ProfileSnapshot,
    company_name: str | None,
    role_title: str | None,
    published: CompanyRequirementSnapshot | None,
) -> EligibilityEvaluation:
    if not company_name:
        return EligibilityEvaluation(status="NOT_APPLICABLE")

    criteria: list[EligibilityCriterionResult] = []
    source_url = published.source_url if published else None
    verified_at = published.retrieved_at if published else None
    scope = f"{company_name} — {role_title or 'General'}"

    if published is None or (
        published.minimum_cgpa is None
        and not published.eligible_branches
        and published.experience_requirement is None
        and published.graduation_year_conditions is None
        and published.backlog_policy is None
    ):
        criteria.append(
            EligibilityCriterionResult(
                criterion_name="Published Academic Criteria",
                user_value=(f"CGPA {profile.cgpa}" if profile.cgpa is not None else "Not provided"),
                published_requirement="Unavailable / varies by drive",
                status="UNKNOWN",
                explanation=(
                    "No verified numeric eligibility criteria are currently published for this "
                    "company and role. Verify on the official careers page."
                ),
                source_url=source_url,
                last_verified_at=verified_at,
                scope=scope,
            )
        )
        return EligibilityEvaluation(
            status="INSUFFICIENT_INFORMATION",
            company_name=company_name,
            role_title=role_title,
            criteria=criteria,
        )

    # 1. Minimum CGPA
    if published.minimum_cgpa is not None:
        if profile.cgpa is None:
            criteria.append(
                EligibilityCriterionResult(
                    criterion_name="Minimum CGPA",
                    user_value="Not provided",
                    published_requirement=f"{published.minimum_cgpa}",
                    status="UNKNOWN",
                    explanation="Add your CGPA in My Profile to evaluate against this requirement.",
                    source_url=source_url,
                    last_verified_at=verified_at,
                    scope=scope,
                )
            )
        elif profile.cgpa >= published.minimum_cgpa:
            criteria.append(
                EligibilityCriterionResult(
                    criterion_name="Minimum CGPA",
                    user_value=f"{profile.cgpa}",
                    published_requirement=f"{published.minimum_cgpa}",
                    status="MET",
                    explanation=f"Your CGPA ({profile.cgpa}) meets the published minimum ({published.minimum_cgpa}).",
                    source_url=source_url,
                    last_verified_at=verified_at,
                    scope=scope,
                )
            )
        else:
            criteria.append(
                EligibilityCriterionResult(
                    criterion_name="Minimum CGPA",
                    user_value=f"{profile.cgpa}",
                    published_requirement=f"{published.minimum_cgpa}",
                    status="NOT_MET",
                    explanation=f"Your CGPA ({profile.cgpa}) is below the published minimum ({published.minimum_cgpa}).",
                    source_url=source_url,
                    last_verified_at=verified_at,
                    scope=scope,
                )
            )

    # 2. Eligible branches (abbreviation-aware using Phase 5.1 education_matcher)
    if published.eligible_branches:
        if not profile.branch:
            criteria.append(
                EligibilityCriterionResult(
                    criterion_name="Academic Branch",
                    user_value="Not provided",
                    published_requirement=", ".join(published.eligible_branches),
                    status="UNKNOWN",
                    explanation="Add your academic branch in My Profile to evaluate eligibility.",
                    source_url=source_url,
                    last_verified_at=verified_at,
                    scope=scope,
                )
            )
        else:
            if any(
                compare_education_field("branch", profile.branch, b) in {"up_to_date", "equivalent"}
                for b in published.eligible_branches
            ):
                criteria.append(
                    EligibilityCriterionResult(
                        criterion_name="Academic Branch",
                        user_value=profile.branch,
                        published_requirement=", ".join(published.eligible_branches),
                        status="MET",
                        explanation="Your branch matches the published eligible branches.",
                        source_url=source_url,
                        last_verified_at=verified_at,
                        scope=scope,
                    )
                )
            else:
                criteria.append(
                    EligibilityCriterionResult(
                        criterion_name="Academic Branch",
                        user_value=profile.branch,
                        published_requirement=", ".join(published.eligible_branches),
                        status="NOT_MET",
                        explanation="Your branch is not listed among the published eligible branches.",
                        source_url=source_url,
                        last_verified_at=verified_at,
                        scope=scope,
                    )
                )

    statuses = {c.status for c in criteria}
    if "NOT_MET" in statuses:
        overall = "DOES_NOT_MEET_PUBLISHED_CRITERIA"
    elif "NEEDS_REVIEW" in statuses:
        overall = "NEEDS_REVIEW"
    elif "UNKNOWN" in statuses or not criteria:
        overall = "INSUFFICIENT_INFORMATION"
    else:
        overall = "MEETS_PUBLISHED_CRITERIA"

    return EligibilityEvaluation(
        status=overall,
        company_name=company_name,
        role_title=role_title,
        criteria=criteria,
    )
