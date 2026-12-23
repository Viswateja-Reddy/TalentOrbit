"""User skill management tests including catalog normalization and evidence preservation."""

import pytest
from sqlalchemy import select

from models import Skill, UserSkill
from tests.conftest import TEST_PASSWORD


@pytest.mark.asyncio
async def test_manual_skill_normalization_and_shared_catalog(api_client, session_factory):
    a = (
        await api_client.post(
            "/auth/register",
            json={"full_name": "Skill A", "email": "skilla@example.com", "password": TEST_PASSWORD},
        )
    ).json()
    b = (
        await api_client.post(
            "/auth/register",
            json={"full_name": "Skill B", "email": "skillb@example.com", "password": TEST_PASSWORD},
        )
    ).json()

    ha = {"Authorization": f"Bearer {a['access_token']}"}
    hb = {"Authorization": f"Bearer {b['access_token']}"}

    put_a = await api_client.put(
        "/users/me/skills",
        headers=ha,
        json={
            "skills": [
                {"name": "Python", "proficiency_level": 0.7},
                {"name": "PYTHON", "proficiency_level": 0.8},
                {"name": "SQL", "proficiency_level": 0.6},
            ]
        },
    )
    assert put_a.status_code == 200
    rows_a = put_a.json()
    assert len(rows_a) == 2
    by_norm_a = {r["normalized_name"]: r for r in rows_a}
    assert by_norm_a["python"]["proficiency_level"] == 0.8
    assert by_norm_a["python"]["source"] == "manual"

    put_b = await api_client.put(
        "/users/me/skills",
        headers=hb,
        json={"skills": [{"name": "python", "proficiency_level": 0.5}]},
    )
    assert put_b.status_code == 200

    # Shared catalog contains exactly 1 'python' row
    async with session_factory() as s:
        py_rows = (await s.execute(select(Skill).where(Skill.normalized_name == "python"))).scalars().all()
        assert len(py_rows) == 1

    # Invalid proficiency & source field injection rejected
    assert (
        await api_client.put(
            "/users/me/skills",
            headers=ha,
            json={"skills": [{"name": "Go", "proficiency_level": 1.5}]},
        )
    ).status_code == 422
    assert (
        await api_client.put(
            "/users/me/skills",
            headers=ha,
            json={"skills": [{"name": "Go", "proficiency_level": 0.5, "source": "assessment"}]},
        )
    ).status_code == 422


@pytest.mark.asyncio
async def test_manual_skill_update_preserves_non_manual_skills(api_client, session_factory):
    a = (
        await api_client.post(
            "/auth/register",
            json={"full_name": "Assessed User", "email": "assessed@example.com", "password": TEST_PASSWORD},
        )
    ).json()
    ha = {"Authorization": f"Bearer {a['access_token']}"}

    await api_client.put(
        "/users/me/skills",
        headers=ha,
        json={"skills": [{"name": "Algorithms", "proficiency_level": 0.4}]},
    )

    # Simulate an assessed skill owned by the user
    async with session_factory() as s:
        us = (await s.execute(select(UserSkill))).scalar_one()
        us.source = "assessment"
        us.proficiency_level = 0.85
        await s.commit()

    # Replace manual skills with empty list — assessed skill must be preserved
    resp = await api_client.put("/users/me/skills", headers=ha, json={"skills": []})
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 1
    assert rows[0]["source"] == "assessment"
    assert rows[0]["proficiency_level"] == 0.85
