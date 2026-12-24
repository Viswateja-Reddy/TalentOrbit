"""CareerTwinAgent following the TalentOrbit BaseAgent contract (Phase 11).

Deterministic calculations remain the authoritative source of all numbers.
AI (optional, consent-gated) only produces natural-language coaching insights
referencing the already-computed metrics.
"""

import logging
from typing import Optional

from pydantic import BaseModel, Field

from ai.agents.base_agent import BaseAgent
from ai.llm_engine import llm_engine
from core.config import settings
from schemas.agent import AgentResult

logger = logging.getLogger("talentorbit.career_twin.agent")


class TwinAIInsightOutput(BaseModel):
    professional_summary: str = Field(min_length=20, max_length=1200)
    demonstrated_strengths: list[str] = Field(default_factory=list, max_length=6)
    emerging_skills: list[str] = Field(default_factory=list, max_length=6)
    areas_requiring_improvement: list[str] = Field(default_factory=list, max_length=6)
    skills_lacking_evidence: list[str] = Field(default_factory=list, max_length=6)
    recommended_activities: list[str] = Field(default_factory=list, max_length=6)
    seven_day_action_plan: list[str] = Field(default_factory=list, max_length=7)
    limitations: list[str] = Field(default_factory=list, max_length=5)


_SYSTEM_PROMPT = (
    "You are TalentOrbit's Career Twin analyst. Produce concise, constructive, evidence-grounded "
    "career coaching insights STRICTLY from the minimized skill metrics provided. "
    "Do NOT invent scores, employment probabilities, hiring outcomes, or achievements. "
    "Preserve every supplied numerical value accurately."
)


class CareerTwinAgent(BaseAgent):
    """Generates deterministic or consent-gated AI insights for a user's Career Twin."""

    name = "career_twin_agent"
    timeout_seconds = 30.0

    async def execute(self, context: dict) -> AgentResult:
        use_ai: bool = bool(context.get("use_ai"))
        ai_consent: bool = bool(context.get("ai_consent"))
        summary_data: dict = context.get("summary_data") or {}

        deterministic = build_deterministic_insight(summary_data)
        if not use_ai or not ai_consent or not settings.has_groq_api_key:
            return AgentResult(
                agent_name=self.name,
                status="completed",
                data={"source": "deterministic", "model_used": None, "insight": deterministic},
            )

        user_prompt = (
            "Minimized Career Twin metrics (no PII):\n"
            f"Target role: {summary_data.get('target_role') or 'Not selected'}\n"
            f"Total skills: {summary_data.get('total_skills', 0)}, "
            f"Demonstrated: {summary_data.get('demonstrated_skills', 0)}, "
            f"Avg demonstrated: {summary_data.get('avg_demonstrated_score')}\n"
            f"Strongest demonstrated: {summary_data.get('strongest_skills', [])}\n"
            f"Weakest demonstrated: {summary_data.get('weakest_skills', [])}\n"
            f"Unverified self-rated: {summary_data.get('unverified_skills', [])}\n"
            f"Needs revision: {summary_data.get('revision_skills', [])}\n"
            "Return strict JSON matching the schema."
        )
        try:
            res = await llm_engine.generate_structured(
                system_prompt=_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_model=TwinAIInsightOutput,
                schema_name="talentorbit_career_twin_insight",
            )
            return AgentResult(
                agent_name=self.name,
                status="completed",
                data={
                    "source": "groq_llm",
                    "model_used": res.model_used,
                    "insight": res.parsed.model_dump(),
                },
            )
        except Exception as exc:
            logger.warning("CareerTwinAgent AI insight fallback (%s)", type(exc).__name__)
            return AgentResult(
                agent_name=self.name,
                status="completed",
                data={"source": "deterministic", "model_used": None, "insight": deterministic},
                warnings=[f"AI insights unavailable ({type(exc).__name__}); deterministic summary provided."],
            )


def build_deterministic_insight(summary_data: dict) -> dict:
    total = int(summary_data.get("total_skills") or 0)
    demo = int(summary_data.get("demonstrated_skills") or 0)
    avg_demo: Optional[float] = summary_data.get("avg_demonstrated_score")
    role = summary_data.get("target_role") or "your target role"
    strong = summary_data.get("strongest_skills") or []
    weak = summary_data.get("weakest_skills") or []
    unverified = summary_data.get("unverified_skills") or []
    revision = summary_data.get("revision_skills") or []

    if total == 0:
        summary = "Your Career Twin is ready. Add skills, upload a resume, or take a practice assessment to begin tracking demonstrated progress."
    elif demo == 0:
        summary = (
            f"You have {total} recorded skill(s) for {role}, but none have scored evaluation evidence yet. "
            "Complete a practice assessment or evaluated mock interview to establish demonstrated proficiency."
        )
    else:
        summary = (
            f"Across {total} recorded skills ({demo} demonstrated) for {role}, your average demonstrated "
            f"proficiency is {avg_demo:.1f}%. " if avg_demo is not None else ""
        ) + "Use targeted practice tests and mock interviews to strengthen priority gaps."

    plan = []
    if unverified:
        plan.append(f"Day 1: Take a quick assessment to verify {unverified[0]}.")
    if weak:
        plan.append(f"Day 2–3: Study core fundamentals and practice problems for {weak[0]}.")
    if revision:
        plan.append(f"Day 4: Refresh aging knowledge in {revision[0]}.")
    plan.extend([
        "Day 5: Complete an evaluated mock interview on your top priority skill.",
        "Day 6: Review missed concepts and save key questions for revision.",
        "Day 7: Re-sync your Career Twin and compare your updated snapshot.",
    ])

    return {
        "professional_summary": summary,
        "demonstrated_strengths": [f"{s} (demonstrated)" for s in strong[:5]],
        "emerging_skills": [f"{s} (needs more independent evidence)" for s in unverified[:3]],
        "areas_requiring_improvement": weak[:5],
        "skills_lacking_evidence": unverified[:5],
        "recommended_activities": [
            "Complete a practice assessment for your highest-priority unverified skill.",
            "Run an AI-evaluated mock interview targeting your weakest demonstrated skill.",
            "Review active roadmap milestones and log study progress.",
        ],
        "seven_day_action_plan": plan[:7],
        "limitations": [
            "Generated deterministically from existing TalentOrbit records.",
            "Weights are engineering heuristics and do not predict hiring outcomes.",
        ],
    }
