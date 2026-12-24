"""Phase 8 automated tests: prerequisite DAG, capacity math, progress, adaptation, AI fallback & API isolation."""

from datetime import date
from unittest.mock import AsyncMock

import pytest

from ai.agents.roadmap_agent import RoadmapAgent
from ai.llm_engine import LLMError
from models.career_role import CareerRole, RoleSkillRequirement
from models.skill import Skill
from schemas.roadmap import RoadmapScheduleConfig
from services.roadmap_scheduling_service import build_deterministic_plan
from utils.prerequisite_graph import PrerequisiteGraphError, topological_sort_with_priority
from utils.workload_estimator import (
    compute_capacity_minutes,
    compute_effort_weighted_progress,
    compute_end_date_for_weeks,
)


def test_capacity_scenarios_match_exact_math():
    start = date(2027, 1, 4)  # Monday

    # Scenario 1: 8 weeks, Mon-Fri, 120 min/day -> 40 days, 4,800 min
    c1 = compute_capacity_minutes(
        start_date=start,
        end_date=compute_end_date_for_weeks(start, 8),
        study_days=["monday", "tuesday", "wednesday", "thursday", "friday"],
        daily_minutes=120,
    )
    assert c1["available_study_days"] == 40
    assert c1["total_available_minutes"] == 4800

    # Scenario 2: 12 weeks, Mon-Sat, 90 min/day -> 108 hours (6480 min)
    c2 = compute_capacity_minutes(
        start_date=start,
        end_date=compute_end_date_for_weeks(start, 12),
        study_days=["monday", "tuesday", "wednesday", "thursday", "friday", "saturday"],
        daily_minutes=90,
    )
    assert c2["total_available_minutes"] == 108 * 60

    # Scenario 3: 6 weeks, Sat-Sun, 120 min/day -> 24 hours (1440 min)
    c3 = compute_capacity_minutes(
        start_date=start,
        end_date=compute_end_date_for_weeks(start, 6),
        study_days=["saturday", "sunday"],
        daily_minutes=120,
    )
    assert c3["total_available_minutes"] == 24 * 60

    # Scenario 4: 2 weeks, 3 days/week, 30 min/day -> 3 hours (180 min)
    c4 = compute_capacity_minutes(
        start_date=start,
        end_date=compute_end_date_for_weeks(start, 2),
        study_days=["monday", "wednesday", "friday"],
        daily_minutes=30,
    )
    assert c4["total_available_minutes"] == 180


def test_effort_weighted_progress_example_equals_30_percent():
    tasks = [
        {"duration_minutes": 30, "status": "completed", "is_required": True},
        {"duration_minutes": 60, "status": "completed", "is_required": True},
        {"duration_minutes": 90, "status": "pending", "is_required": True},
        {"duration_minutes": 120, "status": "pending", "is_required": True},
    ]
    prog = compute_effort_weighted_progress(tasks)
    assert prog["total_planned_minutes"] == 300
    assert prog["completed_planned_minutes"] == 90
    assert prog["progress_percentage"] == pytest.approx(30.0)
    assert prog["task_count_percentage"] == pytest.approx(50.0)


def test_prerequisite_dag_orders_correctly_and_detects_cycles():
    order = topological_sort_with_priority(
        ["fastapi", "python", "http"],
        {"fastapi": ["python", "http"], "python": [], "http": []},
        {"fastapi": 10.0, "python": 2.0, "http": 1.0},
    )
    assert order.index("python") < order.index("fastapi")
    assert order.index("http") < order.index("fastapi")

    with pytest.raises(PrerequisiteGraphError):
        topological_sort_with_priority(
            ["a", "b"],
            {"a": ["b"], "b": ["a"]},
        )


def test_insufficient_capacity_reports_shortfall_and_deferred_topics():
    cfg = RoadmapScheduleConfig(
        analysis_id="00000000-0000-0000-0000-000000000001",
        start_date=date(2027, 1, 4),
        duration_weeks=2,
        daily_minutes=30,
        study_days=["monday", "wednesday", "friday"],
    )
    plan = build_deterministic_plan(
        config=cfg,
        role_title="Backend Developer",
        company_name=None,
        skill_evaluations=[
            {"name": "Python", "requirement_type": "required", "status": "missing", "target_proficiency": 0.8, "priority_score": 2.0},
            {"name": "REST APIs", "requirement_type": "required", "status": "missing", "target_proficiency": 0.8, "priority_score": 1.8},
            {"name": "Docker", "requirement_type": "recommended", "status": "missing", "target_proficiency": 0.7, "priority_score": 1.0},
        ],
        catalog_resources=[],
    )
    assert plan["total_available_minutes"] == 180
    assert plan["feasible"] is False
    assert plan["shortfall_minutes"] > 0
    assert len(plan["deferred_topics"]) > 0
    # Daily ceiling never exceeded
    by_date: dict[date, int] = {}
    for t in plan["tasks"]:
        by_date[t["scheduled_date"]] = by_date.get(t["scheduled_date"], 0) + t["duration_minutes"]
    assert all(m <= 30 for m in by_date.values())


