"""Optional bounded RAG-based AI question generation service with strict validation."""

import logging
from typing import Optional

from ai.llm_engine import llm_engine
from ai.prompts.assessment_generation import (
    ASSESSMENT_SYSTEM_PROMPT,
    build_generation_user_prompt,
)
from core.config import settings
from schemas.assessment import AIGeneratedBatch
from utils.assessment_validator import compute_question_hash, validate_mcq_dict
from utils.skill_normalizer import canonicalize_skill

logger = logging.getLogger("talentorbit.assessments.ai")


async def generate_ai_questions_optional(
    *,
    skills: list[str],
    topics: list[str],
    difficulty: str,
    count: int,
    reference_context: Optional[list[dict]] = None,
) -> tuple[list[dict], list[str]]:
    """Attempt bounded structured MCQ generation via the centralized LLMEngine.

    Returns ``(validated_questions, warnings)``. Never raises — callers fall back
    gracefully to curated questions whenever AI is disabled, unavailable, or invalid.
    """
    warnings: list[str] = []
    if count <= 0:
        return [], warnings
    if not settings.has_groq_api_key:
        warnings.append("AI generation is not configured; using curated questions instead.")
        return [], warnings

    bounded_count = min(count, 10)
    refs = reference_context or []
    allowed_ref_ids = [str(r.get("source_id")) for r in refs if r.get("source_id")]

    prompt = build_generation_user_prompt(
        skills=skills,
        topics=topics,
        difficulty=difficulty if difficulty in {"easy", "medium", "hard"} else "mixed",
        count=bounded_count,
        reference_context=refs,
    )

    try:
        llm_res = await llm_engine.generate_structured(
            system_prompt=ASSESSMENT_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_model=AIGeneratedBatch,
            schema_name="talentorbit_assessment_batch",
        )
        batch = llm_res.parsed
    except Exception as exc:
        logger.warning("AI question generation failed (%s); falling back to curated bank.", type(exc).__name__)
        warnings.append("AI question generation was unavailable; curated questions were used.")
        return [], warnings

    valid: list[dict] = []
    for idx, q in enumerate(batch.questions):
        q_dict = q.model_dump()
        ok, reason = validate_mcq_dict(
            q_dict,
            allowed_source_refs=allowed_ref_ids,
            check_answer_leakage=True,
        )
        if not ok:
            warnings.append(f"Rejected generated item {idx + 1}: {reason}")
            continue
        _, norm, _ = canonicalize_skill(q_dict["skill"])
        opt_texts = [o["text"] for o in q_dict["options"]]
        valid.append(
            {
                "id": f"ai-{norm.replace(' ', '-')}-{idx + 1}",
                "version": 1,
                "skill": q_dict["skill"],
                "skill_normalized": norm,
                "topic": q_dict["topic"],
                "difficulty": q_dict["difficulty"],
                "category": "ai_generated",
                "question": q_dict["question"],
                "options": q_dict["options"],
                "correct_option_id": q_dict["correct_option_id"],
                "explanation": q_dict["explanation"],
                "source_type": "ai_generated_unreviewed",
                "source_references": q_dict.get("source_references", []),
                "estimated_seconds": 60,
                "content_hash": compute_question_hash(q_dict["question"], opt_texts),
            }
        )

    return valid, warnings
