"""Pydantic v2 request and response schemas for authentication endpoints."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from core.security import normalize_email, validate_password_policy
from schemas.user import UserResponse


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UserRegisterRequest(_StrictModel):
    """Payload for registering a new user account."""

    full_name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=256)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name must not be blank.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_user_email(cls, value: EmailStr) -> str:
        return normalize_email(str(value))

    @field_validator("password")
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        return validate_password_policy(value)


class UserLoginRequest(_StrictModel):
    """Payload for logging in with email and password."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_user_email(cls, value: EmailStr) -> str:
        return normalize_email(str(value))


class TokenRefreshRequest(_StrictModel):
    """Payload for rotating a refresh token."""

    refresh_token: str = Field(..., min_length=1, max_length=4096)


class PasswordChangeRequest(_StrictModel):
    """Payload for changing the authenticated user's password."""

    current_password: str = Field(..., min_length=1, max_length=256)
    new_password: str = Field(..., min_length=1, max_length=256)

    @field_validator("new_password")
    @classmethod
    def check_new_password_policy(cls, value: str) -> str:
        return validate_password_policy(value)


class TokenResponse(BaseModel):
    """Token pair returned after refresh token rotation."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class AuthResponse(TokenResponse):
    """Token pair plus safe user profile returned after register or login."""

    user: UserResponse


class MessageResponse(BaseModel):
    """Standard confirmation message response."""

    message: str
