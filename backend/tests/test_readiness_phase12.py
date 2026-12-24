"""Comprehensive Phase 12 Career Readiness & Scenario Simulation tests."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_role import CareerRole, RoleSkillRequirement
from models.company import Company
from models.skill import Skill, UserSkill
from models.user import User
from utils.readiness_scoring import (
    READINESS_COMPONENT_WEIGHTS,
    classify_confidence_band,
    classify_readiness_band,
    compute_preparation_progress,
    compute_readiness_confidence,
    compute_role_skill_readiness,
    compute_transition_overlap,
    compute_weighted_readiness,
)
from utils.scenario_projection import (
    LEARNING_STRATEGIES,
    compute_skill_sensitivity,
    compute_study_capacity,
    project_skill_gain,
    simulate_strategy_outcome,
    validate_custom_allocation,
)


async def _register(client: AsyncClient, prefix: str) -> tuple[dict, str]:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    r = await client.post(
        "/auth/register",
        json={"full_name": f"Phase12 {prefix}", "email": email, "password": "TalentOrbit!Phase12Pass"},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, email


# --- Pure Mathematical Unit Tests ---

def test_exact_worked_readiness_example_75_00():
    assert abs(sum(READINESS_COMPONENT_WEIGHTS.values()) - 1.0) < 1e-6
    res = compute_weighted_readiness({
        "skills": 75.0,
        "assessments": 80.0,
        "interviews": 70.0,
        "roadmap": 60.0,
        "projects": 85.0,
        "consistency": 90.0,
    })
    assert res["observed_readiness_score"] == 75.0
    assert res["evidence_supported_contribution"] == 75.0
    assert res["evidence_coverage_pct"] == 100.0


def test_exact_worked_role_skill_readiness_74_57():
    res = compute_role_skill_readiness([
        {"skill_id": "py", "skill_name": "Python", "target_proficiency": 80, "importance_weight": 1.0, "current_proficiency": 70},
        {"skill_id": "sql", "skill_name": "SQL", "target_proficiency": 75, "importance_weight": 0.8, "current_proficiency": 60},
        {"skill_id": "dk", "skill_name": "Docker", "target_proficiency": 50, "importance_weight": 0.5, "current_proficiency": 20},
    ])
    assert res["score"] == 74.57
    assert res["evaluated_only_score"] == 74.57
    assert res["coverage_pct"] == 100.0


def test_target_saturation_and_missing_data_handling():
    res = compute_role_skill_readiness([
        {"skill_id": "py", "skill_name": "Python", "target_proficiency": 60, "importance_weight": 1.0, "current_proficiency": 100},
        {"skill_id": "sql", "skill_name": "SQL", "target_proficiency": 80, "importance_weight": 1.0, "current_proficiency": None},
    ])
    assert res["score"] == 50.0  # Python saturates at 1.0; cannot compensate missing SQL
    assert res["evaluated_only_score"] == 100.0
    assert res["missing_skills"] == ["SQL"]

    # Unavailable components do NOT become zero in conditional estimate
    wr = compute_weighted_readiness({"skills": 80.0, "assessments": None, "interviews": None, "roadmap": None, "projects": None, "consistency": None})
    assert wr["observed_readiness_score"] == 80.0
    assert wr["evidence_supported_contribution"] == 36.0


def test_bands_preparation_and_transition_overlap():
    assert classify_confidence_band(95) == "very_high"
    assert classify_confidence_band(80) == "high"
    assert classify_confidence_band(60) == "moderate"
    assert classify_confidence_band(35) == "low"
    assert classify_confidence_band(10) == "very_low"
    assert classify_readiness_band(90, 10) == "insufficient_evidence"
    assert classify_readiness_band(88, 80) == "strong_preparation"

    prep = compute_preparation_progress(roadmap_effort_pct=100, topic_coverage_pct=100, milestone_pct=100, assessment_coverage_pct=50, interview_coverage_pct=50)
    assert prep["preparation_progress_score"] == 85.0

    ov = compute_transition_overlap(
        [{"skill_id": "a", "skill_name": "Python", "importance_weight": 1.0}],
        [
            {"skill_id": "a", "skill_name": "Python", "importance_weight": 1.0, "target_proficiency": 80},
            {"skill_id": "b", "skill_name": "PyTorch", "importance_weight": 1.0, "target_proficiency": 70},
        ],
        {"a": 75.0},
    )
    assert ov["weighted_overlap_pct"] == 50.0
    assert ov["shared_count"] == 1 and ov["additional_count"] == 1


def test_scenario_projection_capacity_and_zero_hour_proof():
    cap = compute_study_capacity(12, 5, 120, pace_buffer_ratio=0.15)
    assert cap["total_minutes"] == 7200 and cap["total_hours"] == 120.0
    assert project_skill_gain(60.0, 90.0, 0.0) == 60.0
    assert project_skill_gain(60.0, 90.0, 15.0) > 60.0

    with pytest.raises(ValueError):
        validate_custom_allocation({"foundations": 50, "practice": 10})
    assert sum(validate_custom_allocation({"foundations": 50, "practice": 50}).values()) == 100.0

    reqs = [
        {"skill_id": "py", "skill_name": "Python", "target_proficiency": 80, "importance_weight": 1.0, "current_proficiency": 40},
        {"skill_id": "sql", "skill_name": "SQL", "target_proficiency": 75, "importance_weight": 0.5, "current_proficiency": 60},
    ]
    assert len(LEARNING_STRATEGIES) == 6
    out = simulate_strategy_outcome(requirements=reqs, strategy_id="high_impact", usable_hours=40)
    assert out["projected_score"] >= out["baseline_score"]
    assert reqs[0]["current_proficiency"] == 40  # Strict immutability

    impacts = compute_skill_sensitivity(reqs)
    assert impacts[0]["skill_name"] == "Python"
    assert impacts[0]["delta_to_target"] > impacts[1]["delta_to_target"]


# --- API & Isolation Integration Tests ---

@pytest.mark.asyncio
async def test_readiness_and_scenarios_end_to_end_and_isolation(
    api_client: AsyncClient,
    db_session: AsyncSession,
):
    h1, email1 = await _register(api_client, "rd1")
    h2, _ = await _register(api_client, "rd2")
    user1 = (await db_session.execute(select(User).where(User.email == email1))).scalar_one()

    role1 = CareerRole(title="Backend Engineer P12", normalized_title=f"backend_p12_{uuid.uuid4().hex[:5]}")
    role2 = CareerRole(title="AI Engineer P12", normalized_title=f"ai_p12_{uuid.uuid4().hex[:5]}")
    sk_py = Skill(name="Python", normalized_name=f"py_{uuid.uuid4().hex[:5]}", category="Programming Languages")
    sk_sql = Skill(name="SQL", normalized_name=f"sql_{uuid.uuid4().hex[:5]}", category="Databases")
    comp = Company(name=f"OrbitCorp {uuid.uuid4().hex[:5]}", normalized_name=f"orbit_{uuid.uuid4().hex[:5]}", industry="Tech")
    db_session.add_all([role1, role2, sk_py, sk_sql, comp])
    await db_session.flush()

    db_session.add_all([
        RoleSkillRequirement(role_id=role1.id, skill_id=sk_py.id, required_proficiency=0.8, importance_weight=1.0),
        RoleSkillRequirement(role_id=role1.id, skill_id=sk_sql.id, required_proficiency=0.75, importance_weight=0.8),
        RoleSkillRequirement(role_id=role2.id, skill_id=sk_py.id, required_proficiency=0.85, importance_weight=1.0),
    ])
    us = UserSkill(user_id=user1.id, skill_id=sk_py.id, proficiency_level=0.50, source="manual")
    db_session.add(us)
    await db_session.commit()

    # Options, Overview, Career Paths, Transition
    opt_r = await api_client.get("/readiness/options", headers=h1)
    assert opt_r.status_code == 200 and len(opt_r.json()["roles"]) >= 2

    ov_r = await api_client.get(f"/readiness/overview?role_id={role1.id}&company_id={comp.id}", headers=h1)
    assert ov_r.status_code == 200
    assert ov_r.json()["company"]["has_verified_mapping"] is False  # Honest fallback

    cp_r = await api_client.get("/readiness/career-paths", headers=h1)
    assert cp_r.status_code == 200 and cp_r.json()["total"] >= 2

    tr_r = await api_client.post(
        "/readiness/career-paths/transition",
        headers=h1,
        json={"current_role_id": str(role1.id), "target_role_id": str(role2.id)},
    )
    assert tr_r.status_code == 200 and tr_r.json()["weighted_overlap_pct"] == 100.0

    # Simulation preview & strategies compare MUST NOT modify UserSkill
    prev_r = await api_client.post(
        "/scenarios/preview",
        headers=h1,
        json={
            "role_id": str(role1.id),
            "skill_overrides": {str(sk_py.id): 95.0},
            "duration_weeks": 12,
            "study_days_per_week": 5,
            "daily_minutes": 90,
            "strategy_id": "high_impact",
        },
    )
    assert prev_r.status_code == 200
    assert prev_r.json()["mode"] == "simulation_only"
    await db_session.refresh(us)
    assert us.proficiency_level == 0.50  # Strictly unchanged!

    strat_r = await api_client.post(
        "/scenarios/strategies/compare",
        headers=h1,
        json={"role_id": str(role1.id), "duration_weeks": 8, "study_days_per_week": 5, "daily_minutes": 60},
    )
    assert strat_r.status_code == 200 and len(strat_r.json()["strategies"]) == 6

    # Save, Duplicate, Cross-user Isolation, Delete
    save_r = await api_client.post(
        "/scenarios",
        headers=h1,
        json={
            "scenario_name": "Backend 12w Sprint",
            "role_id": str(role1.id),
            "skill_overrides": {str(sk_py.id): 90.0},
            "duration_weeks": 12,
            "study_days_per_week": 5,
            "daily_minutes": 90,
            "strategy_id": "balanced",
        },
    )
    assert save_r.status_code == 201
    sid = save_r.json()["id"]

    # User 2 cannot see or delete User 1's scenario
    assert (await api_client.get("/scenarios", headers=h2)).json()["scenarios"] == []
    assert (await api_client.delete(f"/scenarios/{sid}", headers=h2)).status_code == 404

    dup_r = await api_client.post(f"/scenarios/{sid}/duplicate", headers=h1)
    assert dup_r.status_code == 201 and "(Copy 1)" in dup_r.json()["scenario_name"]

    assert (await api_client.delete(f"/scenarios/{sid}", headers=h1)).status_code == 200
    assert (await api_client.delete(f"/scenarios/{dup_r.json()['id']}", headers=h1)).status_code == 200
