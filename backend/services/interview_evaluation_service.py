"""Rubric-based AI interview answer evaluation (Phase 10.3) with deterministic scoring."""

import logging
from typing import Optional

from ai.llm_engine import llm_engine
from ai.prompts.interview_evaluation import (
    EVALUATION_SYSTEM_PROMPT,
    build_evaluation_user_prompt,
)
from core.config import settings
from schemas.interview import AIEvaluationOutput
from utils.interview_rubrics import (
    RUBRIC_VERSION,
    classify_performance_band,
    compute_percentage_score,
    compute_weighted_rubric_score,
    get_rubric_weights,
    inspect_answer_flags,
    verify_verbatim_evidence,
)

logger = logging.getLogger("talentorbit.interviews.eval")


def build_deterministic_follow_up(
    *,
    rubric_type: str,
    answer_score: Optional[float],
    missing_concepts: list[str],
    interviewer_style: str = "professional",
) -> Optional[str]:
    """Deterministic follow-up fallback when AI follow-up generation is unavailable."""
    prefix = {
        "supportive": "Good effort. To explore this a little further, ",
        "challenging": "Let's dig deeper: ",
        "professional": "Follow-up: ",
    }.get(interviewer_style, "Follow-up: ")
    if missing_concepts:
        return f"{prefix}could you explain how {missing_concepts[0]} fits into your approach?"
    if rubric_type == "behavioral":
        return f"{prefix}what specific action did you personally take, and what measurable result followed?"
    if rubric_type == "project":
        return f"{prefix}what was your individual contribution and what key trade-off did you make?"
    if answer_score is not None and answer_score >= 8.0:
        return f"{prefix}how would your design handle scale, failure modes, or edge cases?"
    if answer_score is not None and answer_score < 5.0:
        return f"{prefix}could you walk through a concrete example step by step?"
    return None


