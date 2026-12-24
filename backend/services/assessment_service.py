"""Core Phase 9 assessment lifecycle, persistence, timing, and review service."""

import random
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai.agents.assessment_agent import AssessmentAgent
from models.assessment_extensions import AssessmentQuestionReport
from models.career_role import CareerRole, RoleSkillRequirement
from models.company import Company
from models.practice_test import PracticeTest, PracticeTestQuestion
from models.roadmap import Roadmap, RoadmapTopic
from models.skill import Skill, UserSkill
from models.skill_gap import SkillGapAnalysis
from models.user import User
from schemas.assessment import (
    AssessmentConfigRequest,
    AssessmentOptionPublic,
    AssessmentPreviewResponse,
    AssessmentReportQuestionRequest,
    AssessmentResultResponse,
    AssessmentReviewPayload,
    AssessmentSessionResponse,
    QuestionDeliveryResponse,
    QuestionReviewResponse,
    SaveResponseResult,
)
from services.assessment_evidence_service import record_assessment_evidence
from services.assessment_question_bank_service import (
    filter_question_bank,
    list_available_skills,
    list_available_topics,
)
from services.assessment_scoring_service import evaluate_assessment
from utils.assessment_timer import (
    compute_expiry,
    compute_remaining_seconds,
    compute_time_spent_seconds,
    is_expired,
    utc_now,
)
from utils.skill_normalizer import canonicalize_skill

_assessment_agent = AssessmentAgent()


