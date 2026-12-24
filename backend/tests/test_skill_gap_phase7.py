"""Phase 7 automated tests for Multi-Agent System, Scoring, Matching, Eligibility, Web Agent, and API."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from ai.agents.agent_orchestrator import SkillGapOrchestrator
from ai.agents.profile_agent import ProfileAgent
from ai.agents.recommendation_agent import RecommendationAgent
from ai.agents.skill_agent import SkillAgent
from ai.agents.web_agent import WebAgent
from ai.llm_engine import LLMError, LLMResult
from models.career_role import CareerRole, RoleSkillRequirement
from models.company import Company
from models.skill import Skill
from schemas.company_requirements import CompanyRequirementSnapshot
from schemas.skill_gap import (
    ProfileSnapshot,
    RecommendationLLMOutput,
    SkillRecordInput,
    SkillRecommendationItem,
)
from services.eligibility_service import evaluate_company_eligibility
from utils.source_validation import UnsafeURLError, validate_outbound_url


@pytest.mark.asyncio
async def test_worked_example_scoring_equals_59_17_percent():
    profile = ProfileSnapshot(
        user_id="u1",
        skills=[
            SkillRecordInput(name="Python", normalized_name="python", proficiency_level=0.80),
            SkillRecordInput(name="SQL", normalized_name="sql", proficiency_level=0.70),
            SkillRecordInput(name="FastAPI", normalized_name="fastapi", proficiency_level=0.40),
        ],
    )
    reqs = [
        {"name": "Python", "required_proficiency": 0.90, "importance_weight": 3.0, "is_mandatory": True},
        {"name": "SQL", "required_proficiency": 0.80, "importance_weight": 2.0, "is_mandatory": True},
        {"name": "FastAPI", "required_proficiency": 0.80, "importance_weight": 3.0, "is_mandatory": True},
        {"name": "Docker", "required_proficiency": 0.60, "importance_weight": 2.0, "is_mandatory": False},
    ]
    res = await SkillAgent().run({"profile": profile, "role_requirements": reqs})
    assert res.status == "completed"
    # Expected: 100 * (3*(0.8/0.9) + 2*(0.7/0.8) + 3*(0.4/0.8) + 2*0) / 10 = 59.17
    assert res.data["skill_alignment"] == pytest.approx(59.17, abs=0.01)
    assert res.data["evidence_coverage"] == pytest.approx(75.0, abs=0.01)


@pytest.mark.asyncio
async def test_skill_matching_separates_distinct_skills_and_handles_aliases():
    profile = ProfileSnapshot(
        user_id="u1",
        skills=[
            SkillRecordInput(name="ReactJS", normalized_name="reactjs", proficiency_level=0.8),
            SkillRecordInput(name="Java", normalized_name="java", proficiency_level=0.9),
            SkillRecordInput(name="C#", normalized_name="c#", proficiency_level=0.9),
            SkillRecordInput(name="MySQL", normalized_name="mysql", proficiency_level=0.9),
        ],
    )
    reqs = [
        {"name": "React.js", "required_proficiency": 0.8, "importance_weight": 1.0, "is_mandatory": True},
        {"name": "JavaScript", "required_proficiency": 0.8, "importance_weight": 1.0, "is_mandatory": True},
        {"name": "C", "required_proficiency": 0.8, "importance_weight": 1.0, "is_mandatory": True},
        {"name": "SQL", "required_proficiency": 0.8, "importance_weight": 1.0, "is_mandatory": True},
    ]
    res = await SkillAgent().run({"profile": profile, "role_requirements": reqs})
    by_name = {s.name: s for s in res.data["skills"]}
    assert by_name["React.js"].status == "sufficient"
    assert by_name["JavaScript"].status == "missing"
    assert by_name["C"].status == "missing"
    assert by_name["SQL"].status == "missing"


@pytest.mark.asyncio
async def test_profile_agent_flags_ambiguous_combined_skill_entry():
    user = SimpleNamespace(
        id="u1",
        degree="B.Tech",
        branch="IT",
        cgpa=8.35,
        graduation_year=2027,
        experience_years=0.0,
        career_interests=["Backend"],
        target_company_id=None,
        target_role_id=None,
    )
    combined = SimpleNamespace(
        id="us1",
        skill_id="s1",
        proficiency_level=0.7,
        source="manual",
        evidence_records=[],
        skill=SimpleNamespace(name="Python, Java, SQL", normalized_name="python, java, sql", category="Other"),
    )
    res = await ProfileAgent().run(
        {"user": user, "user_skills": [combined], "latest_resume_skills": [{"name": "Docker"}]}
    )
    snap: ProfileSnapshot = res.data
    assert snap.ambiguous_skill_entries == ["Python, Java, SQL"]
    assert snap.skills[0].is_ambiguous_combined is True
    assert snap.unsynchronized_resume_skills == ["Docker"]


@pytest.mark.asyncio
async def test_no_scorable_requirements_returns_none_not_zero():
    profile = ProfileSnapshot(user_id="u1", skills=[])
    res = await SkillAgent().run({"profile": profile, "role_requirements": []})
    assert res.data["skill_alignment"] is None
    assert res.status == "partial"


def test_eligibility_rules_and_unknown_handling():
    profile = ProfileSnapshot(user_id="u1", cgpa=6.5, branch="IT")

    # Met vs Not met
    pub_strict = CompanyRequirementSnapshot(
        company_name="Acme",
        minimum_cgpa=7.0,
        eligible_branches=["Information Technology", "CSE"],
    )
    ev = evaluate_company_eligibility(
        profile=profile, company_name="Acme", role_title="SDE", published=pub_strict
    )
    assert ev.status == "DOES_NOT_MEET_PUBLISHED_CRITERIA"
    by_name = {c.criterion_name: c.status for c in ev.criteria}
    assert by_name["Minimum CGPA"] == "NOT_MET"
    assert by_name["Academic Branch"] == "MET"

    # Unknown criteria never claim eligible
    ev_unk = evaluate_company_eligibility(
        profile=profile,
        company_name="Acme",
        role_title="SDE",
        published=CompanyRequirementSnapshot(company_name="Acme"),
    )
    assert ev_unk.status == "INSUFFICIENT_INFORMATION"

    # No company selected -> NOT_APPLICABLE
    ev_na = evaluate_company_eligibility(
        profile=profile, company_name=None, role_title="SDE", published=None
    )
    assert ev_na.status == "NOT_APPLICABLE"


def test_ssrf_validation_blocks_localhost_and_private_ips():
    with pytest.raises(UnsafeURLError):
        validate_outbound_url("http://127.0.0.1:8000/health", require_https=False)
    with pytest.raises(UnsafeURLError):
        validate_outbound_url("https://localhost/admin")
    with pytest.raises(UnsafeURLError):
        validate_outbound_url("https://192.168.1.10/careers")
    with pytest.raises(UnsafeURLError):
        validate_outbound_url("https://user:pass@careers.google.com")
    assert validate_outbound_url(
        "https://careers.google.com/jobs",
        allowed_domains={"google.com"},
    ) == "https://careers.google.com/jobs"
    with pytest.raises(UnsafeURLError):
        validate_outbound_url("https://evil.example.com", allowed_domains={"google.com"})


@pytest.mark.asyncio
async def test_recommendation_agent_strips_fake_citations_and_falls_back_on_error():
    fake_llm = AsyncMock()
    fake_llm.generate_structured.return_value = LLMResult(
        parsed=RecommendationLLMOutput(
            summary="Focus on Docker next.",
            recommendations=[
                SkillRecommendationItem(
                    skill_name="Docker",
                    recommendation_type="missing_skill",
                    explanation="Important for deployment.",
                    suggested_action="Containerize a small API.",
                    source_ids=["S1", "S999_FAKE"],
                )
            ],
            project_suggestions=["Dockerize FastAPI"],
        ),
        model_used="openai/gpt-oss-120b",
        latency_ms=300,
    )
    agent = RecommendationAgent(llm=fake_llm)
    res = await agent.run(
        {
            "include_ai_recommendations": True,
            "role_title": "Backend Developer",
            "skill_alignment": 59.17,
            "skills": [],
            "priority_skills": [],
            "sources": [{"source_ref": "S1", "source_type": "learning_resource", "title": "Docker Docs", "snippet": "Containers"}],
        }
    )
    assert res.status == "completed"
    assert res.data["recommendations"][0].source_ids == ["S1"]

    # Provider error -> rule-based fallback without throwing
    fake_llm.generate_structured.side_effect = LLMError("Down", status_code=503, error_code="AI_UNAVAILABLE")
    res_fb = await agent.run(
        {
            "include_ai_recommendations": True,
            "role_title": "Backend Developer",
            "skill_alignment": 59.17,
            "skills": [],
            "priority_skills": [],
            "sources": [],
        }
    )
    assert res_fb.status == "partial"
    assert res_fb.data["recommendation_status"] == "rule_based_fallback"


@pytest.mark.asyncio
async def test_skill_gap_api_lifecycle_and_cross_user_isolation(api_client, db_session):
    assert (await api_client.get("/skill-gap/options")).status_code == 401

    # Seed one role + skill requirement
    skill = Skill(name="Python", normalized_name="python", category="Programming Languages")
    role = CareerRole(title="Backend Developer", normalized_title="backend developer", category="Web")
    comp = Company(name="Acme Test", normalized_name="acme test", industry="Tech", website="https://example.com")
    db_session.add_all([skill, role, comp])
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
        json={"full_name": "User One", "email": "sg_u1@example.com", "password": "StrongPasswordOne!2026"},
    )
    u2 = await api_client.post(
        "/auth/register",
        json={"full_name": "User Two", "email": "sg_u2@example.com", "password": "StrongPasswordTwo!2026"},
    )
    h1 = {"Authorization": f"Bearer {u1.json()['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2.json()['access_token']}"}

    # Run role-only analysis (no resume required, no AI key required)
    created = await api_client.post(
        "/skill-gap/analyze",
        headers=h1,
        json={"role_id": str(role.id), "company_id": None, "include_ai_recommendations": False},
    )
    assert created.status_code == 201
    data = created.json()
    aid = data["analysis_id"]
    assert data["target_role"] == "Backend Developer"
    assert data["eligibility"]["status"] == "NOT_APPLICABLE"

    # Cross-user read & delete must return 404
    assert (await api_client.get(f"/skill-gap/{aid}", headers=h2)).status_code == 404
    assert (await api_client.delete(f"/skill-gap/{aid}", headers=h2)).status_code == 404

    # Owner can view latest, history, and delete
    assert (await api_client.get("/skill-gap/latest", headers=h1)).json()["analysis_id"] == aid
    assert len((await api_client.get("/skill-gap/history", headers=h1)).json()) == 1
    assert (await api_client.delete(f"/skill-gap/{aid}", headers=h1)).status_code == 204
