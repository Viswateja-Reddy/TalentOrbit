"""Multi-agent orchestrator coordinating Profile, Web, Skill, Eligibility, RAG, and Recommendation."""

import asyncio
import logging

from ai.agents.profile_agent import ProfileAgent
from ai.agents.recommendation_agent import RecommendationAgent
from ai.agents.skill_agent import SkillAgent
from ai.agents.web_agent import WebAgent
from schemas.agent import AgentExecutionSummary
from schemas.company_requirements import CompanyRequirementSnapshot
from schemas.skill_gap import ProfileSnapshot
from services.eligibility_service import evaluate_company_eligibility

logger = logging.getLogger("talentorbit.agents.orchestrator")


class SkillGapOrchestrator:
    """Coordinates specialized agents with strict timeouts and graceful degradation."""

    def __init__(
        self,
        *,
        profile_agent: ProfileAgent | None = None,
        web_agent: WebAgent | None = None,
        skill_agent: SkillAgent | None = None,
        recommendation_agent: RecommendationAgent | None = None,
    ) -> None:
        self.profile_agent = profile_agent or ProfileAgent()
        self.web_agent = web_agent or WebAgent()
        self.skill_agent = skill_agent or SkillAgent()
        self.recommendation_agent = recommendation_agent or RecommendationAgent()

    async def run_analysis(
        self,
        *,
        user,
        user_skills: list,
        latest_resume_skills: list,
        role_title: str,
        role_requirements: list[dict],
        company_name: str | None,
        official_url: str | None,
        company_role_row,
        supporting_sources: list[dict],
        include_live_requirements: bool = False,
        include_ai_recommendations: bool = False,
    ) -> dict:
        warnings: list[str] = []
        summaries: list[AgentExecutionSummary] = []

        # Run independent ProfileAgent and WebAgent concurrently (no shared mutable DB session!)
        profile_task = self.profile_agent.run(
            {
                "user": user,
                "user_skills": user_skills,
                "latest_resume_skills": latest_resume_skills,
            }
        )
        web_task = self.web_agent.run(
            {
                "company_name": company_name,
                "role_title": role_title,
                "official_url": official_url,
                "company_role_row": company_role_row,
                "include_live_requirements": include_live_requirements,
            }
        )
        profile_res, web_res = await asyncio.gather(profile_task, web_task)
        summaries.append(profile_res.to_summary())
        summaries.append(web_res.to_summary())
        warnings.extend(profile_res.warnings)
        warnings.extend(web_res.warnings)

        profile: ProfileSnapshot = profile_res.data
        company_req: CompanyRequirementSnapshot | None = web_res.data

        # Deterministic Skill Agent
        skill_res = await self.skill_agent.run(
            {
                "profile": profile,
                "role_requirements": role_requirements,
                "company_extra_skills": (
                    company_req.required_technical_skills if company_req else []
                ),
            }
        )
        summaries.append(skill_res.to_summary())
        warnings.extend(skill_res.warnings)
        skill_data = skill_res.data or {}

        # Deterministic Eligibility Checker
        eligibility = evaluate_company_eligibility(
            profile=profile,
            company_name=company_name,
            role_title=role_title,
            published=company_req,
        )

        # Consolidated Recommendation Agent (rule-based or single Groq call)
        rec_res = await self.recommendation_agent.run(
            {
                "include_ai_recommendations": include_ai_recommendations,
                "role_title": role_title,
                "company_name": company_name,
                "skill_alignment": skill_data.get("skill_alignment"),
                "skills": skill_data.get("skills", []),
                "priority_skills": skill_data.get("priority_skills", []),
                "sources": supporting_sources,
            }
        )
        summaries.append(rec_res.to_summary())
        warnings.extend(rec_res.warnings)
        rec_data = rec_res.data or {}

        overall_status = "completed"
        if any(s.status in ("partial", "failed") for s in summaries):
            overall_status = "partial"

        return {
            "status": overall_status,
            "profile": profile,
            "company_requirements": company_req,
            "eligibility": eligibility,
            "skill_data": skill_data,
            "recommendation_status": rec_data.get("recommendation_status", "skipped"),
            "recommendation_summary": rec_data.get("summary", ""),
            "recommendations": rec_data.get("recommendations", []),
            "project_suggestions": rec_data.get("project_suggestions", []),
            "sources": supporting_sources,
            "agent_summaries": summaries,
            "warnings": warnings,
        }


orchestrator = SkillGapOrchestrator()
