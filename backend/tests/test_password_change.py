"""Password change and session invalidation tests."""

import pytest

from tests.conftest import TEST_NEW_PASSWORD, TEST_PASSWORD


@pytest.mark.asyncio
async def test_change_password_revokes_existing_sessions_and_requires_new_login(api_client):
    reg = (
        await api_client.post(
            "/auth/register",
            json={"full_name": "Pw User", "email": "pw@example.com", "password": TEST_PASSWORD},
        )
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Wrong current password -> 400
    wrong = await api_client.post(
        "/auth/change-password",
        headers=headers,
        json={"current_password": "Wrong-Password-2026!", "new_password": TEST_NEW_PASSWORD},
    )
    assert wrong.status_code == 400

    # Same password reuse -> 400
    same = await api_client.post(
        "/auth/change-password",
        headers=headers,
        json={"current_password": TEST_PASSWORD, "new_password": TEST_PASSWORD},
    )
    assert same.status_code == 400

    # Valid password change -> 200
    ok = await api_client.post(
        "/auth/change-password",
        headers=headers,
        json={"current_password": TEST_PASSWORD, "new_password": TEST_NEW_PASSWORD},
    )
    assert ok.status_code == 200
    assert ok.json() == {"message": "Password changed successfully. Please log in again."}

    # Previous access & refresh tokens are revoked
    assert (await api_client.get("/users/me", headers=headers)).status_code == 401
    assert (await api_client.post("/auth/refresh", json={"refresh_token": reg["refresh_token"]})).status_code == 401

    # Old password no longer logs in; new password succeeds
    assert (await api_client.post("/auth/login", json={"email": "pw@example.com", "password": TEST_PASSWORD})).status_code == 401
    new_login = await api_client.post("/auth/login", json={"email": "pw@example.com", "password": TEST_NEW_PASSWORD})
    assert new_login.status_code == 200
