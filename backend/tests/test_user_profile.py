"""User profile retrieval and partial update tests."""

import uuid

import pytest

from tests.conftest import TEST_PASSWORD


@pytest.mark.asyncio
async def test_partial_profile_update_and_clear_nullable_field(api_client, sample_company, sample_role):
    reg = await api_client.post(
        "/auth/register",
        json={"full_name": "Profile User", "email": "prof@example.com", "password": TEST_PASSWORD},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    upd = await api_client.put(
        "/users/me",
        headers=headers,
        json={
            "college": "Example College",
            "degree": "B.Tech",
            "branch": "CSE",
            "cgpa": 10.0,
            "graduation_year": 2027,
            "experience_years": 0,
            "career_interests": ["AI", "Backend"],
            "target_company_id": str(sample_company.id),
            "target_role_id": str(sample_role.id),
        },
    )
    assert upd.status_code == 200
    body = upd.json()
    assert body["cgpa"] == 10.0
    assert body["college"] == "Example College"
    assert body["target_company_id"] == str(sample_company.id)

    # Partial update preserves omitted fields and clears explicitly nulled college
    upd2 = await api_client.put("/users/me", headers=headers, json={"college": None, "cgpa": 0.0})
    assert upd2.status_code == 200
    assert upd2.json()["college"] is None
    assert upd2.json()["cgpa"] == 0.0
    assert upd2.json()["branch"] == "CSE"


@pytest.mark.asyncio
async def test_profile_rejects_invalid_and_protected_fields(api_client):
    reg = await api_client.post(
        "/auth/register",
        json={"full_name": "Strict User", "email": "strict@example.com", "password": TEST_PASSWORD},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    assert (await api_client.put("/users/me", headers=headers, json={"cgpa": 11.0})).status_code == 422
    assert (await api_client.put("/users/me", headers=headers, json={"experience_years": -1})).status_code == 422
    assert (await api_client.put("/users/me", headers=headers, json={"email": "new@example.com"})).status_code == 422
    assert (await api_client.put("/users/me", headers=headers, json={"is_active": False})).status_code == 422
    assert (
        await api_client.put("/users/me", headers=headers, json={"target_company_id": str(uuid.uuid4())})
    ).status_code == 422
