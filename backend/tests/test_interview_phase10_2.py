"""Phase 10.2 automated tests: context endpoints, retry recomputation, and LLM kwarg contract."""

import inspect
import uuid
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.interview import Interview, InterviewResponse
from models.practice_test import PracticeTest
from models.resume import Resume
from models.user import User
from services import assessment_generation_service, interview_evaluation_service
from services.interview_service import retry_pending_evaluations


async def _register(client: AsyncClient, email: str, name: str) -> tuple[dict, str]:
    r = await client.post(
        "/auth/register",
        json={"full_name": name, "email": email, "password": "TalentOrbit!Phase10_2Pass"},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, email


def test_llm_engine_callers_do_not_pass_unsupported_temperature_kwarg():
    """Guard against regression of the Phase 10.2 root-cause TypeError."""
    iv_src = inspect.getsource(interview_evaluation_service)
    as_src = inspect.getsource(assessment_generation_service)
    assert "temperature=" not in iv_src, "interview_evaluation_service must not pass temperature= to generate_structured"
    assert "temperature=" not in as_src, "assessment_generation_service must not pass temperature= to generate_structured"
    assert 'schema_name="talentorbit_interview_evaluation"' in iv_src
    assert 'schema_name="talentorbit_assessment_batch"' in as_src


@pytest.mark.asyncio
async def test_context_resumes_and_assessments_endpoints_and_isolation(
    api_client: AsyncClient,
    db_session: AsyncSession,
):
    headers1, email1 = await _register(api_client, f"p102_u1_{uuid.uuid4().hex[:6]}@example.com", "Alice P102")
    headers2, _ = await _register(api_client, f"p102_u2_{uuid.uuid4().hex[:6]}@example.com", "Bob P102")

    user1 = (await db_session.execute(select(User).where(User.email == email1))).scalar_one()

    resume = Resume(
        user_id=user1.id,
        original_filename="alice_backend.pdf",
        file_type="pdf",
        file_size=1024,
        stored_file_path="storage/resumes/alice_backend.pdf",
        extracted_text="Alice Python FastAPI",
        processing_status="completed",
        extracted_skills=[{"name": "Python"}, {"name": "FastAPI"}],
        analysis_result={
            "skills": [{"name": "Python"}, {"name": "FastAPI"}],
            "projects": [{"name": "OrbitAPI", "description": "Async API", "technologies": ["FastAPI"]}],
            "experience": [{"role": "Intern", "company": "Acme", "summary": "Built APIs"}],
            "personal_info": {"email": "secret@example.com", "phone": "555-0100"},
        },
    )
    pt = PracticeTest(
        user_id=user1.id,
        title="Python Mid Quiz",
        topic="Python",
        assessment_mode="skill",
        difficulty="medium",
        status="submitted",
        selected_skills=["Python"],
        total_questions=10,
        correct_answers=6,
        incorrect_answers=4,
        score=60.0,
        per_skill_performance=[{"skill_name": "Python", "score_percentage": 60.0}],
        per_topic_performance=[{"topic": "Asyncio", "skill_name": "Python", "score_percentage": 50.0}],
    )
    db_session.add_all([resume, pt])
    await db_session.commit()

    # Owner receives sanitized context
    r_res = await api_client.get("/interviews/context/resumes", headers=headers1)
    assert r_res.status_code == 200
    body_res = r_res.json()
    assert len(body_res["resumes"]) == 1
    item = body_res["resumes"][0]
    assert item["file_name"] == "alice_backend.pdf"
    assert item["is_analyzed"] is True
    assert item["projects"][0]["name"] == "OrbitAPI"
    assert "secret@example.com" not in str(item)
    assert "555-0100" not in str(item)

    a_res = await api_client.get("/interviews/context/assessments", headers=headers1)
    assert a_res.status_code == 200
    body_a = a_res.json()
    assert len(body_a["assessments"]) == 1
    assert body_a["assessments"][0]["weak_skills"][0]["skill_name"] == "Python"
    assert body_a["assessments"][0]["weak_topics"][0]["topic"] == "Asyncio"

    # Cross-user isolation
    r_res_other = await api_client.get("/interviews/context/resumes", headers=headers2)
    assert r_res_other.status_code == 200
    assert r_res_other.json()["resumes"] == []

    a_res_other = await api_client.get("/interviews/context/assessments", headers=headers2)
    assert a_res_other.status_code == 200
    assert a_res_other.json()["assessments"] == []


@pytest.mark.asyncio
async def test_retry_pending_evaluations_recomputes_aggregates(
    api_client: AsyncClient,
    db_session: AsyncSession,
):
    _, email = await _register(api_client, f"p102_retry_{uuid.uuid4().hex[:6]}@example.com", "Retry User")
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()

    iv = Interview(
        id=uuid.uuid4(),
        user_id=user.id,
        title="Retry Test Interview",
        interview_type="technical",
        difficulty="medium",
        status="completed",
        ai_enabled=True,
        ai_consent=True,
        overall_score=None,
        evaluated_count=0,
        unevaluated_count=1,
        evaluation_coverage_pct=0.0,
    )
    turn = InterviewResponse(
        id=uuid.uuid4(),
        interview_id=iv.id,
        question_number=1,
        question_category="technical",
        rubric_type="technical",
        skill_names=["Python"],
        difficulty="medium",
        question_text="What is a Python generator?",
        user_answer="A function using yield to produce values lazily.",
        is_skipped=False,
        evaluation_status="unavailable",
        answer_score=None,
        evaluation=None,
        reference_snapshot={"expected_key_points": ["yield", "lazy evaluation"]},
    )
    db_session.add_all([iv, turn])
    await db_session.commit()

    fake_eval = {
        "evaluation_status": "evaluated",
        "answer_score": 8.0,
        "evaluation": {
            "overall_score": 8.0,
            "dimension_scores": {
                "technical_correctness": 8.0,
                "concept_coverage": 8.0,
                "reasoning": 8.0,
                "relevance": 8.0,
                "communication_clarity": 8.0,
            },
            "strengths": ["Mentioned yield and lazy evaluation."],
            "improvements": ["Mention memory efficiency on large streams."],
        },
        "follow_up_text": None,
    }
    with patch("services.interview_service.evaluate_interview_answer", new=AsyncMock(return_value=fake_eval)):
        result = await retry_pending_evaluations(db_session, user=user, interview_id=iv.id)

    assert result["retried"] == 1
    assert result["updated"] == 1
    assert result["overall_score"] == 8.0

    await db_session.refresh(iv)
    assert iv.overall_score == 8.0
    assert iv.evaluated_count == 1
    assert iv.unevaluated_count == 0
    assert iv.evaluation_coverage_pct == 100.0
    assert iv.dimension_scores["technical_correctness"] == 8.0
    assert iv.skill_scores == [{"skill_name": "Python", "score": 8.0, "evaluated_turns": 1}]
