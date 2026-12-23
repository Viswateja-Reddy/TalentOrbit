"""User login and rate limiting tests."""

import pytest
from sqlalchemy import select

from core.rate_limit import auth_rate_limiter
from models import User
from tests.conftest import TEST_PASSWORD


@pytest.mark.asyncio
async def test_login_success_and_multiple_sessions(api_client):
    await api_client.post(
        "/auth/register",
        json={"full_name": "Login User", "email": "login@example.com", "password": TEST_PASSWORD},
    )

    r1 = await api_client.post(
        "/auth/login",
        json={"email": "LOGIN@Example.COM", "password": TEST_PASSWORD},
    )
    r2 = await api_client.post(
        "/auth/login",
        json={"email": "login@example.com", "password": TEST_PASSWORD},
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.headers.get("cache-control") == "no-store"
    assert r1.json()["refresh_token"] != r2.json()["refresh_token"]


@pytest.mark.asyncio
async def test_login_generic_error_for_bad_password_and_nonexistent_email(api_client):
    await api_client.post(
        "/auth/register",
        json={"full_name": "Real User", "email": "real@example.com", "password": TEST_PASSWORD},
    )
    bad_pw = await api_client.post(
        "/auth/login",
        json={"email": "real@example.com", "password": "Incorrect-Password-2026!"},
    )
    no_user = await api_client.post(
        "/auth/login",
        json={"email": "ghost@example.com", "password": "Incorrect-Password-2026!"},
    )
    assert bad_pw.status_code == 401
    assert no_user.status_code == 401
    assert bad_pw.json()["detail"] == no_user.json()["detail"]
    assert bad_pw.headers.get("www-authenticate") == "Bearer"


@pytest.mark.asyncio
async def test_login_rejects_inactive_account(api_client, session_factory):
    await api_client.post(
        "/auth/register",
        json={"full_name": "Inactive User", "email": "inactive@example.com", "password": TEST_PASSWORD},
    )
    async with session_factory() as s:
        user = (await s.execute(select(User).where(User.email == "inactive@example.com"))).scalar_one()
        user.is_active = False
        await s.commit()

    resp = await api_client.post(
        "/auth/login",
        json={"email": "inactive@example.com", "password": TEST_PASSWORD},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_rate_limiter_returns_429(api_client):
    original_max = auth_rate_limiter.max_requests
    auth_rate_limiter.max_requests = 2
    try:
        r1 = await api_client.post("/auth/login", json={"email": "a@example.com", "password": TEST_PASSWORD})
        r2 = await api_client.post("/auth/login", json={"email": "a@example.com", "password": TEST_PASSWORD})
        r3 = await api_client.post("/auth/login", json={"email": "a@example.com", "password": TEST_PASSWORD})
        assert r1.status_code == 401
        assert r2.status_code == 401
        assert r3.status_code == 429
        assert r3.headers.get("retry-after") is not None
    finally:
        auth_rate_limiter.max_requests = original_max
