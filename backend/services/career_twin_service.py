"""Authoritative Career Twin engine service (Phase 11).

Reuses ``career_twins``, ``user_skills``, ``skill_evidence``, ``practice_tests``,
``interviews``, ``roadmaps``, and ``resumes``.
NEVER overwrites manual/resume self-ratings.
NEVER invents proficiency scores or treats roadmap checkboxes as mastery.
"""

from collections import defaultdict
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from typing import Any, Optional
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai.agents.career_twin_agent import CareerTwinAgent, build_deterministic_insight
from models.career_role import CareerRole, RoleSkillRequirement
from models.career_twin import CareerTwin, SkillEvidence
from models.career_twin_extensions import (
    CareerTwinEvent,
    CareerTwinInsight,
    CareerTwinSkill,
    CareerTwinSnapshot,
    CareerTwinSyncState,
)
from models.interview import Interview
from models.practice_test import PracticeTest
from models.resume import Resume
from models.roadmap import Roadmap
from models.roadmap_extensions import RoadmapMilestone, RoadmapTask
from models.skill import Skill, UserSkill
from models.skill_gap import SkillGapAnalysis
from models.user import User
from utils.skill_normalizer import canonicalize_skill
from utils.twin_decay import (
    classify_freshness,
    compute_recency_weight,
    days_between,
    get_half_life_days,
)
from utils.twin_priority import compute_improvement_priority
from utils.twin_scoring import (
    SCORING_VERSION,
    compute_evidence_confidence,
    compute_proficiency_triple,
    compute_weighted_source_average,
    detect_ambiguous_combined_skill,
)
from utils.twin_velocity import classify_trend, compute_learning_velocity

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _safe_csv_cell(value: Any) -> str:
    s = "" if value is None else str(value)
    if s and s[0] in _CSV_FORMULA_PREFIXES:
        return "'" + s
    return s


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


async def get_or_create_career_twin(db: AsyncSession, *, user_id: uuid.UUID) -> tuple[CareerTwin, bool]:
    twin = (
        await db.execute(select(CareerTwin).where(CareerTwin.user_id == user_id))
    ).scalar_one_or_none()
    if twin is not None:
        return twin, False
    twin = CareerTwin(user_id=user_id, twin_version=1, profile_summary={}, career_goals={})
    db.add(twin)
    await db.flush()
    return twin, True


async def _get_or_create_sync_state(db: AsyncSession, *, user_id: uuid.UUID) -> CareerTwinSyncState:
    st = (
        await db.execute(select(CareerTwinSyncState).where(CareerTwinSyncState.user_id == user_id))
    ).scalar_one_or_none()
    if st is None:
        st = CareerTwinSyncState(user_id=user_id, last_status="idle", scoring_version=SCORING_VERSION, total_syncs=0)
        db.add(st)
        await db.flush()
    return st


async def record_twin_event(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    event_type: str,
    idempotency_key: str,
    source_module: str,
    summary: str,
    source_id: Optional[str] = None,
    skill_name: Optional[str] = None,
    delta_info: Optional[dict] = None,
    occurred_at: Optional[datetime] = None,
) -> bool:
    """Idempotently record a timeline event. Returns True if newly inserted."""
    exists = (
        await db.execute(
            select(CareerTwinEvent.id).where(CareerTwinEvent.idempotency_key == idempotency_key)
        )
    ).scalar_one_or_none()
    if exists is not None:
        return False
    db.add(
        CareerTwinEvent(
            user_id=user_id,
            event_type=event_type,
            idempotency_key=idempotency_key,
            source_module=source_module,
            source_id=source_id,
            skill_name=skill_name,
            summary=summary[:500],
            delta_info=delta_info,
            occurred_at=occurred_at or _utc_now(),
        )
    )
    return True


def _serialize_twin_skill(ts: CareerTwinSkill) -> dict:
    return {
        "id": str(ts.id),
        "skill_id": str(ts.skill_id),
        "user_skill_id": str(ts.user_skill_id) if ts.user_skill_id else None,
        "canonical_name": ts.canonical_name,
        "category": ts.category,
        "origin_source": ts.origin_source,
        "is_ambiguous_combined": ts.is_ambiguous_combined,
        "self_reported_score": ts.self_reported_score,
        "demonstrated_score": ts.demonstrated_score,
        "estimated_score": ts.estimated_score,
        "confidence_score": ts.confidence_score,
        "confidence_band": ts.confidence_band,
        "evidence_count": ts.evidence_count,
        "independent_evidence_count": ts.independent_evidence_count,
        "freshness_status": ts.freshness_status,
        "days_since_demonstrated": ts.days_since_demonstrated,
        "last_practiced_at": ts.last_practiced_at.isoformat() if ts.last_practiced_at else None,
        "last_demonstrated_at": ts.last_demonstrated_at.isoformat() if ts.last_demonstrated_at else None,
        "trend_direction": ts.trend_direction,
        "velocity_per_week": ts.velocity_per_week,
        "priority_score": ts.priority_score,
        "priority_band": ts.priority_band,
        "recommended_action": ts.recommended_action,
        "source_breakdown": ts.source_breakdown or {},
        "explanation": ts.explanation or {},
        "scoring_version": ts.scoring_version,
        "updated_at": ts.updated_at.isoformat() if ts.updated_at else None,
    }


