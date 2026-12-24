"""Personalized Career Readiness Insights & Action Plan service (Phase 12.1).

Strictly grounded in real TalentOrbit database records (`CareerTwinSkill`,
`PracticeTest`, `Interview`, `Roadmap`, `RoadmapTask`, `LearningResource`,
and `roadmap_projects.json`). Never fabricates scores, history, or AI output.
"""

from datetime import datetime, timezone
import json
from typing import Any, Optional
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.interview import Interview
from models.knowledge import LearningResource
from models.practice_test import PracticeTest
from models.roadmap import Roadmap
from models.roadmap_extensions import RoadmapTask
from models.user import User
from services.readiness_service import (
    compute_user_readiness,
    explore_career_paths,
    list_readiness_history,
)
from utils.transition_engine import _load_roadmap_projects


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _classify_priority_quadrant(gap: float, importance_weight: float) -> str:
    high_imp = importance_weight >= 0.65
    large_gap = gap >= 25.0
    if high_imp and not large_gap and gap > 0:
        return "quick_wins"
    if high_imp and large_gap:
        return "critical_investments"
    if not high_imp and gap > 0:
        return "later_low_impact"
    return "maintain"


async def build_personalized_insights(
    db: AsyncSession,
    *,
    user: User,
    role_id: Optional[uuid.UUID] = None,
    company_id: Optional[uuid.UUID] = None,
    ai_consent: bool = False,
) -> dict[str, Any]:
    overview = await compute_user_readiness(
        db, user=user, role_id=role_id, company_id=company_id, persist_history=False
    )
    resolved_role_id = uuid.UUID(overview["role_id"])
    role_title = overview["role_title"]
    skill_details = overview["skill_readiness"]["skill_details"]

    # Real strengths & weaknesses from target-role skill details
    strengths = sorted(
        [s for s in skill_details if s["is_verified"] and (s["current_proficiency"] or 0) >= 60],
        key=lambda x: -(x["current_proficiency"] or 0),
    )[:6]
    weaknesses = sorted(
        [s for s in skill_details if s["gap"] > 0],
        key=lambda x: (-x["importance_weight"], -x["gap"]),
    )[:8]

    weakness_cards = []
    for w in weaknesses:
        if not w["is_verified"]:
            root_cause = "No verified assessment or interview evidence recorded yet."
            action = f"Take a practice test or mock interview covering {w['skill_name']}."
        elif (w["current_proficiency"] or 0) < 40:
            root_cause = "Foundational proficiency gap relative to target role expectation."
            action = f"Complete core learning modules and hands-on exercises for {w['skill_name']}."
        else:
            root_cause = f"Demonstrated at {round(w['current_proficiency'] or 0)}%, needing +{round(w['gap'])} pts to hit target."
            action = f"Build a targeted mini-project and run a focused revision drill on {w['skill_name']}."
        weakness_cards.append({
            **w,
            "root_cause": root_cause,
            "recommended_action": action,
        })

    # 2x2 Priority Matrix
    priority_matrix: dict[str, list[dict]] = {
        "quick_wins": [],
        "critical_investments": [],
        "maintain": [],
        "later_low_impact": [],
    }
    for s in skill_details:
        quad = _classify_priority_quadrant(s["gap"], s["importance_weight"])
        priority_matrix[quad].append({
            "skill_id": s["skill_id"],
            "skill_name": s["skill_name"],
            "current_proficiency": s["current_proficiency"],
            "target_proficiency": s["target_proficiency"],
            "gap": s["gap"],
            "importance_weight": s["importance_weight"],
            "estimated_hours": round(max(0.0, s["gap"]) * 0.45, 1),
        })

    # Concrete 7 / 14 / 30 Day Action Plans
    focus_pool = weaknesses if weaknesses else skill_details[:3]
    top_1 = focus_pool[0]["skill_name"] if len(focus_pool) > 0 else "core skills"
    top_2 = focus_pool[1]["skill_name"] if len(focus_pool) > 1 else top_1
    top_3 = focus_pool[2]["skill_name"] if len(focus_pool) > 2 else top_2
    action_plans = {
        "days_7": [
            f"Run a baseline readiness snapshot for {role_title} and review missing prerequisites.",
            f"Complete 2 focused study sessions on {top_1} (your highest-priority gap).",
            f"Take 1 targeted practice assessment covering {top_1} or {top_2} to verify skill level.",
        ],
        "days_14": [
            f"Raise demonstrated mastery in {top_1} and {top_2} with applied coding/practice drills.",
            f"Complete 1 AI mock interview emphasizing {role_title} technical trade-offs.",
            "Review weak evaluation feedback and update your active learning roadmap milestones.",
        ],
        "days_30": [
            f"Build and document 1 portfolio project integrating {top_1}, {top_2}, and {top_3}.",
            "Complete at least 2 follow-up practice tests and compare scores to your baseline.",
            f"Re-run Career Readiness & Scenario Projection to track progress toward {role_title}.",
        ],
    }

    # Matched Portfolio Projects from data/knowledge_base/roadmap_projects.json
    projects_raw = _load_roadmap_projects()
    needed_lower = {w["skill_name"].lower() for w in weaknesses} or {s["skill_name"].lower() for s in skill_details}
    matched_projects = []
    for p in projects_raw:
        p_skills = [str(sk).lower() for sk in p.get("skills", [])]
        overlap = len(set(p_skills) & needed_lower)
        role_match = role_title.lower() in str(p.get("role_title") or "").lower()
        if overlap > 0 or role_match:
            matched_projects.append({
                "project_id": p.get("project_id"),
                "title": p.get("title"),
                "role_title": p.get("role_title"),
                "difficulty": p.get("difficulty", "intermediate"),
                "estimated_hours": round(float(p.get("estimated_minutes") or 240) / 60.0, 1),
                "skills": p.get("skills", []),
                "description": p.get("description", ""),
                "match_score": overlap + (2 if role_match else 0),
            })
    matched_projects.sort(key=lambda x: x["match_score"], reverse=True)
    matched_projects = matched_projects[:5]

    # Matched Learning Resources from DB
    lr_rows = (
        await db.execute(select(LearningResource).limit(120))
    ).scalars().all()
    matched_resources = []
    for lr in lr_rows:
        title = getattr(lr, "title", "") or ""
        desc_text = getattr(lr, "description", "") or ""
        blob = f"{title} {desc_text}".lower()
        if any(sk in blob for sk in list(needed_lower)[:10]):
            matched_resources.append({
                "id": str(lr.id),
                "title": title,
                "resource_type": getattr(lr, "resource_type", "resource"),
                "url": getattr(lr, "url", None),
                "difficulty": getattr(lr, "difficulty", None),
            })
        if len(matched_resources) >= 8:
            break

    # Assessment & Interview Performance Intelligence
    tests = (
        await db.execute(
            select(PracticeTest)
            .where(PracticeTest.user_id == user.id)
            .order_by(desc(PracticeTest.created_at))
            .limit(10)
        )
    ).scalars().all()
    scored_tests = [t for t in tests if t.score is not None and t.status in ("submitted", "expired")]
    avg_test_score = round(sum(float(t.score) for t in scored_tests) / len(scored_tests), 2) if scored_tests else None

    interviews = (
        await db.execute(
            select(Interview)
            .where(Interview.user_id == user.id)
            .order_by(desc(Interview.created_at))
            .limit(10)
        )
    ).scalars().all()
    scored_ivs = [iv for iv in interviews if iv.overall_score is not None and iv.status in ("completed", "expired")]
    avg_iv_score = round(sum(float(iv.overall_score) * 10.0 for iv in scored_ivs) / len(scored_ivs), 2) if scored_ivs else None

    # Active Roadmap Summary
    roadmaps = (await db.execute(select(Roadmap).where(Roadmap.user_id == user.id))).scalars().all()
    rm_tasks_total = 0
    rm_tasks_done = 0
    if roadmaps:
        tasks = (await db.execute(select(RoadmapTask).where(RoadmapTask.roadmap_id.in_([r.id for r in roadmaps])))).scalars().all()
        rm_tasks_total = len(tasks)
        rm_tasks_done = sum(1 for t in tasks if getattr(t, "status", "") == "completed")

    # Alternative Career Paths + Historical Readiness
    alt_paths = [p for p in (await explore_career_paths(db, user=user)) if p["role_id"] != str(resolved_role_id)][:5]
    history_points = await list_readiness_history(db, user_id=user.id, role_id=resolved_role_id, limit=20)

    # Deterministic Executive Summary
    r_score = overview["readiness_score"]
    score_phrase = f"{r_score}%" if r_score is not None else "insufficient evidence"
    det_summary = (
        f"Your current preparation indicator for {role_title} is {score_phrase} "
        f"({overview['readiness_band'].replace('_', ' ')}) with {overview['confidence_score']}% evidence confidence "
        f"and {overview['preparation_progress']}% preparation progress. "
        f"You have {len(strengths)} verified strength(s) and {len(weaknesses)} skill gap(s) remaining; "
        f"focusing first on {top_1} offers the strongest immediate preparation impact."
    )
    executive_summary = {
        "source": "deterministic_engine",
        "headline": f"{role_title} Readiness Brief",
        "summary": det_summary,
        "key_takeaways": [
            f"Readiness score: {score_phrase} ({overview['evidence_coverage_pct']}% component coverage).",
            f"Assessments completed: {len(scored_tests)}" + (f" (avg {avg_test_score}%)" if avg_test_score is not None else ""),
            f"Mock interviews evaluated: {len(scored_ivs)}" + (f" (avg {avg_iv_score}%)" if avg_iv_score is not None else ""),
            f"Roadmap progress: {rm_tasks_done}/{rm_tasks_total} tasks completed." if rm_tasks_total else "No active learning roadmap created yet.",
        ],
        "ai_consent_used": False,
    }

    if ai_consent:
        try:
            from pydantic import BaseModel, Field
            from ai.llm_engine import get_llm_engine

            class ExecSummarySchema(BaseModel):
                headline: str
                summary: str
                key_takeaways: list[str] = Field(default_factory=list)

            engine = get_llm_engine()
            if engine.is_configured():
                res = await engine.generate_structured(
                    system_prompt=(
                        "You are TalentOrbit's Career Intelligence Analyst. Summarize the learner's readiness brief "
                        "concisely and objectively using only the provided JSON metrics. Never claim hiring probabilities."
                    ),
                    user_prompt=json.dumps({
                        "role_title": role_title,
                        "readiness_score": r_score,
                        "preparation_progress": overview["preparation_progress"],
                        "confidence_score": overview["confidence_score"],
                        "top_strengths": [s["skill_name"] for s in strengths[:4]],
                        "top_gaps": [w["skill_name"] for w in weaknesses[:4]],
                        "avg_test_score": avg_test_score,
                        "avg_interview_score": avg_iv_score,
                        "roadmap_tasks_done": rm_tasks_done,
                        "roadmap_tasks_total": rm_tasks_total,
                    }),
                    response_model=ExecSummarySchema,
                    schema_name="readiness_executive_summary_v1",
                )
                executive_summary = {
                    "source": "ai_groq",
                    "model_used": res.model_used,
                    "headline": res.parsed.headline,
                    "summary": res.parsed.summary,
                    "key_takeaways": res.parsed.key_takeaways[:5],
                    "ai_consent_used": True,
                }
        except Exception:
            executive_summary["fallback_reason"] = "AI provider unavailable; showing deterministic executive summary."

    return {
        "generated_at": _utc_now_iso(),
        "role_id": str(resolved_role_id),
        "role_title": role_title,
        "company": overview.get("company"),
        "scorecard": {
            "readiness_score": overview["readiness_score"],
            "preparation_progress": overview["preparation_progress"],
            "confidence_score": overview["confidence_score"],
            "confidence_band": overview["confidence_band"],
            "readiness_band": overview["readiness_band"],
            "evidence_coverage_pct": overview["evidence_coverage_pct"],
            "missing_skills_count": len(overview["skill_readiness"]["missing_skills"]),
            "skills_meeting_target": overview["skill_readiness"]["skills_meeting_target"],
            "total_required_skills": overview["skill_readiness"]["total_required_skills"],
        },
        "executive_summary": executive_summary,
        "components": overview["components"],
        "strengths": strengths,
        "weaknesses": weakness_cards,
        "priority_matrix": priority_matrix,
        "action_plans": action_plans,
        "recommended_projects": matched_projects,
        "recommended_resources": matched_resources,
        "performance_intelligence": {
            "assessments": {
                "completed_count": len(scored_tests),
                "average_score": avg_test_score,
                "recent": [
                    {
                        "id": str(t.id),
                        "title": getattr(t, "title", None) or "Practice Assessment",
                        "score": round(float(t.score), 2),
                        "created_at": t.created_at.isoformat() if t.created_at else None,
                    }
                    for t in scored_tests[:5]
                ],
            },
            "interviews": {
                "completed_count": len(scored_ivs),
                "average_score": avg_iv_score,
                "recent": [
                    {
                        "id": str(iv.id),
                        "title": getattr(iv, "target_role", None) or role_title,
                        "score": round(float(iv.overall_score) * 10.0, 2),
                        "created_at": iv.created_at.isoformat() if iv.created_at else None,
                    }
                    for iv in scored_ivs[:5]
                ],
            },
            "roadmap": {
                "roadmaps_count": len(roadmaps),
                "tasks_completed": rm_tasks_done,
                "tasks_total": rm_tasks_total,
            },
        },
        "alternative_paths": alt_paths,
        "history_points": list(reversed(history_points)),
        "disclaimer": overview["disclaimer"],
    }
