"""Profile Agent: constructs an analysis-ready, non-mutating user ProfileSnapshot."""

from ai.agents.base_agent import BaseAgent
from schemas.agent import AgentResult
from schemas.skill_gap import ProfileSnapshot, SkillRecordInput

_VERIFIED_SOURCES = {"assessment", "interview", "milestone"}


def _is_ambiguous_combined(name: str) -> bool:
    """Detect manually entered strings packing multiple technologies into one entry."""
    cleaned = str(name or "").strip()
    if "," in cleaned or ";" in cleaned:
        parts = [p.strip() for p in cleaned.replace(";", ",").split(",") if p.strip()]
        return len(parts) >= 2
    return False


class ProfileAgent(BaseAgent):
    name = "profile_agent"
    timeout_seconds = 10.0

    async def execute(self, context: dict) -> AgentResult:
        user = context["user"]
        user_skills = context.get("user_skills", [])
        latest_resume_skills = context.get("latest_resume_skills", [])

        missing_fields: list[str] = []
        warnings: list[str] = []
        ambiguous_entries: list[str] = []
        skill_records: list[SkillRecordInput] = []

        if not getattr(user, "degree", None):
            missing_fields.append("degree")
        if not getattr(user, "branch", None):
            missing_fields.append("branch")
        if getattr(user, "cgpa", None) is None:
            missing_fields.append("cgpa")
        if getattr(user, "graduation_year", None) is None:
            missing_fields.append("graduation_year")
        if getattr(user, "experience_years", None) is None:
            missing_fields.append("experience_years")

        recorded_norm_names: set[str] = set()
        for us in user_skills:
            skill_obj = us.skill
            raw_name = skill_obj.name if skill_obj else ""
            norm_name = skill_obj.normalized_name if skill_obj else raw_name.lower()
            is_ambiguous = _is_ambiguous_combined(raw_name)
            if is_ambiguous:
                ambiguous_entries.append(raw_name)
            has_evidence = (us.source in _VERIFIED_SOURCES) or bool(getattr(us, "evidence_records", []))
            recorded_norm_names.add(norm_name.lower())
            skill_records.append(
                SkillRecordInput(
                    user_skill_id=str(us.id),
                    skill_id=str(us.skill_id),
                    name=raw_name,
                    normalized_name=norm_name,
                    category=skill_obj.category if skill_obj else None,
                    proficiency_level=us.proficiency_level,
                    source=us.source or "manual",
                    has_verified_evidence=has_evidence,
                    is_ambiguous_combined=is_ambiguous,
                )
            )

        if ambiguous_entries:
            warnings.append(
                "One or more skill entries contain multiple comma-separated names. "
                "They are preserved as-is and require manual review before receiving individual credit."
            )

        # Surface unsynchronized resume skills strictly as optional review items (never recorded proficiency)
        unsynced: list[str] = []
        for item in latest_resume_skills or []:
            sname = item.get("name") if isinstance(item, dict) else str(item)
            if sname and sname.strip().lower() not in recorded_norm_names:
                unsynced.append(sname.strip())
        unsynced = sorted(set(unsynced))

        total_checks = 6  # degree, branch, cgpa, grad_year, experience, >=1 skill
        done = (5 - len(missing_fields)) + (1 if skill_records else 0)
        completeness = round(100.0 * max(0, done) / total_checks, 1)

        if not skill_records:
            warnings.append(
                "No recorded skills found on your profile yet. Add skills or sync a resume for a fuller analysis."
            )

        snapshot = ProfileSnapshot(
            user_id=str(user.id),
            degree=user.degree,
            branch=user.branch,
            cgpa=user.cgpa,
            graduation_year=user.graduation_year,
            experience_years=user.experience_years,
            career_interests=list(user.career_interests or []),
            target_company_id=str(user.target_company_id) if user.target_company_id else None,
            target_role_id=str(user.target_role_id) if user.target_role_id else None,
            skills=skill_records,
            unsynchronized_resume_skills=unsynced[:25],
            ambiguous_skill_entries=ambiguous_entries,
            missing_profile_fields=missing_fields,
            warnings=warnings,
            completeness_percent=completeness,
        )
        return AgentResult(
            agent_name=self.name,
            status="completed" if not warnings else "partial",
            data=snapshot,
            warnings=warnings,
            evidence_refs=[f"profile:{user.id}"],
            data_freshness="current_session",
        )
