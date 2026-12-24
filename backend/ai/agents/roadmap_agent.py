"""Roadmap Agent coordinating deterministic scheduling + optional Groq enrichment."""

from ai.agents.base_agent import BaseAgent
from ai.llm_engine import LLMError, LLMEngine, llm_engine as default_llm
from ai.prompts.roadmap_generation import (
    ROADMAP_ENRICHMENT_SYSTEM_PROMPT,
    build_roadmap_enrichment_prompt,
)
from core.config import settings
from schemas.agent import AgentResult
from schemas.roadmap import RoadmapEnrichmentLLMOutput
from services.roadmap_scheduling_service import build_deterministic_plan


class RoadmapAgent(BaseAgent):
    name = "roadmap_agent"
    timeout_seconds = 35.0

    def __init__(self, llm: LLMEngine | None = None) -> None:
        self._llm = llm or default_llm

    async def enrich_plan(
        self,
        *,
        role_title: str,
        company_name: str | None,
        duration_weeks: int,
        daily_minutes: int,
        priority_skills: list[str],
        learning_preference: str,
    ) -> tuple[str, str | None, list[str]]:
        """Run one bounded Groq enrichment call; never throws on provider failure."""
        if not settings.has_groq_api_key:
            return "unavailable", None, ["AI enrichment unavailable (GROQ_API_KEY not configured)."]
        prompt = build_roadmap_enrichment_prompt(
            role_title=role_title,
            company_name=company_name,
            duration_weeks=duration_weeks,
            daily_minutes=daily_minutes,
            priority_skills=priority_skills,
            learning_preference=learning_preference,
        )
        try:
            res = await self._llm.generate_structured(
                system_prompt=ROADMAP_ENRICHMENT_SYSTEM_PROMPT,
                user_prompt=prompt,
                response_model=RoadmapEnrichmentLLMOutput,
                schema_name="talentorbit_roadmap_enrichment",
            )
            parsed: RoadmapEnrichmentLLMOutput = res.parsed  # type: ignore[assignment]
            parts = [parsed.summary]
            if parsed.project_idea:
                parts.append(f"Suggested mini-project: {parsed.project_idea}")
            if parsed.motivational_note:
                parts.append(parsed.motivational_note)
            return "completed", "\n\n".join(parts), []
        except LLMError as exc:
            return (
                "failed",
                None,
                [f"AI enrichment skipped ({exc.error_code}); deterministic roadmap preserved."],
            )

    async def execute(self, context: dict) -> AgentResult:
        config = context["config"]
        plan = build_deterministic_plan(
            config=config,
            role_title=context["role_title"],
            company_name=context.get("company_name"),
            skill_evaluations=context["skill_evaluations"],
            catalog_resources=context.get("catalog_resources", []),
        )
        warnings = list(plan.get("warnings") or [])
        ai_status = "disabled"
        ai_summary: str | None = None

        if config.include_ai_enrichment:
            priority_skills = list(
                dict.fromkeys(t["skill_name"] for t in plan.get("tasks", [])[:8])
            )
            ai_status, ai_summary, ai_warnings = await self.enrich_plan(
                role_title=context["role_title"],
                company_name=context.get("company_name"),
                duration_weeks=plan["duration_weeks"],
                daily_minutes=config.daily_minutes,
                priority_skills=priority_skills,
                learning_preference=config.learning_preference,
            )
            warnings.extend(ai_warnings)

        plan["ai_enrichment_status"] = ai_status
        plan["ai_summary"] = ai_summary
        plan["warnings"] = warnings
        return AgentResult(
            agent_name=self.name,
            status="completed" if ai_status in ("disabled", "completed") else "partial",
            data=plan,
            warnings=warnings,
            data_freshness="generated_live",
        )