async def _resolve_context(
    db: AsyncSession,
    *,
    user: User,
    cfg: AssessmentConfigRequest,
) -> dict:
    """Resolve authoritative server-side context for role, company, gap analysis, or roadmap."""
    skills: list[str] = list(dict.fromkeys(s.strip() for s in cfg.skills if s.strip()))
    topics: list[str] = list(dict.fromkeys(t.strip() for t in cfg.topics if t.strip()))
    skill_weights: dict[str, float] = {}
    target_role: Optional[str] = None
    target_company: Optional[str] = None
    title: str = cfg.title.strip() if cfg.title and cfg.title.strip() else ""

    if cfg.role_id is not None:
        role = await db.get(CareerRole, cfg.role_id)
        if role is None:
            raise HTTPException(status_code=404, detail="Selected career role not found.")
        target_role = role.title
        reqs = list(
            (
                await db.execute(
                    select(RoleSkillRequirement, Skill)
                    .join(Skill, RoleSkillRequirement.skill_id == Skill.id)
                    .where(RoleSkillRequirement.role_id == role.id)
                )
            ).all()
        )
        for req, sk in reqs:
            if not skills:
                skill_weights[sk.name] = float(req.importance_weight or 1.0)
        if not skills and skill_weights:
            skills = list(skill_weights.keys())

    if cfg.company_id is not None:
        comp = await db.get(Company, cfg.company_id)
        if comp is None:
            raise HTTPException(status_code=404, detail="Selected company not found.")
        target_company = comp.name

    if cfg.assessment_mode == "skill_gap" or cfg.skill_gap_analysis_id is not None:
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
        else:
            gap = (
                await db.execute(
                    select(SkillGapAnalysis)
                    .where(SkillGapAnalysis.user_id == user.id)
                    .order_by(SkillGapAnalysis.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if gap is None:
                raise HTTPException(status_code=404, detail="No skill gap analysis found. Run an analysis first.")
        missing = [m.get("name") for m in (gap.missing_skills or []) if m.get("name")]
        if not skills and missing:
            skills = missing
        for m in (gap.missing_skills or []):
            if m.get("name"):
                skill_weights[m["name"]] = float(m.get("priority_score") or 2.0)

    if cfg.assessment_mode == "roadmap" or cfg.roadmap_id is not None or cfg.roadmap_topic_id is not None:
        rm = None
        if cfg.roadmap_id is not None:
            rm = (
                await db.execute(
                    select(Roadmap).where(
                        Roadmap.id == cfg.roadmap_id,
                        Roadmap.user_id == user.id,
                    )
                )
            ).scalar_one_or_none()
            if rm is None:
                raise HTTPException(status_code=404, detail="Roadmap not found.")
        if cfg.roadmap_topic_id is not None:
            rt = (
                await db.execute(
                    select(RoadmapTopic)
                    .join(Roadmap, RoadmapTopic.roadmap_id == Roadmap.id)
                    .where(
                        RoadmapTopic.id == cfg.roadmap_topic_id,
                        Roadmap.user_id == user.id,
                    )
                    .options(selectinload(RoadmapTopic.skill))
                )
            ).scalar_one_or_none()
            if rt is None:
                raise HTTPException(status_code=404, detail="Roadmap topic not found.")
            if rt.skill is not None:
                skills = [rt.skill.name]
            if not title:
                title = f"Roadmap Quiz: {rt.title[:100]}"
        elif rm is not None and not skills:
            rt_rows = list(
                (
                    await db.execute(
                        select(RoadmapTopic)
                        .where(RoadmapTopic.roadmap_id == rm.id)
                        .options(selectinload(RoadmapTopic.skill))
                    )
                ).scalars().all()
            )
            if cfg.roadmap_week_number is not None:
                rt_rows = [r for r in rt_rows if r.week_number == cfg.roadmap_week_number]
            skills = list(dict.fromkeys(r.skill.name for r in rt_rows if r.skill is not None))

    if not title:
        if target_company and target_role:
            title = f"{target_company} — {target_role} Prep"
        elif target_role:
            title = f"{target_role} Assessment"
        elif cfg.assessment_mode == "skill_gap":
            title = "Personalized Skill Gap Practice"
        elif skills:
            title = f"{', '.join(skills[:2])} Practice Test"
        else:
            title = "Mixed Career Practice Test"

    return {
        "title": title,
        "skills": skills,
        "topics": topics,
        "skill_weights": skill_weights,
        "target_role": target_role,
        "target_company": target_company,
    }


async def _get_owned_test(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    assessment_id: uuid.UUID,
    load_questions: bool = True,
) -> PracticeTest:
    stmt = select(PracticeTest).where(
        PracticeTest.id == assessment_id,
        PracticeTest.user_id == user_id,
    )
    if load_questions:
        stmt = stmt.options(selectinload(PracticeTest.questions))
    test = (await db.execute(stmt)).scalar_one_or_none()
    if test is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return test


async def _finalize_test(
    db: AsyncSession,
    *,
    test: PracticeTest,
    final_status: str = "submitted",
) -> PracticeTest:
    """Atomically and idempotently evaluate, finalize, and persist evidence."""
    if test.status in {"submitted", "expired"}:
        return test
    if test.status == "abandoned":
        raise HTTPException(status_code=409, detail="Abandoned assessments cannot be submitted.")

    now = utc_now()
    questions = list(test.questions)
    result = evaluate_assessment(
        questions,
        negative_marking_enabled=test.negative_marking_enabled,
        negative_mark_penalty=test.negative_mark_penalty,
    )
    res_map = {item["id"]: item["is_correct"] for item in result["question_results"]}
    for q in questions:
        q.is_correct = res_map.get(q.id)

    test.status = final_status
    test.submitted_at = now
    test.time_spent_seconds = compute_time_spent_seconds(
        test.started_at, now, test.time_limit_seconds if test.is_timed else None
    )
    test.attempted_questions = result["attempted_questions"]
    test.correct_answers = result["correct_answers"]
    test.incorrect_answers = result["incorrect_answers"]
    test.unanswered_questions = result["unanswered_questions"]
    test.earned_marks = result["earned_marks"]
    test.max_marks = result["max_marks"]
    test.score = result["score"]
    test.attempt_accuracy = result["attempt_accuracy"]
    test.scoring_policy = result["scoring_policy"]
    test.per_skill_performance = result["per_skill_performance"]
    test.per_topic_performance = result["per_topic_performance"]
    test.difficulty_performance = result["difficulty_performance"]

    await db.flush()
    evidence = await record_assessment_evidence(db, test=test, questions=questions)
    snap = dict(test.config_snapshot or {})
    snap["evidence_summary"] = evidence
    test.config_snapshot = snap

    await db.commit()
    await db.refresh(test)
    return test


async def _check_auto_expire(db: AsyncSession, test: PracticeTest) -> PracticeTest:
    if test.status == "in_progress" and test.is_timed and is_expired(test.expires_at):
        return await _finalize_test(db, test=test, final_status="expired")
    return test


def _to_session_response(test: PracticeTest) -> AssessmentSessionResponse:
    now = utc_now()
    questions = sorted(test.questions, key=lambda q: q.question_number)
    answered = sum(1 for q in questions if q.selected_option_id and q.answer_status != "cleared")
    marked = sum(1 for q in questions if q.marked_for_review)
    # CRITICAL: QuestionDeliveryResponse uses extra="forbid" and NEVER receives answer keys.
    safe_questions = [
        QuestionDeliveryResponse(
            id=q.id,
            question_number=q.question_number,
            skill_name=q.skill_name,
            topic=q.topic,
            difficulty=q.difficulty,
            category=q.category,
            question_text=q.question_text,
            options=[AssessmentOptionPublic(**o) for o in (q.options or [])],
            selected_option_id=q.selected_option_id,
            answer_status=q.answer_status,
            marked_for_review=q.marked_for_review,
            last_saved_at=q.last_saved_at,
            source_type=q.source_type,
        )
        for q in questions
    ]
    return AssessmentSessionResponse(
        id=test.id,
        title=test.title or test.topic,
        assessment_mode=test.assessment_mode,
        status=test.status,
        difficulty=test.difficulty,
        is_timed=test.is_timed,
        time_limit_seconds=test.time_limit_seconds,
        started_at=test.started_at,
        expires_at=test.expires_at,
        remaining_seconds=compute_remaining_seconds(test.expires_at, now) if test.is_timed else None,
        server_time_utc=now,
        total_questions=test.total_questions,
        answered_count=answered,
        marked_count=marked,
        unanswered_count=test.total_questions - answered,
        negative_marking_enabled=test.negative_marking_enabled,
        negative_mark_penalty=test.negative_mark_penalty,
        generation_source=test.generation_source,
        questions=safe_questions,
    )


def _to_result_response(test: PracticeTest) -> AssessmentResultResponse:
    total = test.total_questions or 1
    attempted = test.attempted_questions or 0
    per_skill = list(test.per_skill_performance or [])
    strongest = [s["skill_name"] for s in per_skill if s.get("score_percentage", 0) >= 70][:3]
    weakest = [s["skill_name"] for s in reversed(per_skill) if s.get("score_percentage", 100) < 70][:3]
    recs = []
    if weakest:
        recs.append(f"Focus next practice on: {', '.join(weakest)}.")
    if test.incorrect_answers:
        recs.append("Use 'Retry incorrect questions' to reinforce missed concepts.")
    if not recs:
        recs.append("Great work! Try a higher difficulty or role-based assessment next.")

    snap = test.config_snapshot or {}
    return AssessmentResultResponse(
        id=test.id,
        title=test.title or test.topic,
        assessment_mode=test.assessment_mode,
        status=test.status,
        difficulty=test.difficulty,
        target_role=snap.get("target_role"),
        target_company=snap.get("target_company"),
        selected_skills=list(test.selected_skills or []),
        total_questions=test.total_questions,
        attempted_questions=test.attempted_questions,
        correct_answers=test.correct_answers,
        incorrect_answers=test.incorrect_answers,
        unanswered_questions=test.unanswered_questions,
        score=test.score,
        attempt_accuracy=test.attempt_accuracy,
        earned_marks=test.earned_marks,
        max_marks=test.max_marks,
        is_timed=test.is_timed,
        time_limit_seconds=test.time_limit_seconds,
        time_spent_seconds=test.time_spent_seconds,
        generation_source=test.generation_source,
        counts_for_evidence=test.counts_for_evidence,
        started_at=test.started_at,
        expires_at=test.expires_at,
        submitted_at=test.submitted_at,
        created_at=test.created_at,
        negative_marking_enabled=test.negative_marking_enabled,
        negative_mark_penalty=test.negative_mark_penalty,
        scoring_policy=test.scoring_policy,
        attempt_rate=round(attempted / total * 100.0, 2),
        per_skill_performance=per_skill,
        per_topic_performance=list(test.per_topic_performance or []),
        difficulty_performance=dict(test.difficulty_performance or {}),
        strongest_skills=strongest,
        weakest_skills=weakest,
        recommendations=recs,
        skill_gap_analysis_id=test.skill_gap_analysis_id,
        roadmap_id=test.roadmap_id,
        evidence_summary=list(snap.get("evidence_summary") or []),
    )


async def get_options(db: AsyncSession) -> dict:
    roles = list((await db.execute(select(CareerRole).order_by(CareerRole.title))).scalars().all())
    companies = list((await db.execute(select(Company).order_by(Company.name))).scalars().all())
    return {
        "skills": list_available_skills(),
        "topics": list_available_topics(),
        "roles": [{"id": str(r.id), "title": r.title} for r in roles],
        "companies": [{"id": str(c.id), "name": c.name} for c in companies],
        "modes": [
            {"id": "skill", "label": "Skill Practice"},
            {"id": "topic", "label": "Topic Practice"},
            {"id": "role", "label": "Role-Based Assessment"},
            {"id": "skill_gap", "label": "Personalized Skill Gap"},
            {"id": "roadmap", "label": "Roadmap Assessment"},
            {"id": "company", "label": "Company Preparation"},
            {"id": "mixed", "label": "Mixed Practice"},
        ],
    }


async def preview_assessment(
    db: AsyncSession,
    *,
    user: User,
    cfg: AssessmentConfigRequest,
) -> AssessmentPreviewResponse:
    ctx = await _resolve_context(db, user=user, cfg=cfg)
    pool = filter_question_bank(
        skills=ctx["skills"],
        topics=ctx["topics"],
        role_title=ctx["target_role"],
    )
    if cfg.difficulty in {"easy", "medium", "hard"}:
        eligible = [q for q in pool if q.get("difficulty") == cfg.difficulty]
    else:
        eligible = pool

    avail = len(eligible)
    planned = min(cfg.question_count, avail)
    insufficient = avail < cfg.question_count
    warnings: list[str] = []
    alternatives: list[str] = []
    if avail == 0:
        warnings.append("No curated questions match this exact filter.")
        alternatives.append("Switch difficulty to Mixed or broaden selected skills/topics.")
    elif insufficient:
        warnings.append(
            f"Only {avail} matching curated question(s) are available for your requested {cfg.question_count}."
        )
        alternatives.append(f"Start with {avail} question(s) instead.")
        if cfg.difficulty in {"easy", "medium", "hard"}:
            alternatives.append("Switch difficulty to Mixed to unlock more questions.")
        alternatives.append("Enable optional AI question generation with consent.")

    diff_dist = {"easy": 0, "medium": 0, "hard": 0}
    for q in eligible[:planned]:
        d = q.get("difficulty", "medium")
        diff_dist[d] = diff_dist.get(d, 0) + 1

    if cfg.assessment_mode == "company":
        warnings.append(
            "Company preparation assessments use curated skill-aligned questions, not claimed past company exam items."
        )

    return AssessmentPreviewResponse(
        title=ctx["title"],
        assessment_mode=cfg.assessment_mode,
        target_role=ctx["target_role"],
        target_company=ctx["target_company"],
        selected_skills=ctx["skills"],
        selected_topics=ctx["topics"],
        requested_question_count=cfg.question_count,
        available_question_count=avail,
        planned_question_count=planned,
        difficulty_mode=cfg.difficulty,
        difficulty_distribution=diff_dist,
        is_timed=cfg.is_timed,
        time_limit_minutes=cfg.time_limit_minutes if cfg.is_timed else None,
        max_marks=float(planned),
        negative_marking_enabled=cfg.negative_marking_enabled,
        negative_mark_penalty=cfg.negative_mark_penalty if cfg.negative_marking_enabled else 0.0,
        generation_source="hybrid" if (cfg.ai_generation_enabled and cfg.ai_consent) else "curated",
        can_start=(planned > 0) and (not insufficient or cfg.allow_partial_count),
        insufficient_inventory=insufficient,
        warnings=warnings,
        alternatives=alternatives,
        instructions=[
            "Correct answers earn +1 mark.",
            (
                f"Incorrect answers deduct -{cfg.negative_mark_penalty} mark(s)."
                if cfg.negative_marking_enabled
                else "No negative marking applies to incorrect or unanswered questions."
            ),
            "Answers save automatically to the server; you can resume unfinished assessments.",
            "Correct answers and explanations remain hidden until final submission.",
        ],
    )


async def generate_assessment(
    db: AsyncSession,
    *,
    user: User,
    cfg: AssessmentConfigRequest,
    explicit_question_ids: Optional[set[str]] = None,
    source_assessment_id: Optional[uuid.UUID] = None,
    counts_for_evidence: bool = True,
) -> AssessmentSessionResponse:
    ctx = await _resolve_context(db, user=user, cfg=cfg)
    seed = random.SystemRandom().randint(1, 2_000_000_000)

    # Fetch user's previously seen question_bank_ids for novelty preference
    seen_stmt = (
        select(PracticeTestQuestion.question_bank_id)
        .join(PracticeTest, PracticeTestQuestion.practice_test_id == PracticeTest.id)
        .where(
            PracticeTest.user_id == user.id,
            PracticeTestQuestion.question_bank_id.is_not(None),
        )
    )
    seen_ids = {r[0] for r in (await db.execute(seen_stmt)).all()}

    # Fetch real RAG context ONLY when AI generation is explicitly enabled with consent
    rag_context: list[dict] = []
    if cfg.ai_generation_enabled and cfg.ai_consent and explicit_question_ids is None:
        try:
            from schemas.knowledge import RAGRetrieveRequest
            from services.rag_service import rag_service

            query_terms = " ".join(
                ctx["skills"][:5] or ([ctx["target_role"]] if ctx["target_role"] else ["software engineering"])
            )
            rag_res = await rag_service.retrieve(RAGRetrieveRequest(query=query_terms, top_k=4))
            rag_context = [
                {
                    "source_id": str(chunk.chunk_id or chunk.document_id or f"rag-{i}"),
                    "content": str(chunk.content or "")[:400],
                }
                for i, chunk in enumerate(rag_res.results or [])
            ]
        except Exception:
            rag_context = []

    agent_res = await _assessment_agent.run(
        {
            "skills": ctx["skills"],
            "topics": ctx["topics"],
            "role_title": ctx["target_role"],
            "question_count": cfg.question_count,
            "difficulty": cfg.difficulty,
            "skill_weights": ctx["skill_weights"],
            "seen_ids": seen_ids,
            "explicit_question_ids": explicit_question_ids,
            "shuffle_questions": cfg.shuffle_questions,
            "shuffle_options": cfg.shuffle_options,
            "seed": seed,
            "ai_generation_enabled": cfg.ai_generation_enabled,
            "ai_consent": cfg.ai_consent,
            "rag_context": rag_context,
        }
    )
    data = agent_res.data or {}
    selected = data.get("selected") or []
    if not selected:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No matching questions available for this configuration.",
        )
    if len(selected) < cfg.question_count and not cfg.allow_partial_count and explicit_question_ids is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Requested {cfg.question_count} distinct questions, but only {len(selected)} "
                "matching question(s) are available. Reduce count, switch difficulty to mixed, or allow partial count."
            ),
        )

    # Lookup catalog skill IDs once
    all_skills = list((await db.execute(select(Skill))).scalars().all())
    skill_id_by_norm = {s.normalized_name: s.id for s in all_skills}

    time_limit_sec = (cfg.time_limit_minutes or 15) * 60 if cfg.is_timed else None
    test = PracticeTest(
        user_id=user.id,
        roadmap_id=cfg.roadmap_id,
        roadmap_topic_id=cfg.roadmap_topic_id,
        skill_gap_analysis_id=cfg.skill_gap_analysis_id,
        target_role_id=cfg.role_id,
        target_company_id=cfg.company_id,
        source_assessment_id=source_assessment_id,
        title=ctx["title"],
        assessment_mode=cfg.assessment_mode,
        topic=ctx["title"],
        difficulty=cfg.difficulty,
        selected_skills=ctx["skills"],
        selected_topics=ctx["topics"],
        requested_question_count=cfg.question_count,
        total_questions=len(selected),
        generation_source=data.get("generation_source", "curated"),
        scoring_policy="negative_marking_v1" if cfg.negative_marking_enabled else "standard_v1",
        negative_marking_enabled=cfg.negative_marking_enabled,
        negative_mark_penalty=cfg.negative_mark_penalty if cfg.negative_marking_enabled else 0.0,
        shuffle_questions=cfg.shuffle_questions,
        shuffle_options=cfg.shuffle_options,
        random_seed=seed,
        counts_for_evidence=counts_for_evidence,
        is_timed=cfg.is_timed,
        time_limit_seconds=time_limit_sec,
        status="ready",
        config_snapshot={
            "target_role": ctx["target_role"],
            "target_company": ctx["target_company"],
            "difficulty_distribution": data.get("difficulty_distribution", {}),
            "warnings": agent_res.warnings,
        },
    )
    db.add(test)
    await db.flush()

    for idx, q in enumerate(selected, start=1):
        _, norm, _ = canonicalize_skill(q.get("skill", ""))
        opts = q.get("options", [])
        cid = q["correct_option_id"]
        correct_text = next((o["text"] for o in opts if o["id"] == cid), cid)
        db.add(
            PracticeTestQuestion(
                practice_test_id=test.id,
                question_number=idx,
                question_bank_id=q.get("id"),
                question_version=int(q.get("version") or 1),
                skill_id=skill_id_by_norm.get(norm),
                skill_name=q.get("skill"),
                topic=q.get("topic"),
                difficulty=q.get("difficulty", "medium"),
                category=q.get("category"),
                question_text=q["question"],
                options=opts,
                correct_answer=correct_text[:255],
                correct_option_id=cid,
                explanation=q.get("explanation"),
                source_type=q.get("source_type", "talentorbit_curated"),
                source_references=q.get("source_references") or [],
                estimated_seconds=int(q.get("estimated_seconds") or 60),
            )
        )

    await db.commit()
    reloaded = await _get_owned_test(db, user_id=user.id, assessment_id=test.id)
    return _to_session_response(reloaded)


