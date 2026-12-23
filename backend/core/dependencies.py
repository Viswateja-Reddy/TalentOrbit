"""FastAPI dependencies for Bearer JWT authentication and active session checks."""

import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.security import TokenValidationError, decode_access_token
from models.auth_session import AuthSession
from models.user import User
from services.session_service import is_session_active

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Enter your JWT access token only (without the 'Bearer ' prefix).",
)

_AUTH_HEADERS = {"WWW-Authenticate": "Bearer"}


def _unauthorized(detail: str = "Invalid or expired authentication token.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers=_AUTH_HEADERS,
    )


async def get_current_session_and_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> tuple[AuthSession, User]:
    """Validate Bearer access token, backing database session, and active user."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise _unauthorized("Authentication credentials were not provided.")

    try:
        payload = decode_access_token(credentials.credentials)
    except TokenValidationError:
        raise _unauthorized("Invalid or expired authentication token.")

    user_id = uuid.UUID(str(payload["sub"]))
    session_id = uuid.UUID(str(payload["sid"]))

    auth_session = (
        await db.execute(
            select(AuthSession).where(
                AuthSession.id == session_id,
                AuthSession.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if auth_session is None or not is_session_active(auth_session):
        raise _unauthorized("Authentication session is invalid or has been revoked.")

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Authenticated account is unavailable.")

    return auth_session, user


async def get_current_user(
    session_and_user: tuple[AuthSession, User] = Depends(get_current_session_and_user),
) -> User:
    """Return the authenticated User from the validated Bearer token."""
    return session_and_user[1]


async def get_current_active_user(
    user: User = Depends(get_current_user),
) -> User:
    """Return the authenticated active User (defensive check)."""
    if not user.is_active:
        raise _unauthorized("Authenticated account is inactive.")
    return user


async def get_current_session(
    session_and_user: tuple[AuthSession, User] = Depends(get_current_session_and_user),
) -> AuthSession:
    """Return the authenticated AuthSession from the validated Bearer token."""
    return session_and_user[0]
