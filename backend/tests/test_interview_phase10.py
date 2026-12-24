"""Comprehensive Phase 10 automated tests (isolated DB, mocked AI)."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, PropertyMock, patch
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from ai.llm_engine import LLMResult
from models.interview import Interview
from schemas.interview import AIEvaluationOutput, EvaluatedDimensionOutput
from services.interview_evidence_service import classify_interview_confidence
from services.interview_question_bank_service import (
    clear_interview_bank_cache,
    load_interview_bank,
)
from utils.interview_rubrics import RUBRIC_VERSION_V1, compute_weighted_rubric_score


async def _register(client: AsyncClient, email: str) -> dict:
    r = await client.post(
        "/auth/register",
        json={"full_name": "Phase10 Tester", "email": email, "password": "TalentOrbit!Phase10Pass"},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_technical_rubric_exact_75_5_worked_example():
    score = compute_weighted_rubric_score(
        "technical",
        {
            "technical_correctness": 8,
            "concept_coverage": 7,
            "reasoning": 6,
            "relevance": 9,
            "communication_clarity": 8,
        },
        rubric_version=RUBRIC_VERSION_V1,
    )
    assert score == 7.55


def test_interview_evidence_confidence_thresholds():
    assert classify_interview_confidence(0, 0) == "no_evidence"
    assert classify_interview_confidence(2, 1) == "insufficient"
    assert classify_interview_confidence(3, 1) == "preliminary"
    assert classify_interview_confidence(6, 1) == "moderate"
    assert classify_interview_confidence(10, 1) == "moderate"
    assert classify_interview_confidence(10, 2) == "stronger"


def test_interview_bank_loads_at_least_750_distinct_questions():
    clear_interview_bank_cache()
    items = load_interview_bank()
    assert len(items) >= 750
    ids = {q["question_id"] for q in items}
    assert len(ids) == len(items)


@pytest.mark.asyncio
async def test_interview_lifecycle_simulation_privacy_and_draft_recovery(api_client: AsyncClient):
    headers = await _register(api_client, "p10_lifecycle@example.com")

    gen = await api_client.post(
        "/interviews/generate",
        headers=headers,
        json={
            "interview_type": "technical",
            "question_count": 3,
            "difficulty": "mixed",
            "feedback_mode": "simulation",
            "is_timed": True,
            "duration_minutes": 15,
            "ai_enabled": False,
        },
    )
    assert gen.status_code == 201, gen.text
    sess = gen.json()
    iid = sess["id"]

    # Private references must NEVER be exposed during active simulation
    for t in sess["turns"]:
        assert "reference_answer" not in t
        assert "reference_snapshot" not in t
        assert "expected_key_points" not in t

    started = await api_client.post(f"/interviews/{iid}/start", headers=headers)
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"
    # Simulation hides future unanswered primary questions
    assert len(started.json()["turns"]) == 1

    turn_id = started.json()["turns"][0]["id"]
    draft_res = await api_client.put(
        f"/interviews/{iid}/turns/{turn_id}/draft",
        headers=headers,
        json={"draft_answer": "Draft response text", "input_mode": "text"},
    )
    assert draft_res.status_code == 200

    # Refresh preserves draft
    reloaded = await api_client.get(f"/interviews/{iid}/session", headers=headers)
    assert reloaded.json()["turns"][0]["draft_answer"] == "Draft response text"

    # Submit answer (AI disabled -> self_review, NO fake numeric score!)
    sub = await api_client.post(
        f"/interviews/{iid}/turns/{turn_id}/answer",
        headers=headers,
        json={"answer_text": "Lists are mutable while tuples are immutable.", "input_mode": "text"},
    )
    assert sub.status_code == 200
    assert sub.json()["evaluation_status"] == "self_review"
    assert sub.json()["answer_score"] is None

    # Finish & verify report
    rep = await api_client.post(f"/interviews/{iid}/finish", headers=headers)
    assert rep.status_code == 200
    assert rep.json()["status"] == "completed"
    assert rep.json()["overall_score"] is None  # never fabricates score when AI disabled


@pytest.mark.asyncio
async def test_mocked_ai_evaluation_followup_and_fabricated_evidence_rejected(api_client: AsyncClient):
    headers = await _register(api_client, "p10_ai_eval@example.com")
    fake_output = AIEvaluationOutput(
        evaluation_status="evaluated",
        dimensions=[
            EvaluatedDimensionOutput(
                name="technical_correctness",
                score=8,
                justification="Accurate distinction.",
                evidence="Lists are mutable",
            ),
            EvaluatedDimensionOutput(
                name="conceptual_depth",
                score=7,
                justification="Missed hashability.",
                evidence="THIS QUOTE DOES NOT EXIST",
            ),
            EvaluatedDimensionOutput(name="problem_solving_reasoning", score=6, justification="Basic rationale."),
            EvaluatedDimensionOutput(name="relevance", score=9, justification="On topic."),
            EvaluatedDimensionOutput(name="completeness", score=7, justification="Mostly complete."),
            EvaluatedDimensionOutput(name="practical_understanding", score=8, justification="Good practical note."),
            EvaluatedDimensionOutput(name="communication", score=8, justification="Clear."),
            EvaluatedDimensionOutput(name="answer_structure", score=7, justification="Structured."),
        ],
        strengths=["Clear distinction"],
        improvements=["Mention hashability"],
        follow_up_recommended=True,
        suggested_follow_up="When can a tuple be used as a dictionary key?",
        confidence="moderate",
    )
    mock_llm = AsyncMock(
        return_value=LLMResult(parsed=fake_output, model_used="mock-model", latency_ms=10)
    )
    with patch("core.config.Settings.has_groq_api_key", new_callable=PropertyMock, return_value=True), \
         patch("services.interview_evaluation_service.llm_engine.generate_structured", mock_llm):
        gen = await api_client.post(
            "/interviews/generate",
            headers=headers,
            json={
                "interview_type": "technical",
                "question_count": 3,
                "feedback_mode": "practice",
                "ai_enabled": True,
                "ai_consent": True,
            },
        )
        iid = gen.json()["id"]
        await api_client.post(f"/interviews/{iid}/start", headers=headers)
        t0 = gen.json()["turns"][0]["id"]
        ans = await api_client.post(
            f"/interviews/{iid}/turns/{t0}/answer",
            headers=headers,
            json={"answer_text": "Lists are mutable whereas tuples are immutable."},
        )
        assert ans.status_code == 200
        body = ans.json()
        assert body["answer_score"] == 7.5
        assert body["follow_up_created"] is True
        # Fabricated evidence quote MUST be stripped
        dims = {d["name"]: d for d in body["practice_feedback"]["dimensions"]}
        assert dims["technical_correctness"]["evidence"] == "Lists are mutable"
        assert dims["conceptual_depth"]["evidence"] is None


@pytest.mark.asyncio
async def test_cross_user_interview_isolation_and_expiration(api_client: AsyncClient, db_session):
    h1 = await _register(api_client, "p10_owner@example.com")
    h2 = await _register(api_client, "p10_other@example.com")

    gen = await api_client.post(
        "/interviews/generate",
        headers=h1,
        json={"interview_type": "behavioral", "question_count": 3, "is_timed": True, "duration_minutes": 10},
    )
    iid = gen.json()["id"]
    t0 = gen.json()["turns"][0]["id"]

    assert (await api_client.get(f"/interviews/{iid}", headers=h2)).status_code == 404
    assert (await api_client.put(f"/interviews/{iid}/turns/{t0}/draft", headers=h2, json={"draft_answer": "x"})).status_code == 404
    assert (await api_client.post(f"/interviews/{iid}/finish", headers=h2)).status_code == 404
    assert (await api_client.get(f"/interviews/{iid}/report", headers=h2)).status_code == 404

    await api_client.post(f"/interviews/{iid}/start", headers=h1)
    row = (await db_session.execute(select(Interview).where(Interview.id == uuid.UUID(iid)))).scalar_one()
    row.deadline_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    await db_session.commit()

    exp = await api_client.get(f"/interviews/{iid}/session", headers=h1)
    assert exp.status_code == 200
    assert exp.json()["status"] == "expired"
