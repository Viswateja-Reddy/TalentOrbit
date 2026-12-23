"""Protected route authorization and cross-user isolation tests."""

import pytest

from tests.conftest import TEST_PASSWORD


@pytest.mark.asyncio
async def test_protected_routes_reject_missing_and_invalid_tokens(api_client):
    assert (await api_client.get("/users/me")).status_code == 401
    assert (await api_client.get("/users/me", headers={"Authorization": "Basic abc"})).status_code == 401
    assert (await api_client.get("/users/me", headers={"Authorization": "Bearer invalid"})).status_code == 401
    assert (await api_client.get("/users/me/skills")).status_code == 401

    # Public routes remain open
    assert (await api_client.get("/")).status_code == 200
    assert (await api_client.get("/health")).status_code == 200


@pytest.mark.asyncio
async def test_user_isolation_returns_only_authenticated_users_data(api_client):
    a = (
        await api_client.post(
            "/auth/register",
            json={"full_name": "Alice", "email": "alice@example.com", "password": TEST_PASSWORD},
        )
    ).json()
    b = (
        await api_client.post(
            "/auth/register",
            json={"full_name": "Bob", "email": "bob@example.com", "password": TEST_PASSWORD},
        )
    ).json()

    me_a = (await api_client.get("/users/me", headers={"Authorization": f"Bearer {a['access_token']}"})).json()
    me_b = (await api_client.get("/users/me", headers={"Authorization": f"Bearer {b['access_token']}"})).json()
    assert me_a["email"] == "alice@example.com"
    assert me_b["email"] == "bob@example.com"
    assert me_a["id"] != me_b["id"]
