"""Modular Interview Agent following the TalentOrbit BaseAgent contract."""

from ai.agents.base_agent import BaseAgent
from schemas.agent import AgentResult
from services.interview_question_bank_service import filter_interview_bank
from utils.interview_selector import select_interview_questions


class InterviewAgent(BaseAgent):
    """Assembles personalized open-ended mock interviews deterministically."""

    name = "interview_agent"
    timeout_seconds = 25.0

    async def execute(self, context: dict) -> AgentResult:
        interview_type: str = context.get("interview_type", "technical")
        skills: list[str] = context.get("skills") or []
        role_title: str | None = context.get("role_title")
        question_count: int = int(context.get("question_count") or 5)
        difficulty: str = context.get("difficulty") or "mixed"
        seen_ids: set[str] = context.get("seen_ids") or set()
        seed: int = int(context.get("seed") or 42)

        pool = filter_interview_bank(
            interview_type=interview_type,
            skills=skills,
            role_title=role_title,
        )
        selection = select_interview_questions(
            pool,
            interview_type=interview_type,
            requested_count=question_count,
            difficulty=difficulty,
            seen_ids=seen_ids,
            seed=seed,
        )
        warnings: list[str] = []
        if selection["insufficient_inventory"]:
            warnings.append(
                f"Only {selection['available_count']} matching question(s) available for requested {question_count}."
            )
        return AgentResult(
            agent_name=self.name,
            status="completed",
            data=selection,
            warnings=warnings,
        )