async def start_assessment(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
) -> AssessmentSessionResponse:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    test = await _check_auto_expire(db, test)
    if test.status in {"submitted", "expired", "abandoned"}:
        raise HTTPException(status_code=409, detail=f"Assessment is already {test.status}.")
    if test.status == "ready" or test.status == "draft":
        now = utc_now()
        test.status = "in_progress"
        test.started_at = now
        if test.is_timed and test.time_limit_seconds:
            test.expires_at = compute_expiry(now, test.time_limit_seconds)
        await db.commit()
        await db.refresh(test)
    return _to_session_response(test)


async def get_session(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
) -> AssessmentSessionResponse:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    test = await _check_auto_expire(db, test)
    return _to_session_response(test)


async def save_response(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
    question_id: uuid.UUID,
    selected_option_id: Optional[str],
    clear: bool = False,
) -> SaveResponseResult:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    test = await _check_auto_expire(db, test)
    if test.status == "expired":
        raise HTTPException(status_code=409, detail="Time has expired; assessment was auto-submitted.")
    if test.status in {"submitted", "abandoned"}:
        raise HTTPException(status_code=409, detail=f"Cannot modify answers on a {test.status} assessment.")
    if test.status == "ready":
        now = utc_now()
        test.status = "in_progress"
        test.started_at = now
        if test.is_timed and test.time_limit_seconds:
            test.expires_at = compute_expiry(now, test.time_limit_seconds)

    q = next((item for item in test.questions if item.id == question_id), None)
    if q is None:
        raise HTTPException(status_code=404, detail="Question does not belong to this assessment.")

    now = utc_now()
    if clear or not selected_option_id:
        q.selected_option_id = None
        q.selected_answer = None
        q.answer_status = "cleared" if clear else "unanswered"
    else:
        opt_id = selected_option_id.strip().lower()
        opt_match = next((o for o in (q.options or []) if o.get("id") == opt_id), None)
        if opt_match is None:
            raise HTTPException(status_code=422, detail="Invalid option ID for this question.")
        q.selected_option_id = opt_id
        q.selected_answer = str(opt_match.get("text", ""))[:255]
        q.answer_status = "answered"
    q.last_saved_at = now
    await db.commit()

    answered = sum(1 for item in test.questions if item.selected_option_id and item.answer_status != "cleared")
    return SaveResponseResult(
        question_id=q.id,
        selected_option_id=q.selected_option_id,
        answer_status=q.answer_status,
        marked_for_review=q.marked_for_review,
        last_saved_at=now,
        answered_count=answered,
        unanswered_count=test.total_questions - answered,
    )


