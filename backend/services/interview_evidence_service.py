"""Interview-based technical skill evidence service reusing ``skill_evidence``."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_twin import SkillEvidence
from models.interview import Interview, InterviewResponse
from models.skill import Skill, UserSkill
from utils.interview_timer import utc_now
from utils.skill_normalizer import canonicalize_skill

INTERVIEW_EVIDENCE_VERSION = "interview_evidence_v1"


def classify_interview_confidence(independent_questions: int, session_count: int = 1) -> str:
    """Product-heuristic confidence band for technical interview evidence."""
    if independent_questions <= 0:
        return "no_evidence"
    if independent_questions <= 2:
        return "insufficient"
    if independent_questions <= 5:
        return "preliminary"
    if independent_questions <= 9 or session_count < 2:
        return "moderate"
    return "stronger"


async def record_interview_evidence(
    db: AsyncSession,
    *,
    interview: Interview,
    responses: list[InterviewResponse],
) -> list[dict]:
    """Create non-duplicate SkillEvidence rows for eligible evaluated technical turns.

    Strictly excludes:
    - Behavioral / HR / self-review / skipped / assisted / follow-up / unevaluated turns.
    - Existing ``user_skills.proficiency_level`` (manual/resume self-rating) is NEVER overwritten.
    """
    if interview.status not in {"completed", "expired"}:
        return []

    by_skill: dict[str, list[float]] = {}
    display_name: dict[str, str] = {}

    for r in responses:
        if r.is_follow_up or r.is_skipped or r.is_assisted:
            continue
        if r.rubric_type != "technical":
            continue
        if r.evaluation_status != "evaluated" or r.answer_score is None:
            continue
        for sk_name in (r.skill_names or []):
            if not sk_name:
                continue
            _, norm, _ = canonicalize_skill(sk_name)
            display_name[norm] = sk_name
            by_skill.setdefault(norm, []).append(float(r.answer_score) / 10.0)

    created: list[dict] = []
    now = utc_now()
    for norm, scores in by_skill.items():
        skill = (
            await db.execute(select(Skill).where(Skill.normalized_name == norm))
        ).scalar_one_or_none()
        if skill is None:
            continue

        user_skill = (
            await db.execute(
                select(UserSkill).where(
                    UserSkill.user_id == interview.user_id,
                    UserSkill.skill_id == skill.id,
                )
            )
        ).scalar_one_or_none()
        if user_skill is None:
            user_skill = UserSkill(
                user_id=interview.user_id,
                skill_id=skill.id,
                proficiency_level=0.0,
                source="interview",
                last_assessed_at=now,
            )
            db.add(user_skill)
            await db.flush()
        else:
            user_skill.last_assessed_at = now

        existing = (
            await db.execute(
                select(SkillEvidence.id).where(
                    SkillEvidence.user_skill_id == user_skill.id,
                    SkillEvidence.interview_id == interview.id,
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            continue

        avg_norm = round(sum(scores) / len(scores), 4)
        n_q = len(scores)
        confidence = classify_interview_confidence(n_q, session_count=1)
        weight = round(min(0.6, n_q * 0.12), 4)
        prev = float(user_skill.proficiency_level)
        ev = SkillEvidence(
            user_skill_id=user_skill.id,
            evidence_type="interview",
            previous_proficiency=prev,
            evidence_score=avg_norm,
            updated_proficiency=prev,  # Preserve self-rating untouched
            evidence_weight=weight,
            questions_attempted=n_q,
            total_assigned_questions=n_q,
            correct_answers=None,
            evidence_confidence=confidence,
            evidence_eligible=(n_q >= 3),
            calculation_version=INTERVIEW_EVIDENCE_VERSION,
            interview_id=interview.id,
        )
        db.add(ev)
        created.append(
            {
                "skill_name": display_name[norm],
                "skill_id": str(skill.id),
                "questions_evaluated": n_q,
                "score_pct": round(avg_norm * 100.0, 2),
                "confidence": confidence,
                "eligible": (n_q >= 3),
                "calculation_version": INTERVIEW_EVIDENCE_VERSION,
            }
        )

    return created
