"""Database-backed authentication session lifecycle management."""

from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.security import (
    create_access_token,
    create_refresh_token,
    hash_token_jti,
)
from models.auth_session import AuthSession


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive SQLite datetimes to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_session_active(session: AuthSession, now: datetime | None = None) -> bool:
    """Return True iff the session has not been revoked or expired."""
    current = now if now is not None else _utc_now()
    if session.revoked_at is not None:
        return False
    return ensure_utc(session.expires_at) > current


async def create_session_with_tokens(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    access_expires_delta: timedelta | None = None,
    refresh_expires_delta: timedelta | None = None,
) -> tuple[AuthSession, str, str, int]:
    """Create a new persisted session and issue its initial access & refresh tokens."""
    now = _utc_now()
    delta = (
        refresh_expires_delta
        if refresh_expires_delta is not None
        else timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    session_expires_at = now + delta
    session_id = uuid.uuid4()

    refresh_token, refresh_jti, _ = create_refresh_token(
        user_id=user_id,
        session_id=session_id,
        max_expires_at=session_expires_at,
        expires_delta=delta,
    )
    access_token, _, expires_in = create_access_token(
        user_id=user_id,
        session_id=session_id,
        expires_delta=access_expires_delta,
    )

    auth_session = AuthSession(
        id=session_id,
        user_id=user_id,
        current_refresh_jti_hash=hash_token_jti(refresh_jti),
        last_used_at=now,
        expires_at=session_expires_at,
    )
    db.add(auth_session)
    await db.flush()
    return auth_session, access_token, refresh_token, expires_in


async def revoke_session(
    db: AsyncSession,
    session_id: uuid.UUID,
    user_id: uuid.UUID,
    reason: str = "logout",
) -> None:
    """Revoke a single session owned by ``user_id``."""
    now = _utc_now()
    await db.execute(
        update(AuthSession)
        .where(
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=now, revocation_reason=reason, updated_at=now)
    )


async def revoke_all_user_sessions(
    db: AsyncSession,
    user_id: uuid.UUID,
    reason: str = "logout_all",
) -> None:
    """Revoke every active session owned by ``user_id``."""
    now = _utc_now()
    await db.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=now, revocation_reason=reason, updated_at=now)
    )


async def rotate_refresh_token_atomic(
    db: AsyncSession,
    session_id: uuid.UUID,
    user_id: uuid.UUID,
    presented_jti: str,
) -> tuple[bool, str | None, str | None, int | None, str | None]:
    """Atomically rotate a refresh token and detect reuse.

    Uses a conditional ``UPDATE ... WHERE current_refresh_jti_hash = :old_hash
    AND revoked_at IS NULL AND expires_at > :now`` so concurrent requests with
    the same token cannot both succeed.

    Returns ``(ok, access_token, refresh_token, expires_in, failure_reason)``.
    When reuse is detected on an active session, that session is revoked and
    committed immediately by the caller before raising HTTP 401.
    """
    now = _utc_now()
    presented_hash = hash_token_jti(presented_jti)

    stmt = select(AuthSession).where(
        AuthSession.id == session_id,
        AuthSession.user_id == user_id,
    )
    auth_session = (await db.execute(stmt)).scalar_one_or_none()
    if auth_session is None:
        return False, None, None, None, "session_not_found"

    if not is_session_active(auth_session, now):
        return False, None, None, None, "session_inactive"

    max_expires_at = ensure_utc(auth_session.expires_at)
    new_refresh_token, new_refresh_jti, _ = create_refresh_token(
        user_id=user_id,
        session_id=session_id,
        max_expires_at=max_expires_at,
    )
    new_access_token, _, expires_in = create_access_token(
        user_id=user_id,
        session_id=session_id,
    )
    new_hash = hash_token_jti(new_refresh_jti)

    result = await db.execute(
        update(AuthSession)
        .where(
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
            AuthSession.current_refresh_jti_hash == presented_hash,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
        .values(
            current_refresh_jti_hash=new_hash,
            last_used_at=now,
            updated_at=now,
        )
        .execution_options(synchronize_session=False)
    )

    if result.rowcount != 1:
        # Either reused old token or lost a concurrent refresh race:
        # revoke only this affected session.
        await revoke_session(db, session_id, user_id, reason="refresh_token_reuse_detected")
        return False, None, None, None, "reuse_detected"

    return True, new_access_token, new_refresh_token, expires_in, None
