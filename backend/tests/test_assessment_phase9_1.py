"""Phase 9.1 expanded backend regression & invariant tests (isolated DB, mocked AI)."""

from unittest.mock import AsyncMock, PropertyMock, patch

import pytest
from httpx import AsyncClient

from scripts.compile_assessment_bank import HIGH_DEMAND_QUOTAS
from services.assessment_evidence_service import classify_confidence
from services.assessment_inventory_service import compute_inventory_availability
from services.assessment_question_bank_service import (
    clear_question_bank_cache,
    load_question_bank,
)
from utils.assessment_selector import compute_feasible_distribution


async def _register(client: AsyncClient, email: str) -> dict:
    r = await client.post(
        "/auth/register",
        json={"full_name": "P91 Tester", "email": email, "password": "TalentOrbit!Phase91Pass"},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_full_2265_question_bank_quotas_and_balance():
    clear_question_bank_cache()
    bank = load_question_bank()
    assert len(bank) >= 2265
    by_skill_diff: dict[tuple[str, str], int] = {}
    for q in bank:
        key = (q["skill"], q["difficulty"])
        by_skill_diff[key] = by_skill_diff.get(key, 0) + 1
    skills = sorted({q["skill"] for q in bank})
    assert len(skills) == 112
    for sk in skills:
        req = HIGH_DEMAND_QUOTAS.get(sk, 5)
        for d in ("easy", "medium", "hard"):
            assert by_skill_diff.get((sk, d), 0) >= req, f"{sk} ({d}) below {req}"


def test_feasible_mixed_distribution_handles_equal_5_5_5_supply():
    dist, adjusted = compute_feasible_distribution(
        target_count=15,
        ideal_quotas={"easy": 4, "medium": 8, "hard": 3},
        available_by_diff={"easy": 5, "medium": 5, "hard": 5},
        strict_difficulty=False,
    )
    assert sum(dist.values()) == 15
    assert dist == {"easy": 5, "medium": 5, "hard": 5}
    assert adjusted is True


def test_evidence_confidence_thresholds():
    assert classify_confidence(0, 0) == "no_evidence"
    assert classify_confidence(4, 1) == "insufficient"
    assert classify_confidence(5, 1) == "preliminary"
    assert classify_confidence(9, 1) == "preliminary"
    assert classify_confidence(10, 1) == "moderate"
    assert classify_confidence(20, 1) == "moderate"
    assert classify_confidence(20, 2) == "stronger"


def test_inventory_availability_reports_exact_counts_for_python_and_docker():
    py = compute_inventory_availability(skills=["Python"], difficulty="medium", requested_count=20)
    assert py["available_easy"] == 20
    assert py["available_medium"] == 20
    assert py["available_hard"] == 20
    assert py["max_supported_count"] == 20
    assert py["insufficient_inventory"] is False

    dk = compute_inventory_availability(skills=["Docker"], difficulty="hard", requested_count=10)
    assert dk["available_hard"] == 5
    assert dk["max_supported_count"] == 5
    assert dk["insufficient_inventory"] is True


@pytest.mark.asyncio
async def test_availability_endpoint_never_leaks_answers(api_client: AsyncClient):
    headers = await _register(api_client, "p91_avail@example.com")
    resp = await api_client.post(
        "/assessments/availability",
        headers=headers,
        json={"assessment_mode": "skill", "skills": ["Python"], "question_count": 20, "difficulty": "mixed"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_matching"] == 60
    assert body["max_supported_count"] == 60
    assert body["insufficient_inventory"] is False
    assert "correct_option_id" not in str(body)


@pytest.mark.asyncio
async def test_high_demand_60q_mixed_and_strict_hard_generation(api_client: AsyncClient):
    headers = await _register(api_client, "p91_hd@example.com")
    gen = await api_client.post(
        "/assessments/generate",
        headers=headers,
        json={"assessment_mode": "skill", "skills": ["Data Structures and Algorithms"], "question_count": 50, "difficulty": "mixed"},
    )
    assert gen.status_code == 201, gen.text
    assert gen.json()["total_questions"] == 50

    hard_gen = await api_client.post(
        "/assessments/generate",
        headers=headers,
        json={"assessment_mode": "skill", "skills": ["Java"], "question_count": 20, "difficulty": "hard"},
    )
    assert hard_gen.status_code == 201, hard_gen.text
    assert hard_gen.json()["total_questions"] == 20
    assert all(q["difficulty"] == "hard" for q in hard_gen.json()["questions"])


@pytest.mark.asyncio
async def test_rag_retrieval_invoked_only_with_ai_consent(api_client: AsyncClient):
    headers = await _register(api_client, "p91_rag@example.com")
    mock_retrieve = AsyncMock(return_value=type("R", (), {"results": []})())
    with patch("services.rag_service.rag_service.retrieve", mock_retrieve):
        # AI disabled -> RAG MUST NOT be called
        r1 = await api_client.post(
            "/assessments/generate",
            headers=headers,
            json={"assessment_mode": "skill", "skills": ["Python"], "question_count": 5, "ai_generation_enabled": False},
        )
        assert r1.status_code == 201
        assert mock_retrieve.call_count == 0

        # AI enabled + consent -> RAG IS invoked, and missing Groq key falls back cleanly
        with patch("core.config.Settings.has_groq_api_key", new_callable=PropertyMock, return_value=False):
            r2 = await api_client.post(
                "/assessments/generate",
                headers=headers,
                json={
                    "assessment_mode": "skill",
                    "skills": ["SQL"],
                    "question_count": 5,
                    "ai_generation_enabled": True,
                    "ai_consent": True,
                },
            )
        assert r2.status_code == 201
        assert mock_retrieve.call_count == 1
        assert r2.json()["generation_source"] == "curated_fallback"


@pytest.mark.asyncio
async def test_history_filtering_pagination_and_analytics(api_client: AsyncClient):
    headers = await _register(api_client, "p91_hist@example.com")
    g = await api_client.post(
        "/assessments/generate",
        headers=headers,
        json={"assessment_mode": "skill", "skills": ["JavaScript"], "question_count": 5, "difficulty": "easy"},
    )
    aid = g.json()["id"]
    await api_client.post(f"/assessments/{aid}/start", headers=headers)
    await api_client.post(f"/assessments/{aid}/submit", headers=headers)

    hist = await api_client.get("/assessments/history?difficulty=easy&page=1&page_size=5", headers=headers)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1

    an = await api_client.get("/assessments/analytics", headers=headers)
    assert an.status_code == 200
    assert an.json()["has_data"] is True
    assert an.json()["completed_count"] == 1
    assert an.json()["recent_change_pct"] is None  # single assessment -> no fake growth pct
