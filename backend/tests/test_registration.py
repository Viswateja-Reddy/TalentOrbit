"""User registration endpoint tests."""

import pytest
from sqlalchemy import select

from models import AuthSession, User
from tests.conftest import TEST_PASSWORD


@pytest.mark.asyncio
async def test_register_success_and_persists_hashed_password(api_client, session_factory):
    resp = await api_client.post(
        "/auth/register",
        json={
            "full_name": "Priya Test",
            "email": "  Priya.Test@Example.com  ",
            "password": TEST_PASSWORD,
        },
    )
    assert resp.status_code == 201
    assert resp.headers.get("cache-control") == "no-store"
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["user"]["email"] == "priya.test@example.com"
    assert data["user"]["is_active"] is True
    assert "hashed_password" not in data["user"]
    assert "password" not in data["user"]

    async with session_factory() as s:
        user = (await s.execute(select(User).where(User.email == "priya.test@example.com"))).scalar_one()
        assert user.hashed_password != TEST_PASSWORD
        assert user.hashed_password.startswith("$2")
        sessions = (await s.execute(select(AuthSession).where(AuthSession.user_id == user.id))).scalars().all()
        assert len(sessions) == 1
        assert sessions[0].current_refresh_jti_hash != data["refresh_token"]


@pytest.mark.asyncio
async def test_register_duplicate_normalized_email_returns_409(api_client):
    payload = {
        "full_name": "Dup User",
        "email": "dup@example.com",
        "password": TEST_PASSWORD,
    }
    first = await api_client.post("/auth/register", json=payload)
    assert first.status_code == 201

    second = await api_client.post(
        "/auth/register",
        json={**payload, "email": "DUP@Example.COM"},
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_register_validation_redacts_password_and_rejects_extra_fields(api_client):
    weak_pw = "too-short"
    resp = await api_client.post(
        "/auth/register",
        json={"full_name": "Test", "email": "weak@example.com", "password": weak_pw},
    )
    assert resp.status_code == 422
    assert weak_pw not in resp.text

    extra_resp = await api_client.post(
        "/auth/register",
        json={
            "full_name": "Test",
            "email": "extra@example.com",
            "password": TEST_PASSWORD,
            "is_active": False,
        },
    )
    assert extra_resp.status_code == 422