async def toggle_review(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
    question_id: uuid.UUID,
    marked: bool,
) -> dict:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    test = await _check_auto_expire(db, test)
    if test.status in {"submitted", "expired", "abandoned"}:
        raise HTTPException(status_code=409, detail=f"Cannot modify a {test.status} assessment.")
    q = next((item for item in test.questions if item.id == question_id), None)
    if q is None:
        raise HTTPException(status_code=404, detail="Question does not belong to this assessment.")
    q.marked_for_review = marked
    q.last_saved_at = utc_now()
    await db.commit()
    return {"question_id": str(q.id), "marked_for_review": q.marked_for_review}


async def submit_assessment(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
) -> AssessmentResultResponse:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    if test.status == "in_progress" and test.is_timed and is_expired(test.expires_at):
        test = await _finalize_test(db, test=test, final_status="expired")
    else:
        test = await _finalize_test(db, test=test, final_status="submitted")
    return _to_result_response(test)


async def abandon_assessment(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
) -> dict:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id, load_questions=False)
    if test.status in {"submitted", "expired"}:
        raise HTTPException(status_code=409, detail="Finalized assessments cannot be abandoned.")
    test.status = "abandoned"
    await db.commit()
    return {"id": str(test.id), "status": "abandoned"}


async def get_results(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
) -> AssessmentResultResponse:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    test = await _check_auto_expire(db, test)
    if test.status not in {"submitted", "expired"}:
        raise HTTPException(status_code=409, detail="Results are available only after submission.")
    return _to_result_response(test)


