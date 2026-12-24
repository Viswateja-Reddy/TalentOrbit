"""Core Phase 10 AI Mock Interview session orchestration, timing, and reporting service."""

import random
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai.agents.interview_agent import InterviewAgent
from models.career_role import CareerRole, RoleSkillRequirement
from models.company import Company
from models.interview import Interview, InterviewResponse
from models.practice_test import PracticeTest
from models.resume import Resume
from models.roadmap import Roadmap
from models.skill import Skill
from models.skill_gap import SkillGapAnalysis
from models.user import User
from schemas.interview import (
    InterviewConfigRequest,
    InterviewHistoryResponse,
    InterviewPreviewResponse,
    InterviewReportResponse,
    InterviewSessionResponse,
    InterviewSummaryItem,
    InterviewTurnPublic,
    InterviewTurnReview,
    SubmitAnswerResponse,
)
from services.interview_evaluation_service import evaluate_interview_answer
from services.interview_evidence_service import record_interview_evidence
from services.interview_question_bank_service import (
    filter_interview_bank,
    load_interview_bank,
)
from utils.interview_rubrics import RUBRIC_VERSION, rubric_type_for_category
from utils.interview_timer import (
    compute_deadline,
    compute_remaining_seconds,
    is_expired,
    utc_now,
)

_interview_agent = InterviewAgent()


def _to_turn_public(r: InterviewResponse) -> InterviewTurnPublic:
    return InterviewTurnPublic(
        id=r.id,
        question_number=r.question_number,
        question_category=r.question_category,
        rubric_type=r.rubric_type,
        skill_names=list(r.skill_names or []),
        difficulty=r.difficulty,
        question_text=r.question_text,
        generation_source=r.generation_source,
        is_follow_up=r.is_follow_up,
        parent_response_id=r.parent_response_id,
        draft_answer=r.draft_answer,
        user_answer=r.user_answer,
        input_mode=r.input_mode,
        is_skipped=r.is_skipped,
        evaluation_status=r.evaluation_status,
        displayed_at=r.displayed_at,
        submitted_at=r.submitted_at,
    )


def _to_session_response(iv: Interview) -> InterviewSessionResponse:
    now = utc_now()
    turns = sorted(iv.responses, key=lambda x: x.question_number)
    primary = [t for t in turns if not t.is_follow_up]
    primary_done = sum(1 for t in primary if t.user_answer is not None or t.is_skipped)
    # In active simulation mode, hide future unanswered primary questions
    visible_turns = turns
    if iv.status in {"in_progress", "paused"} and iv.feedback_mode == "simulation":
        visible_turns = []
        shown_unanswered_primary = False
        for t in turns:
            if t.is_follow_up:
                visible_turns.append(t)
                continue
            if t.user_answer is not None or t.is_skipped:
                visible_turns.append(t)
            elif not shown_unanswered_primary:
                visible_turns.append(t)
                shown_unanswered_primary = True
    return InterviewSessionResponse(
        id=iv.id,
        title=iv.title or f"{iv.interview_type.title()} Mock Interview",
        interview_type=iv.interview_type,
        status=iv.status,
        difficulty=iv.difficulty,
        experience_level=iv.experience_level,
        interaction_mode=iv.interaction_mode,
        interviewer_style=iv.interviewer_style,
        feedback_mode=iv.feedback_mode,
        target_skills=list(iv.target_skills or []),
        primary_question_count=iv.actual_question_count or len(primary),
        primary_completed_count=primary_done,
        follow_up_count=iv.follow_up_count,
        max_total_follow_ups=iv.max_total_follow_ups,
        is_timed=iv.is_timed,
        duration_seconds=iv.duration_seconds,
        started_at=iv.started_at,
        deadline_at=iv.deadline_at,
        remaining_seconds=compute_remaining_seconds(iv.deadline_at, paused_at=iv.paused_at, now=now) if iv.is_timed else None,
        server_time_utc=now,
        generation_mode=iv.generation_mode,
        ai_enabled=iv.ai_enabled,
        turns=[_to_turn_public(t) for t in visible_turns],
    )


def _to_summary_item(iv: Interview) -> InterviewSummaryItem:
    snap = iv.config_snapshot or {}
    return InterviewSummaryItem(
        id=iv.id,
        title=iv.title or f"{iv.interview_type.title()} Mock Interview",
        interview_type=iv.interview_type,
        status=iv.status,
        difficulty=iv.difficulty,
        experience_level=iv.experience_level,
        interaction_mode=iv.interaction_mode,
        feedback_mode=iv.feedback_mode,
        target_role=snap.get("target_role"),
        target_company=snap.get("target_company"),
        actual_question_count=iv.actual_question_count,
        follow_up_count=iv.follow_up_count,
        overall_score=iv.overall_score,
        evaluation_coverage_pct=iv.evaluation_coverage_pct,
        time_spent_seconds=iv.time_spent_seconds,
        generation_mode=iv.generation_mode,
        started_at=iv.started_at,
        completed_at=iv.completed_at,
        created_at=iv.created_at,
    )


async def _get_owned_interview(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    interview_id: uuid.UUID,
    load_responses: bool = True,
) -> Interview:
    stmt = select(Interview).where(Interview.id == interview_id, Interview.user_id == user_id)
    if load_responses:
        stmt = stmt.options(selectinload(Interview.responses))
    iv = (await db.execute(stmt)).scalar_one_or_none()
    if iv is None:
        raise HTTPException(status_code=404, detail="Interview not found.")
    return iv


