"""'Improve My Answer' revision service (Phase 10.3, Improvement 8).

Strictly preserves the original interview answer, score, evaluation, and
skill evidence. Revised attempts are stored separately.
"""

import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.interview import Interview, InterviewResponse
from models.interview_extensions import InterviewAnswerRevision
from models.user import User
from services.interview_evaluation_service import evaluate_interview_answer


def _serialize_revision(rev: InterviewAnswerRevision) -> dict:
    return {
        "id": str(rev.id),
        "interview_id": str(rev.interview_id),
        "response_id": str(rev.response_id),
        "revision_number": rev.revision_number,
        "revised_answer": rev.revised_answer,
        "evaluation_status": rev.evaluation_status,
        "answer_score": rev.answer_score,
        "delta_score": rev.delta_score,
        "dimension_scores": rev.dimension_scores or {},
        "evaluation": rev.evaluation,
        "newly_covered_concepts": rev.newly_covered_concepts or [],
        "remaining_weaknesses": rev.remaining_weaknesses or [],
        "created_at": rev.created_at.isoformat() if rev.created_at else None,
    }


async def _get_owned_turn(
    db: AsyncSession, *, user_id: uuid.UUID, response_id: uuid.UUID
) -> tuple[Interview, InterviewResponse]:
    row = (
        await db.execute(
            select(Interview, InterviewResponse)
            .join(InterviewResponse, InterviewResponse.interview_id == Interview.id)
            .where(InterviewResponse.id == response_id, Interview.user_id == user_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Interview response not found.")
    return row[0], row[1]


async def create_answer_revision(
    db: AsyncSession,
    *,
    user: User,
    response_id: uuid.UUID,
    revised_answer: str,
    ai_enabled: bool,
    ai_consent: bool,
) -> dict:
    text = (revised_answer or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Improved answer cannot be empty.")
    if ai_enabled and not ai_consent:
        raise HTTPException(status_code=400, detail="Explicit AI consent is required for AI evaluation.")

    iv, turn = await _get_owned_turn(db, user_id=user.id, response_id=response_id)
    if iv.status not in {"completed", "expired"} and iv.feedback_mode == "simulation":
        raise HTTPException(status_code=409, detail="Cannot revise answers while a simulation interview is active.")

    existing = (
        await db.execute(
            select(InterviewAnswerRevision)
            .where(InterviewAnswerRevision.response_id == response_id)
            .order_by(desc(InterviewAnswerRevision.revision_number))
        )
    ).scalars().all()
    next_num = (existing[0].revision_number + 1) if existing else 1

    ref = turn.reference_snapshot or {}
    eval_res = await evaluate_interview_answer(
        question_text=turn.question_text,
        candidate_answer=text,
        rubric_type=turn.rubric_type,
        expected_key_points=ref.get("expected_key_points") or [],
        ai_enabled=ai_enabled,
        ai_consent=ai_consent,
        follow_ups_allowed=False,
    )
    new_score = eval_res["answer_score"]
    delta = (
        round(float(new_score) - float(turn.answer_score), 2)
        if (new_score is not None and turn.answer_score is not None)
        else None
    )
    orig_correct = set(c.lower() for c in ((turn.evaluation or {}).get("correct_concepts") or []))
    new_correct = (eval_res["evaluation"] or {}).get("correct_concepts") or []
    newly_covered = [c for c in new_correct if c.lower() not in orig_correct]
    remaining_weak = (eval_res["evaluation"] or {}).get("missing_concepts") or []

    rev = InterviewAnswerRevision(
        user_id=user.id,
        interview_id=iv.id,
        response_id=turn.id,
        revision_number=next_num,
        revised_answer=text,
        evaluation_status=eval_res["evaluation_status"],
        answer_score=new_score,
        delta_score=delta,
        dimension_scores=(eval_res["evaluation"] or {}).get("dimension_scores") or {},
        evaluation=eval_res["evaluation"],
        newly_covered_concepts=newly_covered,
        remaining_weaknesses=remaining_weak,
    )
    db.add(rev)
    await db.commit()
    await db.refresh(rev)

    return {
        "original": {
            "user_answer": turn.user_answer,
            "answer_score": turn.answer_score,
            "evaluation_status": turn.evaluation_status,
            "dimension_scores": (turn.evaluation or {}).get("dimension_scores") or {},
        },
        "revision": _serialize_revision(rev),
    }


async def list_answer_revisions(
    db: AsyncSession, *, user: User, response_id: uuid.UUID
) -> dict:
    _, turn = await _get_owned_turn(db, user_id=user.id, response_id=response_id)
    rows = (
        await db.execute(
            select(InterviewAnswerRevision)
            .where(InterviewAnswerRevision.response_id == response_id, InterviewAnswerRevision.user_id == user.id)
            .order_by(InterviewAnswerRevision.revision_number)
        )
    ).scalars().all()
    return {
        "response_id": str(turn.id),
        "question_text": turn.question_text,
        "original_answer": turn.user_answer,
        "original_score": turn.answer_score,
        "revisions": [_serialize_revision(r) for r in rows],
    }
