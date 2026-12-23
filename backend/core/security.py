"""Password hashing (bcrypt) and JWT creation/verification (python-jose)."""

import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import uuid

import bcrypt
from jose import JWTError, jwt

from core.config import settings

PASSWORD_MIN_LENGTH = 15
PASSWORD_MAX_UTF8_BYTES = 72

# Precomputed dummy bcrypt hash used to mitigate login timing enumeration
# when an email address does not exist.
_DUMMY_HASH = bcrypt.hashpw(
    b"dummy-timing-equalization-passphrase",
    bcrypt.gensalt(rounds=min(settings.BCRYPT_ROUNDS, 12)),
).decode("utf-8")

REQUIRED_JWT_CLAIMS = ("sub", "sid", "jti", "token_type", "iat", "exp", "iss", "aud")


class TokenValidationError(ValueError):
    """Raised when a JWT fails signature, claim, or semantic validation."""


def normalize_email(email: str) -> str:
    """Normalize an email address for consistent lookup and uniqueness."""
    return email.strip().lower()


def normalize_skill_name(name: str) -> str:
    """Normalize a skill name to prevent case/whitespace duplicates."""
    return " ".join(name.strip().split()).lower()


def validate_password_policy(password: str) -> str:
    """Validate TalentOrbit's password policy without mutating or echoing the input."""
    if not isinstance(password, str) or not password or password.strip() == "":
        raise ValueError("Password must not be blank or whitespace-only.")
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(
            f"Password must be at least {PASSWORD_MIN_LENGTH} characters long."
        )
    encoded = password.encode("utf-8")
    if len(encoded) > PASSWORD_MAX_UTF8_BYTES:
        raise ValueError(
            f"Password must not exceed {PASSWORD_MAX_UTF8_BYTES} UTF-8 bytes."
        )
    return password


def hash_password(password: str, rounds: int | None = None) -> str:
    """Hash a validated password with bcrypt using a unique salt."""
    validate_password_policy(password)
    work_factor = settings.BCRYPT_ROUNDS if rounds is None else rounds
    salt = bcrypt.gensalt(rounds=work_factor)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


async def hash_password_async(password: str, rounds: int | None = None) -> str:
    """Run bcrypt hashing outside the asyncio event loop."""
    return await asyncio.to_thread(hash_password, password, rounds)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a stored bcrypt hash safely."""
    if not plain_password or not hashed_password:
        return False
    encoded_plain = plain_password.encode("utf-8")
    if len(encoded_plain) > PASSWORD_MAX_UTF8_BYTES:
        return False
    try:
        return bcrypt.checkpw(encoded_plain, hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


async def verify_password_async(plain_password: str, hashed_password: str) -> bool:
    """Run bcrypt verification outside the asyncio event loop."""
    return await asyncio.to_thread(verify_password, plain_password, hashed_password)


async def verify_dummy_password_async(plain_password: str) -> None:
    """Perform a dummy bcrypt check to equalize timing for nonexistent accounts."""
    await verify_password_async(plain_password, _DUMMY_HASH)


def hash_token_jti(jti: str) -> str:
    """Return a non-reversible SHA-256 hex digest of a JWT identifier (``jti``)."""
    return hashlib.sha256(jti.encode("utf-8")).hexdigest()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    expires_delta: timedelta | None = None,
) -> tuple[str, str, int]:
    """Create a signed JWT access token.

    Returns ``(token, jti, expires_in_seconds)``.
    """
    now = _utc_now()
    delta = (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    expires_at = now + delta
    jti = str(uuid.uuid4())
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "jti": jti,
        "token_type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_ACCESS_AUDIENCE,
    }
    token = jwt.encode(
        payload,
        settings.JWT_ACCESS_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, jti, int(delta.total_seconds())


def create_refresh_token(
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    max_expires_at: datetime | None = None,
    expires_delta: timedelta | None = None,
) -> tuple[str, str, datetime]:
    """Create a signed JWT refresh token capped at ``max_expires_at``.

    Returns ``(token, jti, expires_at)``.
    """
    now = _utc_now()
    delta = (
        expires_delta
        if expires_delta is not None
        else timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    expires_at = now + delta
    if max_expires_at is not None:
        capped = (
            max_expires_at.replace(tzinfo=timezone.utc)
            if max_expires_at.tzinfo is None
            else max_expires_at.astimezone(timezone.utc)
        )
        if capped < expires_at:
            expires_at = capped
    jti = str(uuid.uuid4())
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "jti": jti,
        "token_type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_REFRESH_AUDIENCE,
    }
    token = jwt.encode(
        payload,
        settings.JWT_REFRESH_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, jti, expires_at


def _decode_token(
    token: str,
    *,
    secret_key: str,
    expected_audience: str,
    expected_type: str,
) -> dict:
    if not token or not isinstance(token, str):
        raise TokenValidationError("Invalid authentication token.")

    try:
        payload = jwt.decode(
            token,
            secret_key,
            algorithms=[settings.JWT_ALGORITHM],
            audience=expected_audience,
            issuer=settings.JWT_ISSUER,
            options={
                "require_sub": True,
                "require_iat": True,
                "require_exp": True,
                "require_iss": True,
                "require_aud": True,
                "require_jti": True,
            },
        )
    except JWTError as exc:
        raise TokenValidationError("Invalid or expired authentication token.") from exc

    for claim in REQUIRED_JWT_CLAIMS:
        if claim not in payload or payload[claim] is None:
            raise TokenValidationError("Token is missing required claims.")

    if payload.get("token_type") != expected_type:
        raise TokenValidationError("Invalid token type.")

    try:
        uuid.UUID(str(payload["sub"]))
        uuid.UUID(str(payload["sid"]))
        uuid.UUID(str(payload["jti"]))
    except (ValueError, TypeError) as exc:
        raise TokenValidationError("Token contains invalid identifier claims.") from exc

    return payload


def decode_access_token(token: str) -> dict:
    """Decode and strictly validate a JWT access token."""
    return _decode_token(
        token,
        secret_key=settings.JWT_ACCESS_SECRET_KEY,
        expected_audience=settings.JWT_ACCESS_AUDIENCE,
        expected_type="access",
    )


def decode_refresh_token(token: str) -> dict:
    """Decode and strictly validate a JWT refresh token."""
    return _decode_token(
        token,
        secret_key=settings.JWT_REFRESH_SECRET_KEY,
        expected_audience=settings.JWT_REFRESH_AUDIENCE,
        expected_type="refresh",
    )
