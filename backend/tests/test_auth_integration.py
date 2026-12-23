"""End-to-end Phase 3 authentication lifecycle integration test."""

import pytest

from tests.conftest import TEST_NEW_PASSWORD, TEST_PASSWORD


@pytest.mark.asyncio
async def test_complete_end_to_end_auth_lifecycle(api_client):
    email = "e2e.student@example.com"

    # 1. Register
    reg = await api_client.post(
        "/auth/register",
        json={"full_name": "E2E Learner", "email": email, "password": TEST_PASSWORD},
    )
    assert reg.status_code == 201

    # 2. Login
    login = await api_client.post("/auth/login", json={"email": email, "password": TEST_PASSWORD})
    assert login.status_code == 200
    access = login.json()["access_token"]
    refresh = login.json()["refresh_token"]
    headers = {"Authorization": f"Bearer {access}"}

    # 3. Get profile
    me = await api_client.get("/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == email

    # 4. Update profile
    upd = await api_client.put(
        "/users/me",
        headers=headers,
        json={"college": "E2E Institute", "cgpa": 8.2, "career_interests": ["Backend"]},
    )
    assert upd.status_code == 200
    assert upd.json()["college"] == "E2E Institute"

    # 5. Update and retrieve skills
    put_skills = await api_client.put(
        "/users/me/skills",
        headers=headers,
        json={
            "skills": [
                {"name": "Python", "proficiency_level": 0.8},
                {"name": "FastAPI", "proficiency_level": 0.7},
            ]
        },
    )
    assert put_skills.status_code == 200
    got_skills = await api_client.get("/users/me/skills", headers=headers)
    assert got_skills.status_code == 200
    assert len(got_skills.json()) == 2

    # 6. Refresh tokens & use new access token
    rot = await api_client.post("/auth/refresh", json={"refresh_token": refresh})
    assert rot.status_code == 200
    new_headers = {"Authorization": f"Bearer {rot.json()['access_token']}"}
    assert (await api_client.get("/users/me", headers=new_headers)).status_code == 200

    # 7. Change password -> old session invalidated
    cpw = await api_client.post(
        "/auth/change-password",
        headers=new_headers,
        json={"current_password": TEST_PASSWORD, "new_password": TEST_NEW_PASSWORD},
    )
    assert cpw.status_code == 200
    assert (await api_client.get("/users/me", headers=new_headers)).status_code == 401

    # 8. Log in with new password, then log out
    relogin = await api_client.post("/auth/login", json={"email": email, "password": TEST_NEW_PASSWORD})
    assert relogin.status_code == 200
    final_headers = {"Authorization": f"Bearer {relogin.json()['access_token']}"}
    assert (await api_client.post("/auth/logout", headers=final_headers)).status_code == 200
    assert (await api_client.get("/users/me", headers=final_headers)).status_code == 401