@pytest.mark.asyncio
async def test_roadmap_agent_falls_back_cleanly_when_groq_fails():
    fake_llm = AsyncMock()
    fake_llm.generate_structured.side_effect = LLMError("Provider down", status_code=503, error_code="AI_UNAVAILABLE")
    agent = RoadmapAgent(llm=fake_llm)
    cfg = RoadmapScheduleConfig(
        analysis_id="00000000-0000-0000-0000-000000000001",
        start_date=date(2027, 1, 4),
        duration_weeks=4,
        daily_minutes=90,
        include_ai_enrichment=True,
    )
    res = await agent.run(
        {
            "config": cfg,
            "role_title": "Python Developer",
            "skill_evaluations": [
                {"name": "Python", "requirement_type": "required", "status": "missing", "target_proficiency": 0.8, "priority_score": 2.0}
            ],
            "catalog_resources": [],
        }
    )
    assert res.status == "partial"
    assert res.data["ai_enrichment_status"] == "failed"
    assert len(res.data["tasks"]) >= 1


@pytest.mark.asyncio
async def test_roadmap_api_lifecycle_adaptation_and_user_isolation(api_client, db_session):
    assert (await api_client.get("/roadmaps/options")).status_code == 401
    assert (await api_client.get("/roadmaps/active")).status_code == 401

    skill = Skill(name="Python", normalized_name="python", category="Programming Languages")
    role = CareerRole(title="Python Developer", normalized_title="python developer", category="Backend")
    db_session.add_all([skill, role])
    await db_session.flush()
    db_session.add(
        RoleSkillRequirement(
            role_id=role.id,
            skill_id=skill.id,
            required_proficiency=0.8,
            importance_weight=2.0,
            is_mandatory=True,
        )
    )
    await db_session.commit()

    u1 = await api_client.post(
        "/auth/register",
        json={"full_name": "Roadmap User One", "email": "rm_u1@example.com", "password": "StrongRoadmapPass!2026"},
    )
    u2 = await api_client.post(
        "/auth/register",
        json={"full_name": "Roadmap User Two", "email": "rm_u2@example.com", "password": "StrongRoadmapPass!2026"},
    )
    h1 = {"Authorization": f"Bearer {u1.json()['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2.json()['access_token']}"}

    # First create an analysis for u1
    analysis_res = await api_client.post(
        "/skill-gap/analyze",
        headers=h1,
        json={"role_id": str(role.id)},
    )
    assert analysis_res.status_code == 201
    analysis_id = analysis_res.json()["analysis_id"]

    # u2 must not be able to generate a roadmap from u1's analysis
    stolen = await api_client.post(
        "/roadmaps/generate",
        headers=h2,
        json={"analysis_id": analysis_id, "start_date": "2027-01-04", "duration_weeks": 4, "daily_minutes": 60},
    )
    assert stolen.status_code == 404

    # u1 generates roadmap
    gen = await api_client.post(
        "/roadmaps/generate",
        headers=h1,
        json={
            "analysis_id": analysis_id,
            "start_date": "2027-01-04",
            "duration_weeks": 4,
            "daily_minutes": 90,
            "study_days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
        },
    )
    assert gen.status_code == 201
    rm = gen.json()
    rid = rm["roadmap_id"]
    first_task = rm["weeks"][0]["tasks"][0]
    tid = first_task["id"]

    # Complete task with notes & actual minutes
    done_res = await api_client.patch(
        f"/roadmaps/{rid}/tasks/{tid}",
        headers=h1,
        json={"status": "completed", "notes": "Finished core notes", "actual_minutes_spent": 75},
    )
    assert done_res.status_code == 200
    assert done_res.json()["progress"]["completed_required_tasks"] == 1
    assert done_res.json()["progress"]["actual_logged_minutes"] == 75

    # Cross-user access & delete blocked
    assert (await api_client.get(f"/roadmaps/{rid}", headers=h2)).status_code == 404
    assert (await api_client.delete(f"/roadmaps/{rid}", headers=h2)).status_code == 404

    # Adapt preview & apply preserving completed work
    pv = await api_client.post(
        f"/roadmaps/{rid}/adapt-preview",
        headers=h1,
        json={"reason": "less_time", "daily_minutes": 60, "duration_weeks": 6},
    )
    assert pv.status_code == 200
    assert pv.json()["completed_tasks_preserved"] == 1

    adapted = await api_client.post(
        f"/roadmaps/{rid}/adapt",
        headers=h1,
        json={"reason": "less_time", "daily_minutes": 60, "duration_weeks": 6},
    )
    assert adapted.status_code == 200
    assert adapted.json()["current_version"] == 2
    assert adapted.json()["progress"]["completed_required_tasks"] == 1

    # Pause, resume, versions, delete
    assert (await api_client.post(f"/roadmaps/{rid}/pause", headers=h1)).json()["status"] == "paused"
    assert (await api_client.post(f"/roadmaps/{rid}/resume", headers=h1)).json()["status"] == "active"
    assert len((await api_client.get(f"/roadmaps/{rid}/versions", headers=h1)).json()) == 2
    assert (await api_client.delete(f"/roadmaps/{rid}", headers=h1)).status_code == 204
