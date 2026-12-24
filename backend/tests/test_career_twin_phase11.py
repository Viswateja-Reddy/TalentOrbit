"""Comprehensive Phase 11 Career Twin automated backend tests."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_twin import SkillEvidence
from models.skill import Skill, UserSkill
from models.user import User
from utils.twin_decay import classify_freshness, compute_recency_weight
from utils.twin_priority import compute_improvement_priority
from utils.twin_scoring import (
    classify_confidence_band,
    compute_evidence_confidence,
    compute_proficiency_triple,
    compute_weighted_source_average,
    detect_ambiguous_combined_skill,
)
from utils.twin_velocity import classify_trend, compute_learning_velocity


async def _register(client: AsyncClient, prefix: str) -> tuple[dict, str]:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    r = await client.post(
        "/auth/register",
        json={"full_name": f"Twin {prefix}", "email": email, "password": "TalentOrbit!Phase11Pass"},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, email


# --- Pure Math Unit Tests ---

def test_worked_proficiency_example_exact():
    res = compute_proficiency_triple(
        self_reported_score=80.0,
        assessment_score=70.0,
        interview_score=60.0,
        project_score=None,
    )
    assert res["self_reported_score"] == 80.0
    assert res["demonstrated_score"] == 65.33
    assert res["estimated_score"] == 67.78
    assert res["is_demonstrated"] is True


def test_proficiency_edge_cases_and_zero_vs_null():
    none_res = compute_proficiency_triple()
    assert none_res["demonstrated_score"] is None
    assert none_res["estimated_score"] is None

    self_only = compute_proficiency_triple(self_reported_score=85.0)
    assert self_only["demonstrated_score"] is None
    assert self_only["estimated_score"] == 85.0

    zero_demo = compute_proficiency_triple(assessment_score=0.0)
    assert zero_demo["demonstrated_score"] == 0.0
    assert zero_demo["is_demonstrated"] is True

    avg = compute_weighted_source_average([
        {"score": 80.0, "recency_weight": 1.0, "quality_weight": 1.0},
        {"score": 60.0, "recency_weight": 0.5, "quality_weight": 1.0},
    ])
    assert avg == 73.33


def test_confidence_engine_and_unverified_self_only():
    unv = compute_evidence_confidence(
        independent_evidence_count=0,
        source_diversity_count=0,
        avg_recency_weight=0.0,
        avg_topic_coverage=0.0,
        avg_quality_weight=0.0,
        has_demonstrated_evidence=False,
    )
    assert unv["confidence_band"] == "very_low"
    assert "Unverified" in unv["status_label"]

    high = compute_evidence_confidence(
        independent_evidence_count=8,
        source_diversity_count=3,
        avg_recency_weight=0.95,
        avg_topic_coverage=0.9,
        avg_quality_weight=0.9,
        has_demonstrated_evidence=True,
    )
    assert high["confidence_score"] >= 75.0
    assert classify_confidence_band(high["confidence_score"]) in {"high", "very_high"}


def test_exponential_recency_decay_exact():
    assert compute_recency_weight(0, 180) == 1.0
    assert compute_recency_weight(180, 180) == 0.5
    assert compute_recency_weight(360, 180) == 0.25
    assert classify_freshness(None) == "never_demonstrated"
    assert classify_freshness(5, 180) == "recently_practiced"
    assert classify_freshness(400, 180) == "stale_evidence"


def test_learning_velocity_and_trends():
    assert compute_learning_velocity(50.0, 65.0, 21.0) == 5.0
    assert compute_learning_velocity(50.0, 65.0, 0.0) is None
    assert classify_trend([50.0, 65.0], 5.0) == "improving"
    assert classify_trend([70.0, 55.0], -5.0) == "declining"
    assert classify_trend([60.0]) == "recently_established"
    assert classify_trend([]) == "insufficient_history"


def test_ambiguous_combined_skill_detection_and_priority():
    assert detect_ambiguous_combined_skill("SQL, React, Java, DSA") == ["SQL", "React", "Java", "DSA"]
    assert detect_ambiguous_combined_skill("CI/CD") == []
    p = compute_improvement_priority(
        role_importance=0.9,
        demonstrated_score=45.0,
        estimated_score=50.0,
        confidence_score=80.0,
        freshness_status="active",
    )
    assert p["priority_band"] in {"medium", "high", "critical"}


# --- API & Persistence Integration Tests ---

@pytest.mark.asyncio
async def test_career_twin_sync_explanation_snapshots_exports_and_isolation(
    api_client: AsyncClient,
    db_session: AsyncSession,
):
    h1, email1 = await _register(api_client, "ct1")
    h2, _ = await _register(api_client, "ct2")
    user1 = (await db_session.execute(select(User).where(User.email == email1))).scalar_one()

    sk = Skill(name="Python", normalized_name=f"python_{uuid.uuid4().hex[:4]}", category="Programming Languages")
    db_session.add(sk)
    await db_session.flush()
    us = UserSkill(user_id=user1.id, skill_id=sk.id, proficiency_level=0.80, source="manual")
    db_session.add(us)
    await db_session.flush()
    db_session.add(
        SkillEvidence(
            user_skill_id=us.id,
            evidence_type="assessment",
            previous_proficiency=0.80,
            evidence_score=0.70,
            updated_proficiency=0.80,
            evidence_weight=0.8,
            questions_attempted=10,
            total_assigned_questions=10,
            evidence_eligible=True,
        )
    )
    db_session.add(
        SkillEvidence(
            user_skill_id=us.id,
            evidence_type="interview",
            previous_proficiency=0.80,
            evidence_score=0.60,
            updated_proficiency=0.80,
            evidence_weight=0.8,
            questions_attempted=5,
            total_assigned_questions=5,
            evidence_eligible=True,
        )
    )
    await db_session.commit()

    # Refresh & verify overview
    ref = await api_client.post("/career-twin/refresh", headers=h1)
    assert ref.status_code == 200
    assert ref.json()["skills_processed"] == 1

    # Self-reported rating in user_skills MUST NOT be overwritten
    await db_session.refresh(us)
    assert us.proficiency_level == 0.80

    ov = await api_client.get("/career-twin/overview", headers=h1)
    assert ov.status_code == 200
    assert ov.json()["metrics"]["demonstrated_skills"] == 1

    # Explanation endpoint
    exp = await api_client.get(f"/career-twin/skills/{sk.id}/explanation", headers=h1)
    assert exp.status_code == 200
    body = exp.json()
    assert body["self_reported_score"] == 80.0
    assert body["demonstrated_score"] == 65.33
    assert body["estimated_score"] == 67.78

    # Cross-user isolation
    other_exp = await api_client.get(f"/career-twin/skills/{sk.id}/explanation", headers=h2)
    assert other_exp.status_code == 404

    # Snapshot + compare
    s1 = await api_client.post("/career-twin/snapshots", headers=h1)
    assert s1.status_code == 200
    snaps = await api_client.get("/career-twin/snapshots", headers=h1)
    assert snaps.status_code == 200 and snaps.json()["total"] >= 2
    ids = [s["id"] for s in snaps.json()["snapshots"][:2]]
    cmp_r = await api_client.post(
        "/career-twin/compare",
        headers=h1,
        json={"snapshot_id_a": ids[1], "snapshot_id_b": ids[0]},
    )
    assert cmp_r.status_code == 200 and "skill_diffs" in cmp_r.json()

    # Insights consent gate + deterministic fallback
    denied = await api_client.post(
        "/career-twin/insights/generate",
        headers=h1,
        json={"use_ai": True, "ai_consent": False},
    )
    assert denied.status_code == 400
    det = await api_client.post(
        "/career-twin/insights/generate",
        headers=h1,
        json={"use_ai": False, "ai_consent": False},
    )
    assert det.status_code == 200 and det.json()["source"] == "deterministic"

    # CSV & JSON exports
    csv_r = await api_client.get("/career-twin/export/csv", headers=h1)
    assert csv_r.status_code == 200 and "Python" in csv_r.text
    json_r = await api_client.get("/career-twin/export/json", headers=h1)
    assert json_r.status_code == 200 and len(json_r.json()["skills"]) == 1

    # Evidence Center & Timeline & Analytics
    ev_r = await api_client.get("/career-twin/evidence", headers=h1)
    assert ev_r.status_code == 200 and ev_r.json()["total"] == 2
    an_r = await api_client.get("/career-twin/analytics", headers=h1)
    assert an_r.status_code == 200 and len(an_r.json()["comparison_bars"]) == 1
    tl_r = await api_client.get("/career-twin/timeline", headers=h1)
    assert tl_r.status_code == 200
