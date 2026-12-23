"""Authentication business logic (register, login, refresh, logout, change password)."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import (
    TokenValidationError,
    decode_refresh_token,
    hash_password_async,
    normalize_email,
    verify_dummy_password_async,
    verify_password_async,
)
from models.user import User
from services.session_service import (
    create_session_with_tokens,
    revoke_all_user_sessions,
    revoke_session,
    rotate_refresh_token_atomic,
)

GENERIC_AUTH_ERROR = "Invalid email or password."
GENERIC_TOKEN_ERROR = "Invalid or expired authentication token."
WWW_AUTHENTICATE_BEARER = {"WWW-Authenticate": "Bearer"}


async def register_user(
    db: AsyncSession,
    *,
    full_name: str,
    email: str,
    password: str,
) -> tuple[User, str, str, int]:
    """Register a new user, create an initial session, and return tokens."""
    normalized_email = normalize_email(email)

    existing = (
        await db.execute(select(User.id).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    hashed = await hash_password_async(password)
    user = User(
        full_name=full_name,
        email=normalized_email,
        hashed_password=hashed,
        is_active=True,
    )
    db.add(user)

    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    _, access_token, refresh_token, expires_in = await create_session_with_tokens(
        db, user.id
    )
    await db.commit()
    await db.refresh(user)
    return user, access_token, refresh_token, expires_in


async def login_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
) -> tuple[User, str, str, int]:
    """Authenticate credentials and create a new independent session."""
    normalized_email = normalize_email(email)

    user = (
        await db.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()

    if user is None:
        await verify_dummy_password_async(password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_AUTH_ERROR,
            headers=WWW_AUTHENTICATE_BEARER,
        )

    password_valid = await verify_password_async(password, user.hashed_password)
    if not password_valid or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_AUTH_ERROR,
            headers=WWW_AUTHENTICATE_BEARER,
        )

    _, access_token, refresh_token, expires_in = await create_session_with_tokens(
        db, user.id
    )
    await db.commit()
    await db.refresh(user)
    return user, access_token, refresh_token, expires_in


async def refresh_user_tokens(
    db: AsyncSession,
    *,
    refresh_token: str,
) -> tuple[str, str, int]:
    """Validate and atomically rotate a refresh token."""
    try:
        payload = decode_refresh_token(refresh_token)
    except TokenValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_TOKEN_ERROR,
            headers=WWW_AUTHENTICATE_BEARER,
        ) from exc

    user_id = uuid.UUID(str(payload["sub"]))
    session_id = uuid.UUID(str(payload["sid"]))
    presented_jti = str(payload["jti"])

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_TOKEN_ERROR,
            headers=WWW_AUTHENTICATE_BEARER,
        )

    ok, new_access, new_refresh, expires_in, reason = await rotate_refresh_token_atomic(
        db, session_id=session_id, user_id=user_id, presented_jti=presented_jti
    )
    if not ok:
        if reason == "reuse_detected":
            # Persist session revocation even though we respond with HTTP 401
            await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=GENERIC_TOKEN_ERROR,
            headers=WWW_AUTHENTICATE_BEARER,
        )

    await db.commit()
    return new_access, new_refresh, expires_in


async def change_user_password(
    db: AsyncSession,
    *,
    user: User,
    current_password: str,
    new_password: str,
) -> None:
    """Verify current password, update hash, and revoke all active sessions."""
    is_current_valid = await verify_password_async(
        current_password, user.hashed_password
    )
    if not is_current_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if current_password == new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the current password.",
        )

    user.hashed_password = await hash_password_async(new_password)
    await revoke_all_user_sessions(db, user.id, reason="password_change")
    await db.commit()


async def logout_current_session(
    db: AsyncSession,
    *,
    session_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    """Revoke only the current session."""
    await revoke_session(db, session_id=session_id, user_id=user_id, reason="logout")
    await db.commit()


async def logout_all_sessions(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
) -> None:
    """Revoke all active sessions for the current user."""
    await revoke_all_user_sessions(db, user_id=user_id, reason="logout_all")
    await db.commit()
