"""Transparent, versioned assessment skill evidence service.

Reuses the existing ``skill_evidence`` table and strictly preserves the user's
original ``manual`` or ``resume`` self-rating in ``user_skills``.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_twin import SkillEvidence
from models.practice_test import PracticeTest, PracticeTestQuestion
from models.skill import Skill, UserSkill
from utils.assessment_timer import utc_now
from utils.skill_normalizer import canonicalize_skill

EVIDENCE_CALCULATION_VERSION = "assessment_evidence_v1"


def classify_confidence(distinct_questions: int, independent_assessments: int = 1) -> str:
    """Product-heuristic confidence band based on independent fresh question count."""
    if distinct_questions <= 0:
        return "no_evidence"
    if distinct_questions < 5:
        return "insufficient"
    if distinct_questions < 10:
        return "preliminary"
    if distinct_questions < 20 or independent_assessments < 2:
        return "moderate"
    return "stronger"


def compute_evidence_weight(distinct_questions: int, diff_dist: dict[str, int]) -> float:
    base = min(0.85, distinct_questions / 20.0)
    total = sum(diff_dist.values()) or 1
    diff_factor = (
        0.7 * diff_dist.get("easy", 0)
        + 1.0 * diff_dist.get("medium", 0)
        + 1.25 * diff_dist.get("hard", 0)
    ) / total
    return round(max(0.05, min(1.0, base * diff_factor)), 4)


async def record_assessment_evidence(
    db: AsyncSession,
    *,
    test: PracticeTest,
    questions: list[PracticeTestQuestion],
) -> list[dict]:
    """Create non-duplicate SkillEvidence rows for eligible finalized assessments.

    Rules:
    - Abandoned, retry_incorrect, or ``counts_for_evidence=False`` attempts create no evidence.
    - Repeated question_bank_id values previously assessed for the same user are excluded
      from fresh independent evidence counts.
    - Unreviewed AI-generated questions are excluded from verified evidence.
    - Existing ``user_skills.proficiency_level`` (self-rating) and ``source`` are NEVER overwritten.
    """
    if (
        not test.counts_for_evidence
        or test.assessment_mode == "retry_incorrect"
        or test.status not in {"submitted", "expired"}
        or not questions
    ):
        return []

    # Collect previously assessed question_bank_ids for this user to suppress repetition inflation
    prior_stmt = (
        select(PracticeTestQuestion.question_bank_id)
        .join(PracticeTest, PracticeTestQuestion.practice_test_id == PracticeTest.id)
        .where(
            PracticeTest.user_id == test.user_id,
            PracticeTest.id != test.id,
            PracticeTest.status.in_(["submitted", "expired"]),
            PracticeTestQuestion.question_bank_id.is_not(None),
        )
    )
    previously_seen = {r[0] for r in (await db.execute(prior_stmt)).all()}

    # Group eligible fresh curated questions by canonical skill name
    grouped: dict[str, dict] = {}
    for q in questions:
        if q.source_type != "talentorbit_curated":
            continue
        if q.question_bank_id and q.question_bank_id in previously_seen:
            continue
        if not q.skill_name:
            continue
        _, norm, _ = canonicalize_skill(q.skill_name)
        bucket = grouped.setdefault(
            norm,
            {
                "skill_name": q.skill_name,
                "assigned": 0,
                "attempted": 0,
                "correct": 0,
                "difficulty_distribution": {"easy": 0, "medium": 0, "hard": 0},
            },
        )
        bucket["assigned"] += 1
        d = (q.difficulty or "medium").lower()
        bucket["difficulty_distribution"][d] = bucket["difficulty_distribution"].get(d, 0) + 1
        if q.selected_option_id and q.answer_status != "cleared":
            bucket["attempted"] += 1
            if q.is_correct:
                bucket["correct"] += 1

    created: list[dict] = []
    now = utc_now()
    for norm, b in grouped.items():
        if b["attempted"] == 0:
            continue

        # Locate catalog Skill
        skill = (
            await db.execute(select(Skill).where(Skill.normalized_name == norm))
        ).scalar_one_or_none()
        if skill is None:
            continue

        # Locate or link UserSkill (do NOT overwrite existing self-rating/source!)
        user_skill = (
            await db.execute(
                select(UserSkill).where(
                    UserSkill.user_id == test.user_id,
                    UserSkill.skill_id == skill.id,
                )
            )
        ).scalar_one_or_none()
        if user_skill is None:
            user_skill = UserSkill(
                user_id=test.user_id,
                skill_id=skill.id,
                proficiency_level=0.0,
                source="assessment",
                last_assessed_at=now,
            )
            db.add(user_skill)
            await db.flush()
        else:
            user_skill.last_assessed_at = now

        # Guard against duplicate evidence rows for the same (user_skill, practice_test)
        existing = (
            await db.execute(
                select(SkillEvidence.id).where(
                    SkillEvidence.user_skill_id == user_skill.id,
                    SkillEvidence.practice_test_id == test.id,
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            continue

        accuracy = round(b["correct"] / b["assigned"], 4)
        confidence = classify_confidence(b["assigned"])
        weight = compute_evidence_weight(b["assigned"], b["difficulty_distribution"])
        eligible = b["assigned"] >= 5

        # Record transparent blended estimate inside SkillEvidence without altering self-rating
        prev = float(user_skill.proficiency_level)
        blended = round(max(0.0, min(1.0, prev * (1.0 - weight * 0.5) + accuracy * (weight * 0.5))), 4) if eligible else prev

        ev = SkillEvidence(
            user_skill_id=user_skill.id,
            evidence_type="assessment",
            previous_proficiency=prev,
            evidence_score=accuracy,
            updated_proficiency=blended,
            evidence_weight=weight,
            questions_attempted=b["attempted"],
            total_assigned_questions=b["assigned"],
            correct_answers=b["correct"],
            difficulty_distribution=b["difficulty_distribution"],
            evidence_confidence=confidence,
            evidence_eligible=eligible,
            calculation_version=EVIDENCE_CALCULATION_VERSION,
            practice_test_id=test.id,
        )
        db.add(ev)
        created.append(
            {
                "skill_name": b["skill_name"],
                "skill_id": str(skill.id),
                "questions_assigned": b["assigned"],
                "questions_attempted": b["attempted"],
                "correct_answers": b["correct"],
                "accuracy_pct": round(accuracy * 100.0, 2),
                "confidence": confidence,
                "eligible": eligible,
                "calculation_version": EVIDENCE_CALCULATION_VERSION,
            }
        )

    return created


async def get_skill_evidence_summary(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    skill_id: uuid.UUID,
) -> dict:
    user_skill = (
        await db.execute(
            select(UserSkill).where(
                UserSkill.user_id == user_id,
                UserSkill.skill_id == skill_id,
            )
        )
    ).scalar_one_or_none()
    if user_skill is None:
        return {"has_evidence": False, "evidence_count": 0, "records": []}

    rows = list(
        (
            await db.execute(
                select(SkillEvidence)
                .where(
                    SkillEvidence.user_skill_id == user_skill.id,
                    SkillEvidence.evidence_type == "assessment",
                )
                .order_by(SkillEvidence.created_at.desc())
            )
        ).scalars().all()
    )
    total_q = sum(r.total_assigned_questions or 0 for r in rows)
    total_c = sum(r.correct_answers or 0 for r in rows)
    distinct_tests = len({r.practice_test_id for r in rows if r.practice_test_id is not None})
    return {
        "has_evidence": bool(rows),
        "self_reported_proficiency": round(float(user_skill.proficiency_level) * 100.0, 2),
        "source": user_skill.source,
        "last_assessed_at": user_skill.last_assessed_at.isoformat() if user_skill.last_assessed_at else None,
        "total_eligible_questions": total_q,
        "overall_assessment_accuracy": round(total_c / total_q * 100.0, 2) if total_q > 0 else None,
        "confidence": classify_confidence(total_q, independent_assessments=distinct_tests),
        "independent_assessments": distinct_tests,
        "evidence_count": len(rows),
        "records": [
            {
                "id": str(r.id),
                "practice_test_id": str(r.practice_test_id) if r.practice_test_id else None,
                "questions_assigned": r.total_assigned_questions,
                "questions_attempted": r.questions_attempted,
                "correct_answers": r.correct_answers,
                "accuracy_pct": round(float(r.evidence_score) * 100.0, 2),
                "confidence": r.evidence_confidence,
                "eligible": r.evidence_eligible,
                "calculation_version": r.calculation_version,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }
