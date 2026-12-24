"""Recommendation Agent: grounded Groq suggestions with strict citation validation & rule-based fallback."""

from ai.agents.base_agent import BaseAgent
from ai.llm_engine import LLMError, LLMEngine, llm_engine as default_llm
from ai.prompts.skill_recommendations import (
    RECOMMENDATION_SYSTEM_PROMPT,
    build_recommendation_user_prompt,
)
from core.config import settings
from schemas.agent import AgentResult
from schemas.skill_gap import (
    RecommendationLLMOutput,
    SkillEvaluationItem,
    SkillRecommendationItem,
)


def build_rule_based_recommendations(
    priority_skills: list[SkillEvaluationItem],
    strengths: list[SkillEvaluationItem],
    sources: list[dict],
) -> tuple[str, list[SkillRecommendationItem], list[str]]:
    """Deterministic fallback recommendations requiring no external LLM call."""
    recs: list[SkillRecommendationItem] = []

    for st in strengths[:2]:
        recs.append(
            SkillRecommendationItem(
                skill_id=st.skill_id,
                skill_name=st.name,
                recommendation_type="strength",
                explanation=f"{st.name} meets or exceeds the suggested target proficiency for this role.",
                suggested_action="Highlight concrete project work using this skill during interviews.",
                source_ids=[],
            )
        )

    for item in priority_skills[: settings.SKILL_GAP_MAX_RECOMMENDATIONS]:
        rec_type = "missing_skill" if item.status in ("missing", "recorded_zero") else "improvement"
        recs.append(
            SkillRecommendationItem(
                skill_id=item.skill_id,
                skill_name=item.name,
                recommendation_type=rec_type,
                explanation=item.reason or f"{item.name} is a priority skill for this role.",
                suggested_action=(
                    f"Focus on core concepts of {item.name} and build a small hands-on feature "
                    "to raise your confidence and profile evidence."
                ),
                source_ids=[s["source_ref"] for s in sources[:1]] if sources else [],
            )
        )

    if priority_skills:
        top_names = ", ".join(p.name for p in priority_skills[:3])
        summary = (
            f"Rule-based guidance: focus first on {top_names} to close your highest-weight gaps."
        )
        projects = [
            f"Build a small scoped project combining {priority_skills[0].name} with one of your existing strengths."
        ]
    else:
        summary = "Your recorded skills currently align well with the scored requirements for this role."
        projects = ["Strengthen interview storytelling around your existing projects."]

    return summary, recs, projects


class RecommendationAgent(BaseAgent):
    name = "recommendation_agent"
    timeout_seconds = 35.0

    def __init__(self, llm: LLMEngine | None = None) -> None:
        self._llm = llm or default_llm

    async def execute(self, context: dict) -> AgentResult:
        include_ai: bool = bool(context.get("include_ai_recommendations", False))
        role_title: str = context["role_title"]
        company_name: str | None = context.get("company_name")
        alignment: float | None = context.get("skill_alignment")
        evaluations: list[SkillEvaluationItem] = context.get("skills", [])
        priority_skills: list[SkillEvaluationItem] = context.get("priority_skills", [])
        sources: list[dict] = context.get("sources", [])

        strengths = [e for e in evaluations if e.status == "sufficient"]
        missing = [e for e in evaluations if e.status in ("missing", "recorded_zero") and e.requirement_type in ("required", "recommended")]
        underdeveloped = [e for e in evaluations if e.status == "needs_improvement"]

        if not include_ai or not settings.SKILL_GAP_AI_ENABLED or not settings.has_groq_api_key:
            summary, recs, projects = build_rule_based_recommendations(
                priority_skills, strengths, sources
            )
            return AgentResult(
                agent_name=self.name,
                status="skipped" if not include_ai else "partial",
                data={
                    "recommendation_status": "skipped" if not include_ai else "rule_based_fallback",
                    "summary": summary,
                    "recommendations": recs,
                    "project_suggestions": projects,
                },
                warnings=(
                    []
                    if not include_ai
                    else ["AI recommendations unavailable; displaying deterministic rule-based guidance."]
                ),
                data_freshness="rule_based",
            )

        user_prompt = build_recommendation_user_prompt(
            role_title=role_title,
            company_name=company_name,
            alignment_percent=alignment,
            strengths=[s.name for s in strengths],
            missing_skills=[m.name for m in missing],
            underdeveloped_skills=[u.name for u in underdeveloped],
            priority_skills=[p.name for p in priority_skills],
            sources=sources,
        )

        try:
            llm_res = await self._llm.generate_structured(
                system_prompt=RECOMMENDATION_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_model=RecommendationLLMOutput,
                schema_name="talentorbit_skill_recommendations",
            )
            parsed: RecommendationLLMOutput = llm_res.parsed  # type: ignore[assignment]
            valid_refs = {s["source_ref"] for s in sources}
            cleaned_recs: list[SkillRecommendationItem] = []
            for rec in parsed.recommendations[: settings.SKILL_GAP_MAX_RECOMMENDATIONS + 2]:
                # Strip any fabricated or unknown source IDs
                filtered_ids = [rid for rid in rec.source_ids if rid in valid_refs]
                cleaned_recs.append(rec.model_copy(update={"source_ids": filtered_ids}))

            return AgentResult(
                agent_name=self.name,
                status="completed",
                data={
                    "recommendation_status": "completed",
                    "summary": parsed.summary,
                    "recommendations": cleaned_recs,
                    "project_suggestions": parsed.project_suggestions[:3],
                },
                evidence_refs=sorted(valid_refs),
                data_freshness="ai_generated",
            )
        except LLMError as exc:
            summary, recs, projects = build_rule_based_recommendations(
                priority_skills, strengths, sources
            )
            return AgentResult(
                agent_name=self.name,
                status="partial",
                data={
                    "recommendation_status": "rule_based_fallback",
                    "summary": summary,
                    "recommendations": recs,
                    "project_suggestions": projects,
                },
                warnings=[
                    f"AI recommendation generation failed ({exc.error_code}); showing rule-based guidance instead."
                ],
                error_code=exc.error_code,
                data_freshness="rule_based_fallback",
            )