async def evaluate_interview_answer(
    *,
    question_text: str,
    candidate_answer: str,
    rubric_type: str,
    expected_key_points: list[str],
    ai_enabled: bool,
    ai_consent: bool,
    follow_ups_allowed: bool,
    rubric_version: Optional[str] = None,
    interviewer_style: str = "professional",
) -> dict:
    """Evaluate a candidate response and return normalized payload + deterministic score.

    When AI is disabled, unconfigured, or fails, preserves the answer with
    ``evaluation_status='self_review'`` or ``'unavailable'`` and NEVER invents a numeric score.
    """
    active_version = rubric_version or RUBRIC_VERSION
    flags = inspect_answer_flags(candidate_answer)

    if flags["is_empty"]:
        return {
            "evaluation_status": "skipped",
            "answer_score": None,
            "evaluation": {
                "evaluation_status": "skipped",
                "evaluation_source": "deterministic_precheck",
                "rubric_type": rubric_type,
                "rubric_version": active_version,
                "note": "No answer text was submitted.",
                "evaluation_limitations": ["Empty submission cannot be evaluated."],
            },
            "follow_up_text": None,
        }

    if not ai_enabled or not ai_consent:
        return {
            "evaluation_status": "self_review",
            "answer_score": None,
            "evaluation": {
                "evaluation_status": "self_review",
                "evaluation_source": "self_review",
                "rubric_type": rubric_type,
                "rubric_version": active_version,
                "note": "AI evaluation is disabled. Your answer has been saved for self-review.",
                "evaluation_limitations": ["AI evaluation was not enabled by the user."],
            },
            "follow_up_text": None,
        }

    if not settings.has_groq_api_key:
        return {
            "evaluation_status": "unavailable",
            "answer_score": None,
            "evaluation": {
                "evaluation_status": "unavailable",
                "evaluation_source": "provider_unconfigured",
                "rubric_type": rubric_type,
                "rubric_version": active_version,
                "note": "AI evaluation is unavailable. Your answer has been saved for self-review.",
                "evaluation_limitations": ["Groq API key is not configured."],
            },
            "follow_up_text": None,
        }

    prompt = build_evaluation_user_prompt(
        question_text=question_text,
        candidate_answer=candidate_answer,
        rubric_type=rubric_type,
        expected_key_points=expected_key_points,
        follow_ups_allowed=follow_ups_allowed,
        rubric_version=active_version,
        interviewer_style=interviewer_style,
        answer_flags=flags,
    )

    try:
        llm_res = await llm_engine.generate_structured(
            system_prompt=EVALUATION_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_model=AIEvaluationOutput,
            schema_name="talentorbit_interview_evaluation",
        )
        parsed: AIEvaluationOutput = llm_res.parsed
    except Exception as exc:
        logger.warning("Interview answer evaluation failed (%s)", type(exc).__name__)
        return {
            "evaluation_status": "failed",
            "answer_score": None,
            "evaluation": {
                "evaluation_status": "failed",
                "evaluation_source": "provider_error",
                "rubric_type": rubric_type,
                "rubric_version": active_version,
                "note": "AI evaluation failed temporarily. Your answer is saved and can be retried.",
                "evaluation_limitations": [f"Provider error ({type(exc).__name__})."],
            },
            "follow_up_text": (
                build_deterministic_follow_up(
                    rubric_type=rubric_type,
                    answer_score=None,
                    missing_concepts=[],
                    interviewer_style=interviewer_style,
                )
                if follow_ups_allowed
                else None
            ),
        }

    dim_map: dict[str, Optional[float]] = {}
    verified_dims: list[dict] = []
    expected_weights = get_rubric_weights(rubric_type, rubric_version=active_version)
    for d in parsed.dimensions:
        d_dict = d.model_dump()
        # Verify quoted evidence actually appears verbatim in the candidate's response
        d_dict["evidence"] = verify_verbatim_evidence(d_dict.get("evidence"), candidate_answer)
        d_dict["weight"] = expected_weights.get(d.name)
        dim_map[d.name] = float(d.score) if d.score is not None else None
        verified_dims.append(d_dict)

    weighted_score: Optional[float] = (
        compute_weighted_rubric_score(rubric_type, dim_map, rubric_version=active_version)
        if parsed.evaluation_status == "evaluated"
        else None
    )
    pct_score = compute_percentage_score(weighted_score)
    limitations = list(parsed.evaluation_limitations or [])
    if flags["has_injection_attempt"]:
        limitations.append("Potential prompt-injection phrasing detected in answer and ignored during scoring.")
    if flags["is_repetitive"]:
        limitations.append("Answer contained highly repetitive phrasing.")
    if flags["is_idk"]:
        limitations.append("Candidate indicated uncertainty or did not know the answer.")

    follow_up_text = None
    if follow_ups_allowed:
        if parsed.follow_up_recommended and parsed.suggested_follow_up:
            follow_up_text = parsed.suggested_follow_up.strip()
        else:
            follow_up_text = build_deterministic_follow_up(
                rubric_type=rubric_type,
                answer_score=weighted_score,
                missing_concepts=list(parsed.missing_concepts or []),
                interviewer_style=interviewer_style,
            )

    return {
        "evaluation_status": parsed.evaluation_status,
        "answer_score": weighted_score,
        "evaluation": {
            "evaluation_status": parsed.evaluation_status,
            "evaluation_source": "groq_llm",
            "rubric_type": rubric_type,
            "rubric_version": active_version,
            "model_used": llm_res.model_used,
            "overall_score": weighted_score,
            "percentage_score": pct_score,
            "performance_band": classify_performance_band(weighted_score),
            "dimensions": verified_dims,
            "dimension_scores": {k: v for k, v in dim_map.items() if v is not None},
            "correct_concepts": parsed.correct_concepts,
            "incorrect_concepts": parsed.incorrect_concepts,
            "missing_concepts": parsed.missing_concepts,
            "misconceptions": parsed.misconceptions,
            "strengths": parsed.strengths,
            "weaknesses": parsed.weaknesses,
            "improvements": parsed.improvements,
            "sentences_to_improve": parsed.sentences_to_improve,
            "corrected_explanation": parsed.corrected_explanation,
            "suggested_improved_answer": parsed.suggested_improved_answer,
            "practical_example": parsed.practical_example,
            "recommended_topics": parsed.recommended_topics,
            "evaluation_limitations": limitations,
            "answer_flags": flags,
            "confidence": parsed.confidence,
            "follow_up_recommended": parsed.follow_up_recommended,
            "follow_up_reason": parsed.follow_up_reason,
        },
        "follow_up_text": follow_up_text,
    }
