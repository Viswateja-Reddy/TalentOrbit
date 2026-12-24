"""Modular Assessment Agent following the TalentOrbit BaseAgent contract."""

from ai.agents.base_agent import BaseAgent
from schemas.agent import AgentResult
from services.assessment_generation_service import generate_ai_questions_optional
from services.assessment_question_bank_service import filter_question_bank
from utils.assessment_selector import select_questions


class AssessmentAgent(BaseAgent):
    """Assembles balanced assessments from curated inventory and optional RAG-backed AI."""

    name = "assessment_agent"
    timeout_seconds = 30.0

    async def execute(self, context: dict) -> AgentResult:
        skills: list[str] = context.get("skills") or []
        topics: list[str] = context.get("topics") or []
        role_title: str | None = context.get("role_title")
        question_count: int = int(context.get("question_count") or 10)
        difficulty: str = context.get("difficulty") or "mixed"
        skill_weights: dict[str, float] | None = context.get("skill_weights")
        seen_ids: set[str] = context.get("seen_ids") or set()
        explicit_ids: set[str] | None = context.get("explicit_question_ids")
        prior_accuracy: float | None = context.get("prior_accuracy")
        self_rating: float | None = context.get("self_rating")
        shuffle_questions: bool = bool(context.get("shuffle_questions", True))
        shuffle_options: bool = bool(context.get("shuffle_options", True))
        seed: int | None = context.get("seed")
        ai_enabled: bool = bool(context.get("ai_generation_enabled", False))
        ai_consent: bool = bool(context.get("ai_consent", False))
        rag_context: list[dict] = context.get("rag_context") or []

        warnings: list[str] = []
        pool = filter_question_bank(
            skills=skills if explicit_ids is None else None,
            topics=topics if explicit_ids is None else None,
            role_title=role_title if explicit_ids is None else None,
            question_ids=explicit_ids,
        )

        # Optional bounded AI generation only with explicit user consent
        generation_source = "curated"
        ai_items: list[dict] = []
        if ai_enabled and ai_consent and explicit_ids is None:
            shortfall = max(0, question_count - len(pool))
            want_ai = shortfall if shortfall > 0 else min(3, question_count)
            ai_items, ai_warnings = await generate_ai_questions_optional(
                skills=skills or ([role_title] if role_title else ["Software Engineering"]),
                topics=topics,
                difficulty=difficulty,
                count=want_ai,
                reference_context=rag_context,
            )
            warnings.extend(ai_warnings)
            if ai_items:
                pool = pool + ai_items
                generation_source = "hybrid" if len(ai_items) < question_count else "ai_generated"
            else:
                generation_source = "curated_fallback"

        selection = select_questions(
            pool,
            requested_count=question_count,
            difficulty=difficulty,
            skill_weights=skill_weights,
            seen_ids=seen_ids,
            prior_accuracy=prior_accuracy,
            self_rating=self_rating,
            shuffle_questions=shuffle_questions,
            shuffle_options=shuffle_options,
            seed=seed,
        )

        if selection["insufficient_inventory"]:
            warnings.append(
                f"Only {selection['available_count']} matching question(s) are available "
                f"for the requested {question_count}."
            )

        return AgentResult(
            agent_name=self.name,
            status="completed",
            data={
                **selection,
                "generation_source": generation_source,
                "ai_generated_count": len(ai_items),
            },
            warnings=warnings,
        )
