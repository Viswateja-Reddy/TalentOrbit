"""Refresh token rotation, reuse detection, and concurrency tests."""

import asyncio

import pytest
from sqlalchemy import select

from models import AuthSession
from tests.conftest import TEST_PASSWORD


@pytest.mark.asyncio
async def test_refresh_rotates_token_and_rejects_reuse(api_client, session_factory):
    reg = await api_client.post(
        "/auth/register",
        json={"full_name": "Rot User", "email": "rot@example.com", "password": TEST_PASSWORD},
    )
    old_access = reg.json()["access_token"]
    old_refresh = reg.json()["refresh_token"]

    # Access token must be rejected at /auth/refresh
    wrong_tok = await api_client.post("/auth/refresh", json={"refresh_token": old_access})
    assert wrong_tok.status_code == 401

    # Valid refresh rotates token pair
    rot = await api_client.post("/auth/refresh", json={"refresh_token": old_refresh})
    assert rot.status_code == 200
    assert rot.headers.get("cache-control") == "no-store"
    new_refresh = rot.json()["refresh_token"]
    new_access = rot.json()["access_token"]
    assert new_refresh != old_refresh

    # Reusing the previously consumed refresh token MUST fail AND revoke the session
    reuse = await api_client.post("/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401

    # Even the rotated access token should now fail because the session was revoked
    me = await api_client.get("/users/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me.status_code == 401

    async with session_factory() as s:
        sess = (await s.execute(select(AuthSession))).scalar_one()
        assert sess.revoked_at is not None
        assert sess.revocation_reason == "refresh_token_reuse_detected"


@pytest.mark.asyncio
async def test_concurrent_refresh_allows_only_one_success(api_client):
    reg = await api_client.post(
        "/auth/register",
        json={"full_name": "Race User", "email": "race@example.com", "password": TEST_PASSWORD},
    )
    refresh_token = reg.json()["refresh_token"]

    r1, r2 = await asyncio.gather(
        api_client.post("/auth/refresh", json={"refresh_token": refresh_token}),
        api_client.post("/auth/refresh", json={"refresh_token": refresh_token}),
    )
    statuses = sorted([r1.status_code, r2.status_code])
    assert statuses in ([200, 401], [401, 401])
    assert statuses.count(200) <= 1
