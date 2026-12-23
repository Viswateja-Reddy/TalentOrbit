"""Logout and logout-all session revocation tests."""

import pytest

from tests.conftest import TEST_PASSWORD


@pytest.mark.asyncio
async def test_logout_revokes_only_current_session(api_client):
    await api_client.post(
        "/auth/register",
        json={"full_name": "Multi Device", "email": "multi@example.com", "password": TEST_PASSWORD},
    )
    s1 = (await api_client.post("/auth/login", json={"email": "multi@example.com", "password": TEST_PASSWORD})).json()
    s2 = (await api_client.post("/auth/login", json={"email": "multi@example.com", "password": TEST_PASSWORD})).json()

    out = await api_client.post("/auth/logout", headers={"Authorization": f"Bearer {s1['access_token']}"})
    assert out.status_code == 200
    assert out.json() == {"message": "Logged out successfully"}

    # Session 1 access & refresh tokens are now invalid
    assert (await api_client.get("/users/me", headers={"Authorization": f"Bearer {s1['access_token']}"})).status_code == 401
    assert (await api_client.post("/auth/refresh", json={"refresh_token": s1["refresh_token"]})).status_code == 401

    # Session 2 remains active
    assert (await api_client.get("/users/me", headers={"Authorization": f"Bearer {s2['access_token']}"})).status_code == 200


@pytest.mark.asyncio
async def test_logout_all_revokes_all_sessions_only_for_current_user(api_client):
    await api_client.post(
        "/auth/register",
        json={"full_name": "User A", "email": "ua@example.com", "password": TEST_PASSWORD},
    )
    b = (
        await api_client.post(
            "/auth/register",
            json={"full_name": "User B", "email": "ub@example.com", "password": TEST_PASSWORD},
        )
    ).json()

    a1 = (await api_client.post("/auth/login", json={"email": "ua@example.com", "password": TEST_PASSWORD})).json()
    a2 = (await api_client.post("/auth/login", json={"email": "ua@example.com", "password": TEST_PASSWORD})).json()

    resp = await api_client.post("/auth/logout-all", headers={"Authorization": f"Bearer {a1['access_token']}"})
    assert resp.status_code == 200
    assert resp.json() == {"message": "All sessions logged out successfully"}

    assert (await api_client.get("/users/me", headers={"Authorization": f"Bearer {a1['access_token']}"})).status_code == 401
    assert (await api_client.get("/users/me", headers={"Authorization": f"Bearer {a2['access_token']}"})).status_code == 401
    # User B is untouched
    assert (await api_client.get("/users/me", headers={"Authorization": f"Bearer {b['access_token']}"})).status_code == 200
