"""Async SQLAlchemy 2.x database engine and session management."""

import asyncio
from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from core.config import get_database_type, resolve_database_url, settings


def _ensure_sqlite_parent_dir(database_url: str) -> None:
    """Ensure the parent directory exists for file-backed SQLite databases."""
    if get_database_type(database_url) != "sqlite":
        return

    rest = database_url.split("://", 1)[1].lstrip("/")
    if rest == ":memory:" or rest.startswith(":memory:?"):
        return

    path_part = rest
    if "?" in path_part:
        path_part = path_part.split("?", 1)[0]

    db_path = Path(path_part)
    db_path.parent.mkdir(parents=True, exist_ok=True)


def build_async_engine(database_url: str | None = None, echo: bool | None = None) -> AsyncEngine:
    """Create a configured SQLAlchemy async engine for SQLite or PostgreSQL."""
    raw_url = database_url if database_url is not None else settings.DATABASE_URL
    resolved_url = resolve_database_url(raw_url)
    use_echo = settings.DATABASE_ECHO if echo is None else echo
    db_type = get_database_type(resolved_url)

    engine_kwargs: dict = {
        "echo": use_echo,
        "future": True,
    }

    if db_type == "sqlite":
        _ensure_sqlite_parent_dir(resolved_url)
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    elif db_type == "postgresql":
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10
        engine_kwargs["pool_pre_ping"] = True
        engine_kwargs["pool_recycle"] = 1800

    async_engine = create_async_engine(resolved_url, **engine_kwargs)

    if db_type == "sqlite":
        @event.listens_for(async_engine.sync_engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return async_engine


engine: AsyncEngine = build_async_engine()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an isolated async database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_database_connection(
    target_engine: AsyncEngine | None = None,
    timeout_seconds: float = 5.0,
) -> tuple[bool, str]:
    """Run a lightweight ``SELECT 1`` check with timeout.

    Returns ``(is_healthy, database_type)``. Never raises or leaks connection details.
    """
    eng = target_engine if target_engine is not None else engine
    db_type = get_database_type(str(eng.url))

    try:
        async def _ping() -> None:
            async with eng.connect() as conn:
                await conn.execute(text("SELECT 1"))

        await asyncio.wait_for(_ping(), timeout=timeout_seconds)
        return True, db_type
    except Exception:
        return False, db_type


async def dispose_engine(target_engine: AsyncEngine | None = None) -> None:
    """Dispose the SQLAlchemy async engine cleanly."""
    eng = target_engine if target_engine is not None else engine
    await eng.dispose()
