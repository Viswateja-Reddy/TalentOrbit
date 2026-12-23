"""Authentication router: register, login, refresh, logout, and password change."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_session_and_user
from core.rate_limit import enforce_auth_rate_limit
from models.auth_session import AuthSession
from models.user import User
from schemas.auth import (
    AuthResponse,
    MessageResponse,
    PasswordChangeRequest,
    TokenRefreshRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
)
from schemas.user import UserResponse
from services.auth_service import (
    change_user_password,
    login_user,
    logout_all_sessions,
    logout_current_session,
    refresh_user_tokens,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _apply_no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    dependencies=[Depends(enforce_auth_rate_limit("register"))],
)
async def register(
    payload: UserRegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """Create a new user account, start an authenticated session, and return JWT tokens."""
    user, access_token, refresh_token, expires_in = await register_user(
        db,
        full_name=payload.full_name,
        email=str(payload.email),
        password=payload.password,
    )
    _apply_no_store(response)
    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Log in with email and password",
    dependencies=[Depends(enforce_auth_rate_limit("login"))],
)
async def login(
    payload: UserLoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """Authenticate an existing user and create a new session."""
    user, access_token, refresh_token, expires_in = await login_user(
        db,
        email=str(payload.email),
        password=payload.password,
    )
    _apply_no_store(response)
    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate refresh token and issue a new token pair",
    dependencies=[Depends(enforce_auth_rate_limit("refresh"))],
)
async def refresh(
    payload: TokenRefreshRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Atomically rotate a valid refresh token and issue new access/refresh tokens."""
    access_token, refresh_token, expires_in = await refresh_user_tokens(
        db,
        refresh_token=payload.refresh_token,
    )
    _apply_no_store(response)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=expires_in,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Log out of the current session",
)
async def logout(
    session_and_user: tuple[AuthSession, User] = Depends(get_current_session_and_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke only the authenticated session used for this request."""
    auth_session, user = session_and_user
    await logout_current_session(db, session_id=auth_session.id, user_id=user.id)
    return MessageResponse(message="Logged out successfully")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Log out of all active sessions",
)
async def logout_all(
    session_and_user: tuple[AuthSession, User] = Depends(get_current_session_and_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke every active session belonging to the authenticated user."""
    _, user = session_and_user
    await logout_all_sessions(db, user_id=user.id)
    return MessageResponse(message="All sessions logged out successfully")


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change the current user's password",
    dependencies=[Depends(enforce_auth_rate_limit("change_password"))],
)
async def change_password(
    payload: PasswordChangeRequest,
    session_and_user: tuple[AuthSession, User] = Depends(get_current_session_and_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Verify current password, store new bcrypt hash, and revoke all active sessions."""
    _, user = session_and_user
    await change_user_password(
        db,
        user=user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    return MessageResponse(message="Password changed successfully. Please log in again.")