def _serialize_snapshot(sn: CareerTwinSnapshot) -> dict:
    return {
        "id": str(sn.id),
        "trigger_reason": sn.trigger_reason,
        "target_role_id": str(sn.target_role_id) if sn.target_role_id else None,
        "scoring_version": sn.scoring_version,
        "total_skills": sn.total_skills,
        "demonstrated_skills": sn.demonstrated_skills,
        "avg_demonstrated_score": sn.avg_demonstrated_score,
        "avg_estimated_score": sn.avg_estimated_score,
        "avg_confidence_score": sn.avg_confidence_score,
        "evidence_coverage_pct": sn.evidence_coverage_pct,
        "skills_snapshot": sn.skills_snapshot or [],
        "activity_snapshot": sn.activity_snapshot or {},
        "created_at": sn.created_at.isoformat() if sn.created_at else None,
    }


def _compute_snapshot_hash(skills_snap: list[dict], role_id: Optional[uuid.UUID]) -> str:
    payload = json.dumps(
        {
            "role": str(role_id) if role_id else None,
            "v": SCORING_VERSION,
            "skills": sorted(
                [
                    {
                        "id": s["skill_id"],
                        "s": s["self_reported_score"],
                        "d": s["demonstrated_score"],
                        "e": s["estimated_score"],
                        "c": s["confidence_score"],
                    }
                    for s in skills_snap
                ],
                key=lambda x: x["id"],
            ),
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def _gather_activity_summary(db: AsyncSession, *, user_id: uuid.UUID) -> dict:
    completed_tests = (
        await db.execute(
            select(PracticeTest).where(
                PracticeTest.user_id == user_id,
                PracticeTest.status.in_(["submitted", "expired"]),
            )
        )
    ).scalars().all()
    completed_interviews = (
        await db.execute(
            select(Interview).where(
                Interview.user_id == user_id,
                Interview.status.in_(["completed", "expired"]),
            )
        )
    ).scalars().all()
    roadmaps = (
        await db.execute(select(Roadmap).where(Roadmap.user_id == user_id))
    ).scalars().all()
    rm_ids = [r.id for r in roadmaps]
    completed_tasks = 0
    completed_milestones = 0
    if rm_ids:
        tasks = (
            await db.execute(
                select(RoadmapTask).where(RoadmapTask.roadmap_id.in_(rm_ids))
            )
        ).scalars().all()
        completed_tasks = sum(1 for t in tasks if getattr(t, "status", "") == "completed")
        milestones = (
            await db.execute(
                select(RoadmapMilestone).where(RoadmapMilestone.roadmap_id.in_(rm_ids))
            )
        ).scalars().all()
        completed_milestones = sum(1 for m in milestones if getattr(m, "status", "") == "completed")

    return {
        "completed_assessments": len(completed_tests),
        "completed_interviews": len(completed_interviews),
        "total_roadmaps": len(roadmaps),
        "completed_tasks": completed_tasks,
        "completed_milestones": completed_milestones,
    }


async def sync_career_twin(
    db: AsyncSession,
    *,
    user: User,
    trigger_reason: str = "manual_refresh",
    create_snapshot_if_changed: bool = True,
    record_events: bool = True,
) -> dict:
    """Idempotently synchronize a user's Career Twin from authoritative DB records."""
    now = _utc_now()
    twin, created_twin = await get_or_create_career_twin(db, user_id=user.id)
    sync_state = await _get_or_create_sync_state(db, user_id=user.id)

    # Load role importance weights if user has a target role
    role_importance_map: dict[uuid.UUID, float] = {}
    role_title = None
    if user.target_role_id:
        role = (await db.execute(select(CareerRole).where(CareerRole.id == user.target_role_id))).scalar_one_or_none()
        if role:
            role_title = role.title
            reqs = (
                await db.execute(
                    select(RoleSkillRequirement).where(RoleSkillRequirement.role_id == role.id)
                )
            ).scalars().all()
            for rq in reqs:
                role_importance_map[rq.skill_id] = max(0.2, min(1.0, float(rq.importance_weight or 0.6)))

    # Load user skills with catalog skill + evidence records in single eager query
    user_skills = (
        await db.execute(
            select(UserSkill)
            .options(selectinload(UserSkill.skill), selectinload(UserSkill.evidence_records))
            .where(UserSkill.user_id == user.id)
        )
    ).scalars().all()

    existing_twin_skills = {
        ts.skill_id: ts
        for ts in (
            await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
        ).scalars().all()
    }

    skills_snap: list[dict] = []
    updated_count = 0
    seen_skill_ids: set[uuid.UUID] = set()

    for us in user_skills:
        skill: Optional[Skill] = us.skill
        if skill is None:
            continue
        seen_skill_ids.add(skill.id)
        cat = skill.category or "General"
        half_life = get_half_life_days(cat)
        ambiguous_parts = detect_ambiguous_combined_skill(skill.name)
        is_ambiguous = len(ambiguous_parts) >= 2

        # Preserve explicit self-reported rating (NEVER overwrite UserSkill.proficiency_level)
        # Note: UserSkill created purely by interview/assessment evidence has source='interview'/'assessment'
        if us.source in {"manual", "resume"}:
            raw_self = round(float(us.proficiency_level) * 100.0, 2) if us.proficiency_level is not None else None
        else:
            raw_self = None

        # Group eligible scored evidence by source
        ev_by_source: dict[str, list[dict]] = defaultdict(list)
        all_demo_points: list[tuple[datetime, float]] = []
        demo_dates: list[datetime] = []
        seen_attempt_keys: set[str] = set()
        total_ev_count = 0
        recency_weights: list[float] = []
        quality_weights: list[float] = []
        coverages: list[float] = []

        for ev in (us.evidence_records or []):
            total_ev_count += 1
            if ev.evidence_eligible is False:
                continue
            etype = (ev.evidence_type or "").lower()
            if etype in {"assessment", "practice_test"}:
                bucket = "assessment"
                attempt_key = f"pt:{ev.practice_test_id}" if ev.practice_test_id else f"ev:{ev.id}"
            elif etype == "interview":
                bucket = "interview"
                attempt_key = f"iv:{ev.interview_id}" if ev.interview_id else f"ev:{ev.id}"
            elif etype == "project":
                bucket = "project"
                attempt_key = f"pr:{ev.id}"
            else:
                # Roadmap / resume / manual entries are NOT scored mastery evidence
                continue

            if attempt_key in seen_attempt_keys:
                continue
            seen_attempt_keys.add(attempt_key)

            ev_dt = _to_utc(ev.created_at) or now
            age_days = days_between(ev_dt, now) or 0
            rec_w = compute_recency_weight(age_days, half_life)
            qual_w = max(0.3, min(1.0, float(ev.evidence_weight or 0.7)))
            score_100 = max(0.0, min(100.0, float(ev.evidence_score) * 100.0))

            ev_by_source[bucket].append({
                "score": score_100,
                "reliability_weight": 1.0,
                "recency_weight": rec_w,
                "quality_weight": qual_w,
                "independence_weight": 1.0,
            })
            all_demo_points.append((ev_dt, score_100))
            demo_dates.append(ev_dt)
            recency_weights.append(rec_w)
            quality_weights.append(qual_w)
            if ev.questions_attempted and ev.total_assigned_questions:
                coverages.append(min(1.0, ev.questions_attempted / max(1, ev.total_assigned_questions)))
            else:
                coverages.append(0.7)

        assess_score = compute_weighted_source_average(ev_by_source.get("assessment", []))
        interview_score = compute_weighted_source_average(ev_by_source.get("interview", []))
        project_score = compute_weighted_source_average(ev_by_source.get("project", []))

        triple = compute_proficiency_triple(
            self_reported_score=raw_self,
            assessment_score=assess_score,
            interview_score=interview_score,
            project_score=project_score,
        )

        ind_count = len(seen_attempt_keys)
        diversity = sum(1 for k in ("assessment", "interview", "project") if ev_by_source.get(k))
        conf = compute_evidence_confidence(
            independent_evidence_count=ind_count,
            source_diversity_count=diversity,
            avg_recency_weight=(sum(recency_weights) / len(recency_weights)) if recency_weights else 0.0,
            avg_topic_coverage=(sum(coverages) / len(coverages)) if coverages else 0.0,
            avg_quality_weight=(sum(quality_weights) / len(quality_weights)) if quality_weights else 0.0,
            has_demonstrated_evidence=triple["is_demonstrated"],
        )

        last_demo_dt = max(demo_dates) if demo_dates else None
        last_prac_dt = max(demo_dates + ([_to_utc(us.last_assessed_at)] if us.last_assessed_at else [])) if (demo_dates or us.last_assessed_at) else None
        days_since = days_between(last_demo_dt, now) if last_demo_dt else None
        freshness = classify_freshness(days_since, half_life)

        all_demo_points.sort(key=lambda x: x[0])
        score_pts = [p[1] for p in all_demo_points]
        vel = None
        if len(all_demo_points) >= 2:
            elapsed = max(1.0, (all_demo_points[-1][0] - all_demo_points[0][0]).total_seconds() / 86400.0)
            vel = compute_learning_velocity(all_demo_points[0][1], all_demo_points[-1][1], elapsed)
        trend = classify_trend(score_pts, vel)

        role_imp = role_importance_map.get(skill.id, 0.5)
        prio = compute_improvement_priority(
            role_importance=role_imp,
            demonstrated_score=triple["demonstrated_score"],
            estimated_score=triple["estimated_score"],
            confidence_score=conf["confidence_score"],
            freshness_status=freshness,
            recurring_weakness_factor=0.6 if (triple["demonstrated_score"] is not None and triple["demonstrated_score"] < 55.0) else 0.0,
        )

        ts = existing_twin_skills.get(skill.id)
        if ts is None:
            ts = CareerTwinSkill(
                career_twin_id=twin.id,
                user_id=user.id,
                user_skill_id=us.id,
                skill_id=skill.id,
                canonical_name=skill.name,
                category=cat,
            )
            db.add(ts)
            existing_twin_skills[skill.id] = ts

        ts.user_skill_id = us.id
        ts.canonical_name = skill.name
        ts.category = cat
        ts.origin_source = us.source
        ts.is_ambiguous_combined = is_ambiguous
        ts.self_reported_score = triple["self_reported_score"]
        ts.demonstrated_score = triple["demonstrated_score"]
        ts.estimated_score = triple["estimated_score"]
        ts.confidence_score = conf["confidence_score"]
        ts.confidence_band = conf["confidence_band"]
        ts.evidence_count = total_ev_count
        ts.independent_evidence_count = ind_count
        ts.freshness_status = freshness
        ts.days_since_demonstrated = days_since
        ts.last_practiced_at = last_prac_dt
        ts.last_demonstrated_at = last_demo_dt
        ts.trend_direction = trend
        ts.velocity_per_week = vel
        ts.priority_score = prio["priority_score"]
        ts.priority_band = prio["priority_band"]
        ts.recommended_action = prio["recommended_action"]
        ts.source_breakdown = {
            "self_reported": raw_self,
            "assessment": assess_score,
            "interview": interview_score,
            "project": project_score,
            "assessment_count": len(ev_by_source.get("assessment", [])),
            "interview_count": len(ev_by_source.get("interview", [])),
            "project_count": len(ev_by_source.get("project", [])),
        }
        ts.explanation = {
            "triple": triple,
            "confidence": conf,
            "half_life_days": half_life,
            "ambiguous_parts": ambiguous_parts,
            "role_importance": role_imp,
        }
        ts.scoring_version = SCORING_VERSION
        updated_count += 1

        skills_snap.append({
            "skill_id": str(skill.id),
            "canonical_name": skill.name,
            "category": cat,
            "self_reported_score": triple["self_reported_score"],
            "demonstrated_score": triple["demonstrated_score"],
            "estimated_score": triple["estimated_score"],
            "confidence_score": conf["confidence_score"],
            "freshness_status": freshness,
        })

    # Remove stale twin skills whose underlying UserSkill was removed
    for sid, old_ts in list(existing_twin_skills.items()):
        if sid not in seen_skill_ids:
            await db.delete(old_ts)

    activity = await _gather_activity_summary(db, user_id=user.id)
    demo_scores = [s["demonstrated_score"] for s in skills_snap if s["demonstrated_score"] is not None]
    est_scores = [s["estimated_score"] for s in skills_snap if s["estimated_score"] is not None]
    conf_scores = [s["confidence_score"] for s in skills_snap]
    total_sk = len(skills_snap)
    demo_sk = len(demo_scores)

    twin.profile_summary = {
        "full_name": user.full_name,
        "education": user.education,
        "college": user.college,
        "degree": user.degree,
        "branch": user.branch,
        "graduation_year": user.graduation_year,
        "cgpa": user.cgpa,
        "target_role": role_title,
        "total_skills": total_sk,
        "demonstrated_skills": demo_sk,
        "activity": activity,
    }
    twin.last_updated_at = now
    twin.twin_version = (twin.twin_version or 0) + 1

    sync_state.last_synced_at = now
    sync_state.last_status = "ok"
    sync_state.last_error = None
    sync_state.scoring_version = SCORING_VERSION
    sync_state.total_syncs = (sync_state.total_syncs or 0) + 1

    snapshot_created = False
    if create_snapshot_if_changed:
        snap_hash = _compute_snapshot_hash(skills_snap, user.target_role_id)
        last_snap = (
            await db.execute(
                select(CareerTwinSnapshot)
                .where(CareerTwinSnapshot.user_id == user.id)
                .order_by(desc(CareerTwinSnapshot.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        if last_snap is None or last_snap.snapshot_hash != snap_hash or trigger_reason == "manual":
            db.add(
                CareerTwinSnapshot(
                    career_twin_id=twin.id,
                    user_id=user.id,
                    target_role_id=user.target_role_id,
                    trigger_reason=trigger_reason,
                    scoring_version=SCORING_VERSION,
                    total_skills=total_sk,
                    demonstrated_skills=demo_sk,
                    avg_demonstrated_score=round(sum(demo_scores) / demo_sk, 2) if demo_sk else None,
                    avg_estimated_score=round(sum(est_scores) / len(est_scores), 2) if est_scores else None,
                    avg_confidence_score=round(sum(conf_scores) / len(conf_scores), 2) if conf_scores else 0.0,
                    evidence_coverage_pct=round((demo_sk / total_sk) * 100.0, 1) if total_sk else 0.0,
                    skills_snapshot=skills_snap,
                    activity_snapshot=activity,
                    snapshot_hash=snap_hash,
                )
            )
            snapshot_created = True

    if record_events and created_twin:
        await record_twin_event(
            db,
            user_id=user.id,
            event_type="TWIN_INITIALIZED",
            idempotency_key=f"twin_init:{user.id}",
            source_module="career_twin",
            source_id=str(twin.id),
            summary="Initialized Career Twin digital learner profile.",
        )

    await db.commit()
    return {
        "twin_id": str(twin.id),
        "created_twin": created_twin,
        "skills_processed": updated_count,
        "snapshot_created": snapshot_created,
        "last_synced_at": now.isoformat(),
        "scoring_version": SCORING_VERSION,
    }


async def get_twin_overview(db: AsyncSession, *, user: User) -> dict:
    # Ensure twin exists & is fresh
    twin = (await db.execute(select(CareerTwin).where(CareerTwin.user_id == user.id))).scalar_one_or_none()
    if twin is None:
        await sync_career_twin(db, user=user, trigger_reason="initial_access")
        twin = (await db.execute(select(CareerTwin).where(CareerTwin.user_id == user.id))).scalar_one()

    skills = (
        await db.execute(
            select(CareerTwinSkill)
            .where(CareerTwinSkill.user_id == user.id)
            .order_by(desc(CareerTwinSkill.priority_score))
        )
    ).scalars().all()
    sync_state = (
        await db.execute(select(CareerTwinSyncState).where(CareerTwinSyncState.user_id == user.id))
    ).scalar_one_or_none()

    demo_scores = [s.demonstrated_score for s in skills if s.demonstrated_score is not None]
    est_scores = [s.estimated_score for s in skills if s.estimated_score is not None]
    conf_scores = [s.confidence_score for s in skills]
    total = len(skills)
    demo_count = len(demo_scores)
    self_only = sum(1 for s in skills if s.demonstrated_score is None and s.self_reported_score is not None)
    improving = sum(1 for s in skills if s.trend_direction == "improving")
    needs_rev = sum(1 for s in skills if s.freshness_status in {"revision_suggested", "revision_recommended", "stale_evidence"})
    ambiguous = sum(1 for s in skills if s.is_ambiguous_combined)
    activity = await _gather_activity_summary(db, user_id=user.id)

    role_title = None
    if user.target_role_id:
        r = (await db.execute(select(CareerRole).where(CareerRole.id == user.target_role_id))).scalar_one_or_none()
        role_title = r.title if r else None

    return {
        "twin_id": str(twin.id),
        "twin_version": twin.twin_version,
        "scoring_version": SCORING_VERSION,
        "learner": {
            "full_name": user.full_name,
            "education": user.education,
            "college": user.college,
            "degree": user.degree,
            "branch": user.branch,
            "graduation_year": user.graduation_year,
            "cgpa": user.cgpa,
            "target_role": role_title,
        },
        "metrics": {
            "total_skills": total,
            "demonstrated_skills": demo_count,
            "self_reported_only_skills": self_only,
            "avg_demonstrated_score": round(sum(demo_scores) / demo_count, 2) if demo_count else None,
            "avg_estimated_score": round(sum(est_scores) / len(est_scores), 2) if est_scores else None,
            "avg_confidence_score": round(sum(conf_scores) / len(conf_scores), 2) if conf_scores else 0.0,
            "evidence_coverage_pct": round((demo_count / total) * 100.0, 1) if total else 0.0,
            "skills_improving": improving,
            "skills_needing_revision": needs_rev,
            "ambiguous_combined_skills": ambiguous,
        },
        "activity": activity,
        "last_synced_at": sync_state.last_synced_at.isoformat() if (sync_state and sync_state.last_synced_at) else None,
        "top_priorities": [_serialize_twin_skill(s) for s in skills[:5]],
    }


async def list_twin_skills(
    db: AsyncSession,
    *,
    user: User,
    category: Optional[str] = None,
    search: Optional[str] = None,
    filter_mode: Optional[str] = None,
    sort_by: str = "priority",
) -> list[dict]:
    rows = (
        await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
    ).scalars().all()
    items = [_serialize_twin_skill(r) for r in rows]
    if category:
        items = [i for i in items if i["category"].lower() == category.lower()]
    if search and search.strip():
        q = search.strip().lower()
        items = [i for i in items if q in i["canonical_name"].lower() or q in i["category"].lower()]
    if filter_mode == "demonstrated":
        items = [i for i in items if i["demonstrated_score"] is not None]
    elif filter_mode == "self_reported":
        items = [i for i in items if i["demonstrated_score"] is None and i["self_reported_score"] is not None]
    elif filter_mode == "weak":
        items = [i for i in items if (i["demonstrated_score"] is not None and i["demonstrated_score"] < 60.0)]
    elif filter_mode == "improving":
        items = [i for i in items if i["trend_direction"] == "improving"]
    elif filter_mode == "revision":
        items = [i for i in items if i["freshness_status"] in {"revision_suggested", "revision_recommended", "stale_evidence"}]

    if sort_by == "name":
        items.sort(key=lambda x: x["canonical_name"].lower())
    elif sort_by == "estimated":
        items.sort(key=lambda x: (x["estimated_score"] is not None, x["estimated_score"] or 0), reverse=True)
    elif sort_by == "confidence":
        items.sort(key=lambda x: x["confidence_score"], reverse=True)
    else:
        items.sort(key=lambda x: x["priority_score"], reverse=True)
    return items


async def get_twin_skill_detail(db: AsyncSession, *, user: User, skill_id: uuid.UUID) -> dict:
    ts = (
        await db.execute(
            select(CareerTwinSkill).where(
                CareerTwinSkill.user_id == user.id, CareerTwinSkill.skill_id == skill_id
            )
        )
    ).scalar_one_or_none()
    if ts is None:
        raise HTTPException(status_code=404, detail="Career Twin skill not found.")
    evs = []
    if ts.user_skill_id:
        raw_evs = (
            await db.execute(
                select(SkillEvidence)
                .where(SkillEvidence.user_skill_id == ts.user_skill_id)
                .order_by(desc(SkillEvidence.created_at))
            )
        ).scalars().all()
        evs = [
            {
                "id": str(e.id),
                "evidence_type": e.evidence_type,
                "score_pct": round(float(e.evidence_score) * 100.0, 2),
                "evidence_weight": e.evidence_weight,
                "evidence_confidence": e.evidence_confidence,
                "evidence_eligible": e.evidence_eligible,
                "questions_attempted": e.questions_attempted,
                "total_assigned_questions": e.total_assigned_questions,
                "practice_test_id": str(e.practice_test_id) if e.practice_test_id else None,
                "interview_id": str(e.interview_id) if e.interview_id else None,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in raw_evs
        ]
    return {"skill": _serialize_twin_skill(ts), "evidence": evs}


async def list_twin_evidence(
    db: AsyncSession, *, user: User, source_filter: Optional[str] = None
) -> list[dict]:
    rows = (
        await db.execute(
            select(SkillEvidence, UserSkill, Skill)
            .join(UserSkill, UserSkill.id == SkillEvidence.user_skill_id)
            .join(Skill, Skill.id == UserSkill.skill_id)
            .where(UserSkill.user_id == user.id)
            .order_by(desc(SkillEvidence.created_at))
        )
    ).all()
    items = []
    for ev, us, sk in rows:
        if source_filter and ev.evidence_type.lower() != source_filter.lower():
            continue
        is_scored = ev.evidence_type.lower() in {"assessment", "practice_test", "interview", "project"}
        items.append({
            "id": str(ev.id),
            "skill_id": str(sk.id),
            "skill_name": sk.name,
            "evidence_type": ev.evidence_type,
            "affects_proficiency": is_scored and (ev.evidence_eligible is not False),
            "score_pct": round(float(ev.evidence_score) * 100.0, 2),
            "evidence_weight": ev.evidence_weight,
            "evidence_confidence": ev.evidence_confidence,
            "evidence_eligible": ev.evidence_eligible,
            "questions_attempted": ev.questions_attempted,
            "total_assigned_questions": ev.total_assigned_questions,
            "practice_test_id": str(ev.practice_test_id) if ev.practice_test_id else None,
            "interview_id": str(ev.interview_id) if ev.interview_id else None,
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
        })
    return items


async def get_twin_analytics(db: AsyncSession, *, user: User, days: Optional[int] = None) -> dict:
    skills = (
        await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
    ).scalars().all()
    cat_map: dict[str, list[CareerTwinSkill]] = defaultdict(list)
    freshness_counts: dict[str, int] = defaultdict(int)
    for s in skills:
        cat_map[s.category].append(s)
        freshness_counts[s.freshness_status] += 1

    category_stats = []
    for cat, rows in sorted(cat_map.items()):
        demo = [r.demonstrated_score for r in rows if r.demonstrated_score is not None]
        est = [r.estimated_score for r in rows if r.estimated_score is not None]
        conf = [r.confidence_score for r in rows]
        category_stats.append({
            "category": cat,
            "skill_count": len(rows),
            "avg_demonstrated": round(sum(demo) / len(demo), 2) if demo else None,
            "avg_estimated": round(sum(est) / len(est), 2) if est else None,
            "avg_confidence": round(sum(conf) / len(conf), 2) if conf else 0.0,
        })

    comparison_bars = [
        {
            "skill": s.canonical_name,
            "self_reported": s.self_reported_score,
            "demonstrated": s.demonstrated_score,
            "estimated": s.estimated_score,
            "confidence": s.confidence_score,
            "priority": s.priority_score,
        }
        for s in sorted(skills, key=lambda x: x.priority_score, reverse=True)[:15]
    ]

    ev_rows = await list_twin_evidence(db, user=user)
    cutoff = (_utc_now() - timedelta(days=days)) if (days and days > 0) else None
    ev_src_counts: dict[str, int] = defaultdict(int)
    for e in ev_rows:
        if cutoff and e["created_at"]:
            if datetime.fromisoformat(e["created_at"]) < cutoff:
                continue
        ev_src_counts[e["evidence_type"]] += 1

    snaps = (
        await db.execute(
            select(CareerTwinSnapshot)
            .where(CareerTwinSnapshot.user_id == user.id)
            .order_by(CareerTwinSnapshot.created_at.asc())
        )
    ).scalars().all()
    growth_trend = [
        {
            "date": sn.created_at.strftime("%Y-%m-%d") if sn.created_at else "",
            "avg_demonstrated": sn.avg_demonstrated_score,
            "avg_estimated": sn.avg_estimated_score,
            "avg_confidence": sn.avg_confidence_score,
            "coverage_pct": sn.evidence_coverage_pct,
        }
        for sn in snaps
    ]

    return {
        "category_stats": category_stats,
        "comparison_bars": comparison_bars,
        "evidence_distribution": [{"source": k, "count": v} for k, v in sorted(ev_src_counts.items())],
        "freshness_distribution": [{"status": k, "count": v} for k, v in sorted(freshness_counts.items())],
        "growth_trend": growth_trend,
        "scatter_points": [
            {
                "skill": s.canonical_name,
                "proficiency": s.demonstrated_score if s.demonstrated_score is not None else (s.estimated_score or 0.0),
                "confidence": s.confidence_score,
                "category": s.category,
                "is_demonstrated": s.demonstrated_score is not None,
            }
            for s in skills
        ],
    }


async def list_twin_snapshots(db: AsyncSession, *, user: User) -> list[dict]:
    rows = (
        await db.execute(
            select(CareerTwinSnapshot)
            .where(CareerTwinSnapshot.user_id == user.id)
            .order_by(desc(CareerTwinSnapshot.created_at))
        )
    ).scalars().all()
    return [_serialize_snapshot(r) for r in rows]


async def compare_twin_snapshots(
    db: AsyncSession, *, user: User, snapshot_id_a: uuid.UUID, snapshot_id_b: uuid.UUID
) -> dict:
    sa = (
        await db.execute(
            select(CareerTwinSnapshot).where(
                CareerTwinSnapshot.id == snapshot_id_a, CareerTwinSnapshot.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    sb = (
        await db.execute(
            select(CareerTwinSnapshot).where(
                CareerTwinSnapshot.id == snapshot_id_b, CareerTwinSnapshot.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if sa is None or sb is None:
        raise HTTPException(status_code=404, detail="One or both snapshots not found.")

    map_a = {s["skill_id"]: s for s in (sa.skills_snapshot or [])}
    map_b = {s["skill_id"]: s for s in (sb.skills_snapshot or [])}
    diffs = []
    for sid in set(map_a) | set(map_b):
        a = map_a.get(sid)
        b = map_b.get(sid)
        name = (b or a)["canonical_name"]
        va = (a or {}).get("estimated_score")
        vb = (b or {}).get("estimated_score")
        delta = round(vb - va, 2) if (va is not None and vb is not None) else None
        diffs.append({
            "skill_id": sid,
            "canonical_name": name,
            "score_a": va,
            "score_b": vb,
            "delta_percentage_points": delta,
            "status": "gained" if a is None else ("removed" if b is None else ("improved" if (delta and delta > 0) else ("declined" if (delta and delta < 0) else "unchanged"))),
        })
    diffs.sort(key=lambda x: abs(x["delta_percentage_points"] or 0), reverse=True)
    return {
        "snapshot_a": _serialize_snapshot(sa),
        "snapshot_b": _serialize_snapshot(sb),
        "skill_diffs": diffs,
    }


async def list_twin_timeline(
    db: AsyncSession, *, user: User, source_module: Optional[str] = None, limit: int = 50
) -> list[dict]:
    stmt = select(CareerTwinEvent).where(CareerTwinEvent.user_id == user.id)
    if source_module:
        stmt = stmt.where(CareerTwinEvent.source_module == source_module)
    rows = (await db.execute(stmt.order_by(desc(CareerTwinEvent.occurred_at)).limit(limit))).scalars().all()
    return [
        {
            "id": str(e.id),
            "event_type": e.event_type,
            "source_module": e.source_module,
            "source_id": e.source_id,
            "skill_name": e.skill_name,
            "summary": e.summary,
            "delta_info": e.delta_info,
            "occurred_at": e.occurred_at.isoformat() if e.occurred_at else None,
        }
        for e in rows
    ]


async def get_or_generate_twin_insights(
    db: AsyncSession, *, user: User, force_refresh: bool = False, use_ai: bool = False, ai_consent: bool = False
) -> dict:
    overview = await get_twin_overview(db, user=user)
    twin = (await db.execute(select(CareerTwin).where(CareerTwin.user_id == user.id))).scalar_one()
    skills = (
        await db.execute(select(CareerTwinSkill).where(CareerTwinSkill.user_id == user.id))
    ).scalars().all()

    strong = [s.canonical_name for s in sorted([x for x in skills if (x.demonstrated_score or 0) >= 70], key=lambda x: x.demonstrated_score or 0, reverse=True)]
    weak = [s.canonical_name for s in sorted([x for x in skills if x.demonstrated_score is not None and x.demonstrated_score < 60], key=lambda x: x.demonstrated_score or 0)]
    unverified = [s.canonical_name for s in skills if s.demonstrated_score is None]
    revision = [s.canonical_name for s in skills if s.freshness_status in {"revision_recommended", "stale_evidence"}]

    summary_data = {
        "target_role": overview["learner"]["target_role"],
        "total_skills": overview["metrics"]["total_skills"],
        "demonstrated_skills": overview["metrics"]["demonstrated_skills"],
        "avg_demonstrated_score": overview["metrics"]["avg_demonstrated_score"],
        "strongest_skills": strong,
        "weakest_skills": weak,
        "unverified_skills": unverified,
        "revision_skills": revision,
    }
    fp = hashlib.sha256(json.dumps(summary_data, sort_keys=True).encode("utf-8")).hexdigest()[:24]

    if not force_refresh:
        cached = (
            await db.execute(
                select(CareerTwinInsight)
                .where(CareerTwinInsight.user_id == user.id)
                .order_by(desc(CareerTwinInsight.generated_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        if cached is not None:
            return {
                "source": cached.source,
                "model_used": cached.model_used,
                "is_stale": cached.context_fingerprint != fp,
                "generated_at": cached.generated_at.isoformat(),
                "insight": cached.insight_payload,
            }

    if not use_ai:
        det = build_deterministic_insight(summary_data)
        return {
            "source": "deterministic",
            "model_used": None,
            "is_stale": False,
            "generated_at": _utc_now().isoformat(),
            "insight": det,
        }

    agent = CareerTwinAgent()
    res = await agent.execute({"use_ai": use_ai, "ai_consent": ai_consent, "summary_data": summary_data})
    payload = res.data
    row = CareerTwinInsight(
        career_twin_id=twin.id,
        user_id=user.id,
        source=payload["source"],
        context_fingerprint=fp,
        model_used=payload.get("model_used"),
        insight_payload=payload["insight"],
        generated_at=_utc_now(),
    )
    db.add(row)
    await db.commit()
    return {
        "source": row.source,
        "model_used": row.model_used,
        "is_stale": False,
        "generated_at": row.generated_at.isoformat(),
        "insight": row.insight_payload,
    }


async def preview_skill_split(db: AsyncSession, *, user: User, user_skill_id: uuid.UUID) -> dict:
    us = (
        await db.execute(
            select(UserSkill).options(selectinload(UserSkill.skill)).where(
                UserSkill.id == user_skill_id, UserSkill.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if us is None or us.skill is None:
        raise HTTPException(status_code=404, detail="Skill entry not found.")
    parts = detect_ambiguous_combined_skill(us.skill.name)
    suggestions = []
    for raw in parts:
        canon, norm, _ = canonicalize_skill(raw)
        suggestions.append({"raw": raw, "canonical_name": canon, "normalized_name": norm})
    return {
        "user_skill_id": str(us.id),
        "original_name": us.skill.name,
        "suggestions": suggestions,
        "note": "No changes have been applied. Assign explicit proficiency values before confirming.",
    }


async def export_twin_csv(db: AsyncSession, *, user: User) -> str:
    skills = await list_twin_skills(db, user=user)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Skill", "Category", "Self-Reported (%)", "Demonstrated (%)",
        "Estimated (%)", "Confidence (%)", "Freshness", "Priority", "Trend",
    ])
    for s in skills:
        writer.writerow([
            _safe_csv_cell(s["canonical_name"]),
            _safe_csv_cell(s["category"]),
            _safe_csv_cell(s["self_reported_score"]),
            _safe_csv_cell(s["demonstrated_score"]),
            _safe_csv_cell(s["estimated_score"]),
            _safe_csv_cell(s["confidence_score"]),
            _safe_csv_cell(s["freshness_status"]),
            _safe_csv_cell(s["priority_band"]),
            _safe_csv_cell(s["trend_direction"]),
        ])
    return buf.getvalue()
