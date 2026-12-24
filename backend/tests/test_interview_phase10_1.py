"""Phase 10.1 expanded backend verification tests (isolated DB, mocked AI)."""

from unittest.mock import AsyncMock, PropertyMock, patch

import pytest
from httpx import AsyncClient

from services.interview_question_bank_service import (
    CANONICAL_ROLES,
    clear_interview_bank_cache,
    load_interview_bank,
    normalize_role_title,
)


async def _register(client: AsyncClient, email: str) -> dict:
    r = await client.post(
        "/auth/register",
        json={"full_name": "P101 Tester", "email": email, "password": "TalentOrbit!Phase101Pass"},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_role_alias_normalization_maps_consistently():
    assert normalize_role_title("Full-Stack Developer") == "Full Stack Developer"
    assert normalize_role_title("Fullstack Developer") == "Full Stack Developer"
    assert normalize_role_title("role-fullstack") == "Full Stack Developer"
    assert normalize_role_title("Software Engineer") == "Software Development Engineer"
    assert normalize_role_title("Backend Engineer") == "Backend Developer"
    assert normalize_role_title("Frontend Engineer") == "Frontend Developer"
    assert normalize_role_title("AI/ML Engineer") == "AI Engineer"


def test_expanded_interview_bank_meets_1200_total_and_all_15_role_quotas():
    clear_interview_bank_cache()
    bank = load_interview_bank()
    assert len(bank) >= 1200
    tech = [q for q in bank if q["norm_category"] == "technical"]
    assert len(tech) >= 900

    counts: dict[tuple[str, str], int] = {}
    for q in tech:
        pr = q.get("primary_role")
        if pr:
            key = (pr, str(q.get("difficulty", "medium")).lower())
            counts[key] = counts.get(key, 0) + 1

    for role in CANONICAL_ROLES:
        for d in ("easy", "medium", "hard"):
            assert counts.get((role, d), 0) >= 20, f"{role} ({d}) = {counts.get((role, d), 0)} < 20"


@pytest.mark.asyncio
async def test_availability_transcript_retry_eval_and_delete(api_client: AsyncClient):
    headers = await _register(api_client, "p101_endpoints@example.com")

    avail = await api_client.post(
        "/interviews/availability",
        headers=headers,
        json={"interview_type": "technical", "difficulty": "hard", "question_count": 20},
    )
    assert avail.status_code == 200
    assert avail.json()["available_hard"] >= 300
    assert avail.json()["insufficient_inventory"] is False
    assert "reference_answer" not in str(avail.json())

    gen = await api_client.post(
        "/interviews/generate",
        headers=headers,
        json={"interview_type": "technical", "question_count": 3, "ai_enabled": False},
    )
    assert gen.status_code == 201
    iid = gen.json()["id"]
    t0 = gen.json()["turns"][0]["id"]

    await api_client.post(f"/interviews/{iid}/start", headers=headers)
    await api_client.post(
        f"/interviews/{iid}/turns/{t0}/answer",
        headers=headers,
        json={"answer_text": "My technical explanation."},
    )

    tr = await api_client.get(f"/interviews/{iid}/transcript", headers=headers)
    assert tr.status_code == 200
    assert len(tr.json()["turns"]) >= 1

    retry = await api_client.post(f"/interviews/{iid}/retry-evaluation", headers=headers)
    assert retry.status_code == 200
    assert retry.json()["retried"] == 0  # AI disabled

    dele = await api_client.delete(f"/interviews/{iid}", headers=headers)
    assert dele.status_code == 200 and dele.json()["deleted"] is True
    assert (await api_client.get(f"/interviews/{iid}", headers=headers)).status_code == 404


@pytest.mark.asyncio
async def test_cross_user_cannot_delete_or_read_transcript(api_client: AsyncClient):
    h1 = await _register(api_client, "p101_u1@example.com")
    h2 = await _register(api_client, "p101_u2@example.com")
    gen = await api_client.post(
        "/interviews/generate",
        headers=h1,
        json={"interview_type": "behavioral", "question_count": 3},
    )
    iid = gen.json()["id"]
    assert (await api_client.get(f"/interviews/{iid}/transcript", headers=h2)).status_code == 404
    assert (await api_client.post(f"/interviews/{iid}/retry-evaluation", headers=h2)).status_code == 404
    assert (await api_client.delete(f"/interviews/{iid}", headers=h2)).status_code == 404