async def _resolve_context(db: AsyncSession, *, user: User, cfg: InterviewConfigRequest) -> dict:
    skills = list(dict.fromkeys(s.strip() for s in cfg.skills if s.strip()))
    target_role: Optional[str] = None
    target_company: Optional[str] = None
    ctx_notes: list[str] = []

    if cfg.role_id is not None:
        role = await db.get(CareerRole, cfg.role_id)
        if role is None:
            raise HTTPException(status_code=404, detail="Selected career role not found.")
        target_role = role.title
        ctx_notes.append(f"Target role: {role.title}")
        if not skills:
            reqs = (
                await db.execute(
                    select(Skill.name)
                    .join(RoleSkillRequirement, RoleSkillRequirement.skill_id == Skill.id)
                    .where(RoleSkillRequirement.role_id == role.id)
                )
            ).all()
            skills = [r[0] for r in reqs]

    if cfg.company_id is not None:
        comp = await db.get(Company, cfg.company_id)
        if comp is None:
            raise HTTPException(status_code=404, detail="Selected company not found.")
        target_company = comp.name
        ctx_notes.append(f"Company preparation: {comp.name}")

    if cfg.resume_id is not None:
        res = (
            await db.execute(
                select(Resume).where(Resume.id == cfg.resume_id, Resume.user_id == user.id)
            )
        ).scalar_one_or_none()
        if res is None:
            raise HTTPException(status_code=404, detail="Resume not found.")
        ctx_notes.append("Using approved structured resume context (contact info excluded).")

    if cfg.skill_gap_analysis_id is not None:
        gap = (
            await db.execute(
                select(SkillGapAnalysis).where(
                    SkillGapAnalysis.id == cfg.skill_gap_analysis_id,
                    SkillGapAnalysis.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if gap is None:
            raise HTTPException(status_code=404, detail="Skill gap analysis not found.")
        missing = [m.get("name") for m in (gap.missing_skills or []) if m.get("name")]
        if not skills and missing:
            skills = missing
        ctx_notes.append("Prioritizing weak/missing skills from your skill gap analysis.")

    if cfg.roadmap_id is not None:
        rm = (
            await db.execute(
                select(Roadmap).where(Roadmap.id == cfg.roadmap_id, Roadmap.user_id == user.id)
            )
        ).scalar_one_or_none()
        if rm is None:
            raise HTTPException(status_code=404, detail="Roadmap not found.")
        ctx_notes.append("Aligned to your learning roadmap context.")

    if cfg.source_assessment_id is not None:
        pt = (
            await db.execute(
                select(PracticeTest).where(
                    PracticeTest.id == cfg.source_assessment_id,
                    PracticeTest.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if pt is None:
            raise HTTPException(status_code=404, detail="Assessment not found.")
        weak = [
            s["skill_name"]
            for s in (pt.per_skill_performance or [])
            if float(s.get("score_percentage", 100)) < 70
        ]
        if not skills and weak:
            skills = weak
        ctx_notes.append("Focused on weak concepts from your selected practice assessment.")

    title = (cfg.title or "").strip()
    if not title:
        if target_company and target_role:
            title = f"{target_company} — {target_role} Interview"
        elif target_role:
            title = f"{target_role} Mock Interview"
        else:
            title = f"{cfg.interview_type.replace('_', ' ').title()} Mock Interview"

    return {
        "title": title,
        "skills": skills,
        "target_role": target_role,
        "target_company": target_company,
        "context_summary": ctx_notes,
    }


async def _finalize_interview(
    db: AsyncSession,
    *,
    iv: Interview,
    final_status: str = "completed",
) -> Interview:
    if iv.status in {"completed", "expired"}:
        return iv
    if iv.status == "abandoned":
        raise HTTPException(status_code=409, detail="Abandoned interviews cannot be finalized.")

    now = utc_now()
    responses = list(iv.responses)
    primary = [r for r in responses if not r.is_follow_up]
    evaluated = [r for r in responses if r.evaluation_status == "evaluated" and r.answer_score is not None]
    answered = [r for r in responses if r.user_answer and not r.is_skipped]

    scores = [float(r.answer_score) for r in evaluated]
    overall = round(sum(scores) / len(scores), 2) if scores else None
    coverage = round(len(evaluated) / len(answered) * 100.0, 2) if answered else 0.0

    # Aggregate dimension averages across evaluated responses
    dim_buckets: dict[str, list[float]] = {}
    skill_buckets: dict[str, list[float]] = {}
    for r in evaluated:
        ds = (r.evaluation or {}).get("dimension_scores") or {}
        for k, v in ds.items():
            dim_buckets.setdefault(k, []).append(float(v))
        for sk in (r.skill_names or []):
            skill_buckets.setdefault(sk, []).append(float(r.answer_score))

    dim_avgs = {k: round(sum(v) / len(v), 2) for k, v in dim_buckets.items()}
    skill_scores = [
        {"skill_name": k, "score": round(sum(v) / len(v), 2), "evaluated_turns": len(v)}
        for k, v in sorted(skill_buckets.items())
    ]

    iv.status = final_status
    iv.completed_at = now
    iv.evaluated_count = len(evaluated)
    iv.unevaluated_count = max(0, len(answered) - len(evaluated))
    iv.evaluation_coverage_pct = coverage
    iv.overall_score = overall
    iv.dimension_scores = dim_avgs
    iv.skill_scores = skill_scores
    iv.technical_score = dim_avgs.get("technical_correctness") or dim_avgs.get("technical_understanding")
    iv.communication_score = dim_avgs.get("communication_clarity")
    iv.problem_solving_score = dim_avgs.get("reasoning") or dim_avgs.get("challenges_problem_solving")
    iv.cultural_fit_score = dim_avgs.get("actions_reasoning") or dim_avgs.get("relevance")

    if iv.started_at:
        elapsed = max(0, int((now - iv.started_at.replace(tzinfo=now.tzinfo)).total_seconds()) - (iv.total_paused_seconds or 0))
        iv.time_spent_seconds = min(elapsed, iv.duration_seconds) if (iv.is_timed and iv.duration_seconds) else elapsed

    strengths = []
    improvements = []
    for r in evaluated:
        strengths.extend((r.evaluation or {}).get("strengths") or [])
        improvements.extend((r.evaluation or {}).get("improvements") or [])

    iv.feedback = {
        "summary": (
            f"Completed {len(answered)} answer(s) across {len(primary)} primary question(s)."
            if evaluated
            else "Your answers were saved for self-review. AI evaluation was disabled or unavailable."
        ),
        "strengths": list(dict.fromkeys(strengths))[:5],
        "improvements": list(dict.fromkeys(improvements))[:5],
        "is_partial": bool(answered and len(evaluated) < len(answered)),
    }

    await db.flush()
    evidence = await record_interview_evidence(db, interview=iv, responses=responses)
    snap = dict(iv.config_snapshot or {})
    snap["evidence_summary"] = evidence
    iv.config_snapshot = snap

    await db.commit()
    await db.refresh(iv)
    return iv


async def _check_auto_expire(db: AsyncSession, iv: Interview) -> Interview:
    if iv.status == "in_progress" and iv.is_timed and is_expired(iv.deadline_at, paused_at=iv.paused_at):
        return await _finalize_interview(db, iv=iv, final_status="expired")
    return iv


async def get_options(db: AsyncSession) -> dict:
    roles = list((await db.execute(select(CareerRole).order_by(CareerRole.title))).scalars().all())
    companies = list((await db.execute(select(Company).order_by(Company.name))).scalars().all())
    bank = load_interview_bank()
    skills = sorted({s for q in bank for s in (q.get("skills") or []) if not s.startswith("skill-")})
    return {
        "roles": [{"id": str(r.id), "title": r.title} for r in roles],
        "companies": [{"id": str(c.id), "name": c.name} for c in companies],
        "skills": skills[:120],
        "modes": [
            {"id": "technical", "label": "Technical Interview"},
            {"id": "behavioral", "label": "HR & Behavioral"},
            {"id": "role", "label": "Role-Specific"},
            {"id": "resume", "label": "Resume-Based"},
            {"id": "project", "label": "Project Discussion"},
            {"id": "company", "label": "Company Preparation"},
            {"id": "skill_gap", "label": "Skill Gap Focused"},
            {"id": "roadmap", "label": "Roadmap Practice"},
            {"id": "assessment", "label": "Assessment Follow-up"},
            {"id": "mixed", "label": "Mixed Interview"},
        ],
    }


async def preview_interview(db: AsyncSession, *, user: User, cfg: InterviewConfigRequest) -> InterviewPreviewResponse:
    ctx = await _resolve_context(db, user=user, cfg=cfg)
    pool = filter_interview_bank(
        interview_type=cfg.interview_type,
        skills=ctx["skills"],
        role_title=ctx["target_role"],
    )
    eligible = (
        [q for q in pool if str(q.get("difficulty", "")).lower() == cfg.difficulty]
        if cfg.difficulty in {"easy", "medium", "hard"}
        else pool
    )
    avail = len(eligible)
    planned = min(cfg.question_count, avail)
    insufficient = avail < cfg.question_count
    warnings: list[str] = []
    if insufficient:
        warnings.append(f"Only {avail} matching open-ended question(s) are available for requested {cfg.question_count}.")
    if cfg.interview_type == "company":
        warnings.append("Company preparation uses curated skill-aligned questions, not claimed past company exam items.")

    return InterviewPreviewResponse(
        title=ctx["title"],
        interview_type=cfg.interview_type,
        target_role=ctx["target_role"],
        target_company=ctx["target_company"],
        selected_skills=ctx["skills"],
        difficulty=cfg.difficulty,
        experience_level=cfg.experience_level,
        interaction_mode=cfg.interaction_mode,
        feedback_mode=cfg.feedback_mode,
        requested_question_count=cfg.question_count,
        available_question_count=avail,
        planned_question_count=planned,
        max_total_follow_ups=(planned * cfg.max_follow_ups_per_question) if cfg.follow_ups_enabled else 0,
        is_timed=cfg.is_timed,
        duration_minutes=cfg.duration_minutes if cfg.is_timed else None,
        ai_enabled=cfg.ai_enabled and cfg.ai_consent,
        can_start=(planned > 0) and (not insufficient or cfg.allow_partial_count),
        insufficient_inventory=insufficient,
        warnings=warnings,
        context_summary=ctx["context_summary"],
        instructions=[
            "Answer each open-ended question clearly in text or using optional browser voice input.",
            "Voice transcripts are never auto-submitted — review and edit before submitting.",
            "AI evaluation requires explicit consent; when disabled, answers are saved for self-review.",
            "Reference answers remain hidden during active simulation interviews.",
        ],
    )


async def generate_interview(db: AsyncSession, *, user: User, cfg: InterviewConfigRequest) -> InterviewSessionResponse:
    ctx = await _resolve_context(db, user=user, cfg=cfg)
    seed = random.SystemRandom().randint(1, 2_000_000_000)

    seen_stmt = (
        select(InterviewResponse.question_bank_id)
        .join(Interview, InterviewResponse.interview_id == Interview.id)
        .where(Interview.user_id == user.id, InterviewResponse.question_bank_id.is_not(None))
    )
    seen_ids = {r[0] for r in (await db.execute(seen_stmt)).all()}

    agent_res = await _interview_agent.run(
        {
            "interview_type": cfg.interview_type,
            "skills": ctx["skills"],
            "role_title": ctx["target_role"],
            "question_count": cfg.question_count,
            "difficulty": cfg.difficulty,
            "seen_ids": seen_ids,
            "seed": seed,
        }
    )
    selected = (agent_res.data or {}).get("selected") or []
    if not selected:
        raise HTTPException(status_code=422, detail="No matching interview questions available.")
    if len(selected) < cfg.question_count and not cfg.allow_partial_count:
        raise HTTPException(
            status_code=409,
            detail=f"Requested {cfg.question_count} questions, but only {len(selected)} match.",
        )

    duration_sec = (cfg.duration_minutes or 20) * 60 if cfg.is_timed else None
    max_follow = (len(selected) * cfg.max_follow_ups_per_question) if cfg.follow_ups_enabled else 0
    iv = Interview(
        user_id=user.id,
        company_id=cfg.company_id,
        role_id=cfg.role_id,
        resume_id=cfg.resume_id,
        skill_gap_analysis_id=cfg.skill_gap_analysis_id,
        roadmap_id=cfg.roadmap_id,
        source_assessment_id=cfg.source_assessment_id,
        title=ctx["title"],
        interview_type=cfg.interview_type,
        difficulty=cfg.difficulty,
        experience_level=cfg.experience_level,
        interaction_mode=cfg.interaction_mode,
        interviewer_style=cfg.interviewer_style,
        feedback_mode=cfg.feedback_mode,
        target_skills=ctx["skills"],
        selected_topics=cfg.topics,
        requested_question_count=cfg.question_count,
        actual_question_count=len(selected),
        follow_up_count=0,
        max_follow_ups_per_question=cfg.max_follow_ups_per_question if cfg.follow_ups_enabled else 0,
        max_total_follow_ups=max_follow,
        is_timed=cfg.is_timed,
        duration_seconds=duration_sec,
        generation_mode="curated",
        ai_enabled=cfg.ai_enabled and cfg.ai_consent,
        ai_consent=cfg.ai_consent,
        rubric_version=RUBRIC_VERSION,
        status="ready",
        config_snapshot={
            "target_role": ctx["target_role"],
            "target_company": ctx["target_company"],
            "context_summary": ctx["context_summary"],
            "project_description": cfg.project_description,
        },
    )
    db.add(iv)
    await db.flush()

    for idx, q in enumerate(selected, start=1):
        cat = q.get("norm_category") or "technical"
        db.add(
            InterviewResponse(
                interview_id=iv.id,
                question_number=idx,
                question_bank_id=q["question_id"],
                question_category=cat,
                rubric_type=rubric_type_for_category(cat),
                skill_names=[s for s in (q.get("skills") or []) if not s.startswith("skill-")],
                difficulty=str(q.get("difficulty") or "medium"),
                question_text=q["question"],
                generation_source="curated",
                reference_snapshot={
                    "reference_answer": q.get("reference_answer", ""),
                    "expected_key_points": q.get("expected_key_points") or [],
                    "common_misconceptions": q.get("common_misconceptions") or [],
                    "follow_ups": q.get("follow_ups") or [],
                },
            )
        )

    await db.commit()
    reloaded = await _get_owned_interview(db, user_id=user.id, interview_id=iv.id)
    return _to_session_response(reloaded)


async def start_interview(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> InterviewSessionResponse:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    iv = await _check_auto_expire(db, iv)
    if iv.status in {"completed", "expired", "abandoned"}:
        raise HTTPException(status_code=409, detail=f"Interview is already {iv.status}.")
    if iv.status in {"ready", "draft"}:
        now = utc_now()
        iv.status = "in_progress"
        iv.started_at = now
        if iv.is_timed and iv.duration_seconds:
            iv.deadline_at = compute_deadline(now, iv.duration_seconds)
        first = min(iv.responses, key=lambda r: r.question_number, default=None)
        if first and first.displayed_at is None:
            first.displayed_at = now
        await db.commit()
        await db.refresh(iv)
    return _to_session_response(iv)


async def get_session(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> InterviewSessionResponse:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    iv = await _check_auto_expire(db, iv)
    return _to_session_response(iv)


async def save_draft(
    db: AsyncSession,
    *,
    user: User,
    interview_id: uuid.UUID,
    turn_id: uuid.UUID,
    draft_answer: str,
    input_mode: str = "text",
) -> dict:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    iv = await _check_auto_expire(db, iv)
    if iv.status not in {"in_progress", "ready", "paused"}:
        raise HTTPException(status_code=409, detail=f"Cannot save draft on a {iv.status} interview.")
    turn = next((r for r in iv.responses if r.id == turn_id), None)
    if turn is None:
        raise HTTPException(status_code=404, detail="Interview turn not found.")
    if turn.user_answer is not None:
        raise HTTPException(status_code=409, detail="Submitted responses are immutable.")
    turn.draft_answer = draft_answer
    turn.input_mode = input_mode
    await db.commit()
    return {"turn_id": str(turn.id), "saved": True}


async def submit_answer(
    db: AsyncSession,
    *,
    user: User,
    interview_id: uuid.UUID,
    turn_id: uuid.UUID,
    answer_text: str,
    input_mode: str = "text",
) -> SubmitAnswerResponse:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    iv = await _check_auto_expire(db, iv)
    if iv.status == "expired":
        raise HTTPException(status_code=409, detail="Interview time expired and was finalized.")
    if iv.status in {"completed", "abandoned"}:
        raise HTTPException(status_code=409, detail=f"Cannot answer a {iv.status} interview.")
    if iv.status == "ready":
        now = utc_now()
        iv.status = "in_progress"
        iv.started_at = now
        if iv.is_timed and iv.duration_seconds:
            iv.deadline_at = compute_deadline(now, iv.duration_seconds)

    turn = next((r for r in iv.responses if r.id == turn_id), None)
    if turn is None:
        raise HTTPException(status_code=404, detail="Interview turn not found.")
    if turn.user_answer is not None:
        raise HTTPException(status_code=409, detail="Answer already submitted for this question.")

    now = utc_now()
    turn.user_answer = answer_text.strip()
    turn.draft_answer = None
    turn.input_mode = input_mode
    turn.is_skipped = False
    turn.submitted_at = now

    ref = turn.reference_snapshot or {}
    existing_follow_ups = [r for r in iv.responses if r.parent_response_id == turn.id]
    can_follow_up = (
        not turn.is_follow_up
        and iv.max_follow_ups_per_question > len(existing_follow_ups)
        and iv.follow_up_count < iv.max_total_follow_ups
    )

    eval_res = await evaluate_interview_answer(
        question_text=turn.question_text,
        candidate_answer=turn.user_answer,
        rubric_type=turn.rubric_type,
        expected_key_points=ref.get("expected_key_points") or [],
        ai_enabled=iv.ai_enabled,
        ai_consent=iv.ai_consent,
        follow_ups_allowed=can_follow_up,
    )
    turn.evaluation_status = eval_res["evaluation_status"]
    turn.answer_score = eval_res["answer_score"]
    turn.evaluation = eval_res["evaluation"]

    follow_up_turn: Optional[InterviewResponse] = None
    if eval_res.get("follow_up_text") and can_follow_up:
        next_num = max(r.question_number for r in iv.responses) + 1
        follow_up_turn = InterviewResponse(
            interview_id=iv.id,
            question_number=next_num,
            question_category=turn.question_category,
            rubric_type=turn.rubric_type,
            skill_names=list(turn.skill_names or []),
            difficulty=turn.difficulty,
            question_text=eval_res["follow_up_text"],
            generation_source="ai_followup",
            is_follow_up=True,
            parent_response_id=turn.id,
            displayed_at=now,
            reference_snapshot={"expected_key_points": ref.get("expected_key_points") or []},
        )
        db.add(follow_up_turn)
        iv.follow_up_count += 1

    await db.commit()
    await db.refresh(turn)
    if follow_up_turn is not None:
        await db.refresh(follow_up_turn)

    practice_fb = eval_res["evaluation"] if iv.feedback_mode == "practice" else None
    return SubmitAnswerResponse(
        turn=_to_turn_public(turn),
        evaluation_status=turn.evaluation_status,
        answer_score=turn.answer_score if iv.feedback_mode == "practice" else None,
        follow_up_created=follow_up_turn is not None,
        follow_up_turn=_to_turn_public(follow_up_turn) if follow_up_turn is not None else None,
        practice_feedback=practice_fb,
        session_status=iv.status,
    )


async def skip_turn(db: AsyncSession, *, user: User, interview_id: uuid.UUID, turn_id: uuid.UUID) -> dict:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    if iv.status not in {"in_progress", "ready"}:
        raise HTTPException(status_code=409, detail=f"Cannot skip turn on a {iv.status} interview.")
    turn = next((r for r in iv.responses if r.id == turn_id), None)
    if turn is None:
        raise HTTPException(status_code=404, detail="Interview turn not found.")
    turn.is_skipped = True
    turn.evaluation_status = "skipped"
    turn.submitted_at = utc_now()
    await db.commit()
    return {"turn_id": str(turn.id), "is_skipped": True}


async def pause_interview(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> InterviewSessionResponse:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    if iv.feedback_mode == "simulation":
        raise HTTPException(status_code=409, detail="Simulation mode does not allow pausing the timer.")
    if iv.status == "in_progress":
        iv.status = "paused"
        iv.paused_at = utc_now()
        await db.commit()
        await db.refresh(iv)
    return _to_session_response(iv)


async def resume_interview(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> InterviewSessionResponse:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    if iv.status == "paused" and iv.paused_at is not None:
        now = utc_now()
        paused_sec = max(0, int((now - iv.paused_at.replace(tzinfo=now.tzinfo)).total_seconds()))
        iv.total_paused_seconds = (iv.total_paused_seconds or 0) + paused_sec
        if iv.deadline_at is not None:
            from datetime import timedelta
            iv.deadline_at = iv.deadline_at + timedelta(seconds=paused_sec)
        iv.paused_at = None
        iv.status = "in_progress"
        await db.commit()
        await db.refresh(iv)
    return _to_session_response(iv)


async def finish_interview(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> InterviewReportResponse:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    if iv.status == "in_progress" and iv.is_timed and is_expired(iv.deadline_at, paused_at=iv.paused_at):
        iv = await _finalize_interview(db, iv=iv, final_status="expired")
    else:
        iv = await _finalize_interview(db, iv=iv, final_status="completed")
    return await get_report(db, user=user, interview_id=iv.id)


async def abandon_interview(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> dict:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id, load_responses=False)
    if iv.status in {"completed", "expired"}:
        raise HTTPException(status_code=409, detail="Completed interviews cannot be abandoned.")
    iv.status = "abandoned"
    await db.commit()
    return {"id": str(iv.id), "status": "abandoned"}


async def get_report(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> InterviewReportResponse:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    iv = await _check_auto_expire(db, iv)
    if iv.status not in {"completed", "expired"}:
        raise HTTPException(status_code=409, detail="Report is available only after completing the interview.")
    snap = iv.config_snapshot or {}
    turns_review = [
        InterviewTurnReview(
            id=r.id,
            question_number=r.question_number,
            question_category=r.question_category,
            rubric_type=r.rubric_type,
            skill_names=list(r.skill_names or []),
            difficulty=r.difficulty,
            question_text=r.question_text,
            user_answer=r.user_answer,
            is_skipped=r.is_skipped,
            is_follow_up=r.is_follow_up,
            parent_response_id=r.parent_response_id,
            evaluation_status=r.evaluation_status,
            answer_score=r.answer_score,
            evaluation=r.evaluation,
            reference_answer=(r.reference_snapshot or {}).get("reference_answer"),
            expected_key_points=(r.reference_snapshot or {}).get("expected_key_points") or [],
        )
        for r in sorted(iv.responses, key=lambda x: x.question_number)
    ]
    recs = (iv.feedback or {}).get("improvements") or [
        "Review reference concepts for each question and retry with targeted skill practice."
    ]
    return InterviewReportResponse(
        **_to_summary_item(iv).model_dump(),
        technical_score=iv.technical_score,
        communication_score=iv.communication_score,
        problem_solving_score=iv.problem_solving_score,
        cultural_fit_score=iv.cultural_fit_score,
        dimension_scores=dict(iv.dimension_scores or {}),
        skill_scores=list(iv.skill_scores or []),
        evaluated_count=iv.evaluated_count,
        unevaluated_count=iv.unevaluated_count,
        is_partial_report=bool((iv.feedback or {}).get("is_partial", False)),
        rubric_version=iv.rubric_version,
        feedback=dict(iv.feedback or {}),
        turns=turns_review,
        recommendations=recs,
        evidence_summary=list(snap.get("evidence_summary") or []),
    )


async def get_overview(db: AsyncSession, *, user_id: uuid.UUID) -> dict:
    rows = list(
        (await db.execute(select(Interview).where(Interview.user_id == user_id).order_by(desc(Interview.created_at)))).scalars().all()
    )
    completed = [r for r in rows if r.status in {"completed", "expired"}]
    active = [r for r in rows if r.status in {"ready", "in_progress", "paused"}]
    evaluated_scores = [r.overall_score for r in completed if r.overall_score is not None]
    return {
        "completed_count": len(completed),
        "average_score": round(sum(evaluated_scores) / len(evaluated_scores), 2) if evaluated_scores else None,
        "best_score": round(max(evaluated_scores), 2) if evaluated_scores else None,
        "total_practice_seconds": sum(r.time_spent_seconds or 0 for r in completed),
        "active": [_to_summary_item(r).model_dump() for r in active[:5]],
        "recent": [_to_summary_item(r).model_dump() for r in completed[:5]],
    }


async def get_history(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    page: int = 1,
    page_size: int = 10,
    search: Optional[str] = None,
    interview_type: Optional[str] = None,
    difficulty: Optional[str] = None,
    status_filter: Optional[str] = None,
) -> InterviewHistoryResponse:
    stmt = select(Interview).where(Interview.user_id == user_id).order_by(desc(Interview.created_at))
    if interview_type:
        stmt = stmt.where(Interview.interview_type == interview_type)
    if difficulty:
        stmt = stmt.where(Interview.difficulty == difficulty)
    if status_filter:
        stmt = stmt.where(Interview.status == status_filter)
    rows = list((await db.execute(stmt)).scalars().all())
    if search:
        s_lc = search.strip().lower()
        rows = [r for r in rows if s_lc in (r.title or "").lower()]
    total = len(rows)
    start = (page - 1) * page_size
    return InterviewHistoryResponse(
        items=[_to_summary_item(r) for r in rows[start : start + page_size]],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(start + page_size) < total,
    )


async def get_analytics(db: AsyncSession, *, user_id: uuid.UUID) -> dict:
    completed = list(
        (
            await db.execute(
                select(Interview)
                .where(Interview.user_id == user_id, Interview.status.in_(["completed", "expired"]))
                .order_by(Interview.completed_at.asc())
            )
        ).scalars().all()
    )
    if not completed:
        return {
            "has_data": False,
            "completed_count": 0,
            "average_score": None,
            "best_score": None,
            "total_practice_seconds": 0,
            "trend": [],
            "skill_breakdown": [],
        }
    scores = [r.overall_score for r in completed if r.overall_score is not None]
    skill_agg: dict[str, list[float]] = {}
    for r in completed:
        for sk in (r.skill_scores or []):
            skill_agg.setdefault(sk["skill_name"], []).append(float(sk["score"]))
    return {
        "has_data": True,
        "completed_count": len(completed),
        "average_score": round(sum(scores) / len(scores), 2) if scores else None,
        "best_score": round(max(scores), 2) if scores else None,
        "total_practice_seconds": sum(r.time_spent_seconds or 0 for r in completed),
        "trend": [
            {
                "id": str(r.id),
                "title": r.title or r.interview_type,
                "date": (r.completed_at or r.created_at).isoformat(),
                "score": r.overall_score,
                "interview_type": r.interview_type,
            }
            for r in completed
        ],
        "skill_breakdown": [
            {"skill_name": k, "score": round(sum(v) / len(v), 2)}
            for k, v in sorted(skill_agg.items())
        ],
    }


async def get_availability(
    db: AsyncSession,
    *,
    user: User,
    cfg: InterviewConfigRequest,
) -> dict:
    """Return safe real-time matching interview inventory counts without private rubrics."""
    ctx = await _resolve_context(db, user=user, cfg=cfg)
    pool = filter_interview_bank(
        interview_type=cfg.interview_type,
        skills=ctx["skills"],
        role_title=ctx["target_role"],
    )
    seen_stmt = (
        select(InterviewResponse.question_bank_id)
        .join(Interview, InterviewResponse.interview_id == Interview.id)
        .where(Interview.user_id == user.id, InterviewResponse.question_bank_id.is_not(None))
    )
    seen_ids = {r[0] for r in (await db.execute(seen_stmt)).all()}
    by_diff = {"easy": 0, "medium": 0, "hard": 0}
    unseen = 0
    for q in pool:
        d = str(q.get("difficulty") or "medium").lower()
        by_diff[d] = by_diff.get(d, 0) + 1
        if q.get("question_id") not in seen_ids:
            unseen += 1
    max_supported = by_diff.get(cfg.difficulty, 0) if cfg.difficulty in {"easy", "medium", "hard"} else len(pool)
    return {
        "total_matching": len(pool),
        "available_easy": by_diff["easy"],
        "available_medium": by_diff["medium"],
        "available_hard": by_diff["hard"],
        "available_unseen": unseen,
        "max_supported_count": max_supported,
        "requested_count": cfg.question_count,
        "insufficient_inventory": max_supported < cfg.question_count,
    }


async def get_context_resumes(db: AsyncSession, *, user: User) -> dict:
    """Return authenticated user's resumes with safe sanitized project/skill summaries."""
    rows = list(
        (
            await db.execute(
                select(Resume)
                .where(Resume.user_id == user.id)
                .order_by(desc(Resume.uploaded_at))
            )
        ).scalars().all()
    )
    items = []
    for r in rows:
        analysis = r.analysis_result if isinstance(r.analysis_result, dict) else {}
        raw_skills = analysis.get("skills") or r.extracted_skills or []
        skills = [s.get("name") if isinstance(s, dict) else str(s) for s in raw_skills if s]
        projects = []
        for idx, p in enumerate(analysis.get("projects") or []):
            if isinstance(p, dict):
                projects.append({
                    "id": f"proj-{idx}",
                    "name": p.get("name") or p.get("title") or f"Project {idx + 1}",
                    "description": str(p.get("description") or "")[:300],
                    "technologies": list(p.get("technologies") or []),
                })
        experiences = []
        for idx, e in enumerate(analysis.get("experience") or []):
            if isinstance(e, dict):
                experiences.append({
                    "id": f"exp-{idx}",
                    "role": e.get("role") or e.get("title") or "",
                    "company": e.get("company") or "",
                    "summary": str(e.get("summary") or e.get("description") or "")[:240],
                })
        is_analyzed = bool(analysis and (skills or projects or experiences))
        items.append({
            "id": str(r.id),
            "file_name": r.original_filename,
            "file_type": r.file_type,
            "uploaded_at": r.uploaded_at.isoformat() if r.uploaded_at else None,
            "status": "analyzed" if is_analyzed else ("extracted" if r.extracted_text else "uploaded"),
            "is_analyzed": is_analyzed,
            "skill_count": len(skills),
            "project_count": len(projects),
            "experience_count": len(experiences),
            "skills": skills[:30],
            "projects": projects,
            "experiences": experiences,
        })
    return {"resumes": items}


async def get_context_assessments(db: AsyncSession, *, user: User) -> dict:
    """Return authenticated user's completed practice tests with weak skills/topics."""
    rows = list(
        (
            await db.execute(
                select(PracticeTest)
                .where(
                    PracticeTest.user_id == user.id,
                    PracticeTest.status.in_(["submitted", "expired"]),
                )
                .order_by(desc(PracticeTest.submitted_at))
            )
        ).scalars().all()
    )
    items = []
    for pt in rows:
        weak_skills = [
            {"skill_name": s.get("skill_name"), "score_percentage": s.get("score_percentage")}
            for s in (pt.per_skill_performance or [])
            if float(s.get("score_percentage", 100)) < 75.0 and s.get("skill_name")
        ]
        weak_topics = [
            {"topic": t.get("topic"), "skill_name": t.get("skill_name"), "score_percentage": t.get("score_percentage")}
            for t in (pt.per_topic_performance or [])
            if float(t.get("score_percentage", 100)) < 75.0 and t.get("topic")
        ]
        items.append({
            "id": str(pt.id),
            "title": pt.title or pt.topic,
            "assessment_mode": pt.assessment_mode,
            "difficulty": pt.difficulty,
            "selected_skills": list(pt.selected_skills or []),
            "total_questions": pt.total_questions,
            "correct_answers": pt.correct_answers or 0,
            "incorrect_answers": pt.incorrect_answers or 0,
            "unanswered_questions": pt.unanswered_questions or 0,
            "score": pt.score,
            "submitted_at": pt.submitted_at.isoformat() if pt.submitted_at else None,
            "weak_skills": weak_skills,
            "weak_topics": weak_topics,
        })
    return {"assessments": items}


async def retry_pending_evaluations(
    db: AsyncSession,
    *,
    user: User,
    interview_id: uuid.UUID,
) -> dict:
    """Retry only eligible pending/unavailable evaluations and recompute report aggregates."""
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    if not iv.ai_enabled or not iv.ai_consent:
        return {"retried": 0, "updated": 0, "note": "AI evaluation is not enabled for this interview."}

    retried = 0
    updated = 0
    for turn in iv.responses:
        if turn.is_skipped or not turn.user_answer:
            continue
        if turn.evaluation_status not in {"pending", "unavailable", "failed"}:
            continue
        retried += 1
        ref = turn.reference_snapshot or {}
        res = await evaluate_interview_answer(
            question_text=turn.question_text,
            candidate_answer=turn.user_answer,
            rubric_type=turn.rubric_type,
            expected_key_points=ref.get("expected_key_points") or [],
            ai_enabled=True,
            ai_consent=True,
            follow_ups_allowed=False,
        )
        turn.evaluation_status = res["evaluation_status"]
        turn.answer_score = res["answer_score"]
        turn.evaluation = res["evaluation"]
        if res["evaluation_status"] == "evaluated":
            updated += 1

    if updated > 0 and iv.status in {"completed", "expired"}:
        responses = list(iv.responses)
        evaluated = [r for r in responses if r.evaluation_status == "evaluated" and r.answer_score is not None]
        answered = [r for r in responses if r.user_answer and not r.is_skipped]
        scores = [float(r.answer_score) for r in evaluated]
        iv.evaluated_count = len(evaluated)
        iv.unevaluated_count = max(0, len(answered) - len(evaluated))
        iv.evaluation_coverage_pct = round(len(evaluated) / len(answered) * 100.0, 2) if answered else 0.0
        iv.overall_score = round(sum(scores) / len(scores), 2) if scores else None
        dim_buckets: dict[str, list[float]] = {}
        skill_buckets: dict[str, list[float]] = {}
        for r in evaluated:
            for k, v in ((r.evaluation or {}).get("dimension_scores") or {}).items():
                dim_buckets.setdefault(k, []).append(float(v))
            for sk in (r.skill_names or []):
                skill_buckets.setdefault(sk, []).append(float(r.answer_score))
        dim_avgs = {k: round(sum(v) / len(v), 2) for k, v in dim_buckets.items()}
        iv.dimension_scores = dim_avgs
        iv.skill_scores = [
            {"skill_name": k, "score": round(sum(v) / len(v), 2), "evaluated_turns": len(v)}
            for k, v in sorted(skill_buckets.items())
        ]
        iv.technical_score = dim_avgs.get("technical_correctness") or dim_avgs.get("technical_understanding")
        iv.communication_score = dim_avgs.get("communication_clarity")
        iv.problem_solving_score = dim_avgs.get("reasoning") or dim_avgs.get("challenges_problem_solving")
        iv.cultural_fit_score = dim_avgs.get("actions_reasoning") or dim_avgs.get("relevance")
        strengths: list[str] = []
        improvements: list[str] = []
        for r in evaluated:
            strengths.extend((r.evaluation or {}).get("strengths") or [])
            improvements.extend((r.evaluation or {}).get("improvements") or [])
        iv.feedback = {
            "summary": f"Evaluated {len(evaluated)} of {len(answered)} answered response(s).",
            "strengths": list(dict.fromkeys(strengths))[:6],
            "improvements": list(dict.fromkeys(improvements))[:6],
            "is_partial": bool(answered and len(evaluated) < len(answered)),
        }
        await record_interview_evidence(db, interview=iv, responses=responses)

    if retried > 0:
        await db.commit()
    return {"retried": retried, "updated": updated, "overall_score": iv.overall_score}


async def get_transcript(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> dict:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id)
    turns = sorted(iv.responses, key=lambda x: x.question_number)
    return {
        "interview_id": str(iv.id),
        "title": iv.title or iv.interview_type,
        "status": iv.status,
        "turns": [
            {
                "question_number": t.question_number,
                "is_follow_up": t.is_follow_up,
                "question_text": t.question_text,
                "user_answer": t.user_answer,
                "is_skipped": t.is_skipped,
                "input_mode": t.input_mode,
                "submitted_at": t.submitted_at.isoformat() if t.submitted_at else None,
            }
            for t in turns
            if (t.user_answer is not None or t.is_skipped or t.displayed_at is not None)
        ],
    }


async def delete_interview(db: AsyncSession, *, user: User, interview_id: uuid.UUID) -> dict:
    iv = await _get_owned_interview(db, user_id=user.id, interview_id=interview_id, load_responses=False)
    await db.delete(iv)
    await db.commit()
    return {"id": str(interview_id), "deleted": True}


async def compare_interviews(db: AsyncSession, *, user: User, id_a: uuid.UUID, id_b: uuid.UUID) -> dict:
    a = await _get_owned_interview(db, user_id=user.id, interview_id=id_a)
    b = await _get_owned_interview(db, user_id=user.id, interview_id=id_b)
    return {
        "comparable_type": a.interview_type == b.interview_type,
        "interview_a": _to_summary_item(a).model_dump(),
        "interview_b": _to_summary_item(b).model_dump(),
        "dimension_diff": {
            k: round((b.dimension_scores or {}).get(k, 0) - (a.dimension_scores or {}).get(k, 0), 2)
            for k in set((a.dimension_scores or {}).keys()) | set((b.dimension_scores or {}).keys())
        },
    }
