"""Comprehensive Phase 9 automated tests (isolated test database, mocked AI)."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from models.career_twin import SkillEvidence
from models.practice_test import PracticeTest, PracticeTestQuestion
from models.skill import Skill, UserSkill
from services.assessment_question_bank_service import load_question_bank
from services.assessment_scoring_service import evaluate_assessment
from utils.assessment_validator import validate_mcq_dict


async def _register_and_login(client: AsyncClient, email: str, password: str = "TalentOrbit!Phase9Pass"):
    reg = await client.post(
        "/auth/register",
        json={"full_name": "Phase9 Tester", "email": email, "password": password},
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_question_bank_loads_and_covers_all_112_skills():
    bank = load_question_bank()
    assert len(bank) >= 400
    skills = {q["skill"] for q in bank}
    assert len(skills) == 112


def test_validator_rejects_bad_mcqs_and_hallucinated_citations():
    bad_opts = {
        "question": "Which option is valid here?",
        "options": [
            {"id": "a", "text": "Same"},
            {"id": "b", "text": "Same"},
            {"id": "c", "text": "Other"},
            {"id": "d", "text": "Final"},
        ],
        "correct_option_id": "a",
        "explanation": "Explained.",
    }
    ok, _ = validate_mcq_dict(bad_opts)
    assert not ok

    bad_cite = {
        "question": "What does Python return by default when no return statement executes?",
        "options": [
            {"id": "a", "text": "0"},
            {"id": "b", "text": "None"},
            {"id": "c", "text": "False"},
            {"id": "d", "text": "Empty"},
        ],
        "correct_option_id": "b",
        "explanation": "Returns None.",
        "source_references": ["fake-doc-999"],
    }
    ok2, reason2 = validate_mcq_dict(bad_cite, allowed_source_refs=["real-doc-1"])
    assert not ok2 and "citation" in (reason2 or "").lower()


@pytest.mark.asyncio
async def test_assessment_lifecycle_answer_privacy_and_idempotency(api_client: AsyncClient):
    headers = await _register_and_login(api_client, "p9_lifecycle@example.com")
    client = api_client

    # Preview insufficient inventory for single 15-question skill requesting count=50
    prev = await client.post(
        "/assessments/preview",
        headers=headers,
        json={"assessment_mode": "skill", "skills": ["Docker"], "question_count": 50},
    )
    assert prev.status_code == 200
    assert prev.json()["insufficient_inventory"] is True
    assert prev.json()["available_question_count"] == 15

    # Generate valid 5-question Python assessment
    gen = await client.post(
        "/assessments/generate",
        headers=headers,
        json={
            "assessment_mode": "skill",
            "skills": ["Python"],
            "question_count": 5,
            "difficulty": "mixed",
            "is_timed": True,
            "time_limit_minutes": 10,
        },
    )
    assert gen.status_code == 201, gen.text
    session_data = gen.json()
    aid = session_data["id"]

    # CRITICAL SECURITY CHECK: no answer keys or explanations in active session payload
    forbidden_keys = {"correct_option_id", "correct_answer", "explanation", "is_correct", "answer_key"}
    for q in session_data["questions"]:
        assert not (forbidden_keys & set(q.keys()))

    # Review endpoint must refuse before submission
    rev_early = await client.get(f"/assessments/{aid}/review", headers=headers)
    assert rev_early.status_code == 403

    # Start timer
    started = await client.post(f"/assessments/{aid}/start", headers=headers)
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"
    assert started.json()["remaining_seconds"] is not None

    # Save, change, clear, and mark for review
    q0 = started.json()["questions"][0]["id"]
    q1 = started.json()["questions"][1]["id"]
    s1 = await client.put(f"/assessments/{aid}/responses/{q0}", headers=headers, json={"selected_option_id": "a"})
    assert s1.status_code == 200 and s1.json()["answered_count"] == 1
    s2 = await client.put(f"/assessments/{aid}/responses/{q0}", headers=headers, json={"clear": True})
    assert s2.status_code == 200 and s2.json()["answered_count"] == 0
    s3 = await client.put(f"/assessments/{aid}/responses/{q1}", headers=headers, json={"selected_option_id": "b"})
    assert s3.status_code == 200 and s3.json()["answered_count"] == 1
    mk = await client.patch(f"/assessments/{aid}/review/{q1}", headers=headers, json={"marked_for_review": True})
    assert mk.status_code == 200 and mk.json()["marked_for_review"] is True

    # Invalid option rejected
    bad_opt = await client.put(f"/assessments/{aid}/responses/{q1}", headers=headers, json={"selected_option_id": "z"})
    assert bad_opt.status_code == 422

    # Submit & verify idempotency
    sub1 = await client.post(f"/assessments/{aid}/submit", headers=headers)
    assert sub1.status_code == 200
    sub2 = await client.post(f"/assessments/{aid}/submit", headers=headers)
    assert sub2.status_code == 200
    assert sub1.json()["score"] == sub2.json()["score"]
    assert sub1.json()["submitted_at"] == sub2.json()["submitted_at"]

    # Answers cannot be modified after submission
    after_edit = await client.put(f"/assessments/{aid}/responses/{q1}", headers=headers, json={"selected_option_id": "c"})
    assert after_edit.status_code == 409

    # Review now exposes answer keys & explanations
    rev = await client.get(f"/assessments/{aid}/review", headers=headers)
    assert rev.status_code == 200
    assert all("correct_option_id" in q and "explanation" in q for q in rev.json()["questions"])

    # Retry incorrect creates revision assessment that does NOT count for evidence
    retry = await client.post(f"/assessments/{aid}/retry-incorrect", headers=headers)
    assert retry.status_code == 201
    assert retry.json()["assessment_mode"] == "retry_incorrect"


@pytest.mark.asyncio
async def test_cross_user_authorization_isolation(api_client: AsyncClient):
    client = api_client
    h1 = await _register_and_login(client, "p9_owner@example.com")
    h2 = await _register_and_login(client, "p9_other@example.com")

    gen = await client.post(
        "/assessments/generate",
        headers=h1,
        json={"assessment_mode": "skill", "skills": ["SQL"], "question_count": 5},
    )
    aid = gen.json()["id"]
    q0 = gen.json()["questions"][0]["id"]

    assert (await client.get(f"/assessments/{aid}", headers=h2)).status_code == 404
    assert (await client.get(f"/assessments/{aid}/session", headers=h2)).status_code == 404
    assert (await client.put(f"/assessments/{aid}/responses/{q0}", headers=h2, json={"selected_option_id": "a"})).status_code == 404
    assert (await client.post(f"/assessments/{aid}/submit", headers=h2)).status_code == 404
    assert (await client.get(f"/assessments/{aid}/results", headers=h2)).status_code == 404
    assert (await client.get(f"/assessments/{aid}/review", headers=h2)).status_code == 404


@pytest.mark.asyncio
async def test_timed_auto_expiration_and_evidence_preserves_self_rating(api_client: AsyncClient, db_session):
    client = api_client
    headers = await _register_and_login(client, "p9_evidence@example.com")
    # Set manual self-rating of Python = 90%
    put_sk = await client.put("/users/me/skills", headers=headers, json={"skills": [{"name": "Python", "proficiency_level": 0.9}]})
    assert put_sk.status_code == 200, put_sk.text

    gen = await client.post(
        "/assessments/generate",
        headers=headers,
        json={"assessment_mode": "skill", "skills": ["Python"], "question_count": 5, "is_timed": True, "time_limit_minutes": 5},
    )
    aid = gen.json()["id"]
    await client.post(f"/assessments/{aid}/start", headers=headers)
    q0 = gen.json()["questions"][0]["id"]
    await client.put(f"/assessments/{aid}/responses/{q0}", headers=headers, json={"selected_option_id": "a"})

    # Simulate expiry on server timestamp directly (controlled clock test)
    import uuid as _uuid
    t_row = (await db_session.execute(select(PracticeTest).where(PracticeTest.id == _uuid.UUID(aid)))).scalar_one()
    t_row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    await db_session.commit()

    # Next access auto-finalizes as expired
    sess = await client.get(f"/assessments/{aid}/session", headers=headers)
    assert sess.status_code == 200
    assert sess.json()["status"] == "expired"

    # Verify original manual self-rating of 0.9 is PRESERVED and NOT overwritten!
    skills_resp = await client.get("/users/me/skills", headers=headers)
    py_skill = next(s for s in skills_resp.json() if s["name"] == "Python")
    assert py_skill["proficiency_level"] == 0.9
    assert py_skill["source"] == "manual"


@pytest.mark.asyncio
async def test_ai_unavailable_falls_back_gracefully_to_curated(api_client: AsyncClient):
    client = api_client
    headers = await _register_and_login(client, "p9_fallback@example.com")
    from unittest.mock import PropertyMock
    with patch("core.config.Settings.has_groq_api_key", new_callable=PropertyMock, return_value=False):
        gen = await client.post(
            "/assessments/generate",
            headers=headers,
            json={
                "assessment_mode": "skill",
                "skills": ["Docker"],
                "question_count": 3,
                "ai_generation_enabled": True,
                "ai_consent": True,
            },
        )
    assert gen.status_code == 201
    assert gen.json()["generation_source"] == "curated_fallback"
    assert gen.json()["total_questions"] == 3


def test_deterministic_scoring_edge_cases():
    from types import SimpleNamespace
    qs = [
        SimpleNamespace(id=i, selected_option_id=None, correct_option_id="a", answer_status="unanswered", difficulty="easy", skill_name="SQL", skill_id=None, topic="Joins")
        for i in range(5)
    ]
    res = evaluate_assessment(qs)
    assert res["score"] == 0.0
    assert res["attempted_questions"] == 0
    assert res["attempt_accuracy"] is None