async def get_review(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
) -> AssessmentReviewPayload:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    test = await _check_auto_expire(db, test)
    if test.status not in {"submitted", "expired"}:
        raise HTTPException(
            status_code=403,
            detail="Answer keys and explanations remain private until submission.",
        )
    items = [
        QuestionReviewResponse(
            id=q.id,
            question_number=q.question_number,
            skill_name=q.skill_name,
            topic=q.topic,
            difficulty=q.difficulty,
            category=q.category,
            question_text=q.question_text,
            options=[AssessmentOptionPublic(**o) for o in (q.options or [])],
            selected_option_id=q.selected_option_id,
            correct_option_id=q.correct_option_id or "",
            is_correct=q.is_correct,
            answer_status=q.answer_status,
            marked_for_review=q.marked_for_review,
            explanation=q.explanation,
            source_type=q.source_type,
            source_references=list(q.source_references or []),
        )
        for q in sorted(test.questions, key=lambda x: x.question_number)
    ]
    return AssessmentReviewPayload(
        assessment_id=test.id,
        title=test.title or test.topic,
        status=test.status,
        score=test.score,
        questions=items,
    )


async def retry_incorrect(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
) -> AssessmentSessionResponse:
    src = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    if src.status not in {"submitted", "expired"}:
        raise HTTPException(status_code=409, detail="Complete the assessment before retrying incorrect questions.")
    missed_ids = {
        q.question_bank_id
        for q in src.questions
        if q.question_bank_id and (q.is_correct is False or q.is_correct is None)
    }
    if not missed_ids:
        raise HTTPException(status_code=422, detail="No incorrect or unanswered questions to retry.")
    cfg = AssessmentConfigRequest(
        assessment_mode="retry_incorrect",
        title=f"Retry Missed: {(src.title or src.topic)[:120]}",
        question_count=len(missed_ids),
        difficulty="mixed",
        is_timed=False,
        allow_partial_count=True,
    )
    return await generate_assessment(
        db,
        user=user,
        cfg=cfg,
        explicit_question_ids=missed_ids,
        source_assessment_id=src.id,
        counts_for_evidence=False,
    )


async def report_question(
    db: AsyncSession,
    *,
    user: User,
    assessment_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: AssessmentReportQuestionRequest,
) -> dict:
    test = await _get_owned_test(db, user_id=user.id, assessment_id=assessment_id)
    q = next((x for x in test.questions if x.id == question_id), None)
    if q is None:
        raise HTTPException(status_code=404, detail="Question not found in this assessment.")
    rep = AssessmentQuestionReport(
        user_id=user.id,
        practice_test_id=test.id,
        question_id=q.id,
        question_bank_id=q.question_bank_id,
        reason=payload.reason,
        details=payload.details,
    )
    db.add(rep)
    await db.commit()
    return {"id": str(rep.id), "status": rep.status}
