"""Database connection, transaction, config validation, and PostgreSQL dialect tests."""

import asyncio
from pathlib import Path
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.schema import CreateTable

from core.config import BASE_DIR, get_database_type, resolve_database_url
from core.database import build_async_engine, check_database_connection
from models import Base, Skill, User


@pytest.mark.asyncio
async def test_engine_and_select_1(db_engine):
    is_healthy, db_type = await check_database_connection(db_engine)
    assert is_healthy is True
    assert db_type == "sqlite"


@pytest.mark.asyncio
async def test_sqlite_foreign_keys_enabled(db_session):
    result = await db_session.execute(text("PRAGMA foreign_keys"))
    assert result.scalar() == 1


@pytest.mark.asyncio
async def test_sqlite_path_resolution_is_consistent():
    resolved_a = resolve_database_url("sqlite+aiosqlite:///./storage/talentorbit.db")
    resolved_b = resolve_database_url("sqlite+aiosqlite:///storage/talentorbit.db")
    expected = (BASE_DIR / "storage" / "talentorbit.db").resolve().as_posix()
    assert resolved_a == f"sqlite+aiosqlite:///{expected}"
    assert resolved_b == f"sqlite+aiosqlite:///{expected}"


def test_invalid_database_urls_are_rejected():
    with pytest.raises(ValueError):
        resolve_database_url("")
    with pytest.raises(ValueError):
        resolve_database_url("no-scheme-url")
    with pytest.raises(ValueError):
        resolve_database_url("mysql+aiomysql://user:pass@localhost/db")
    with pytest.raises(ValueError):
        resolve_database_url("sqlite:///./sync_only.db")
    with pytest.raises(ValueError):
        resolve_database_url("postgresql+asyncpg://user:pass@/missing_host")


def test_postgresql_url_parsing_and_asyncpg_import():
    import asyncpg  # noqa: F401

    dummy_pg = "postgresql+asyncpg://user:pass@db.example.test:5432/talentorbit?ssl=require"
    resolved = resolve_database_url(dummy_pg)
    assert resolved == dummy_pg
    assert get_database_type(resolved) == "postgresql"


def test_all_tables_compile_for_postgresql_dialect():
    pg_dialect = postgresql.dialect()
    assert len(Base.metadata.tables) == 31
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=pg_dialect))
        assert f"CREATE TABLE {table.name}" in ddl


@pytest.mark.asyncio
async def test_transaction_commit_and_rollback_recovery(session_factory):
    unique_email = f"tx.{uuid.uuid4().hex[:8]}@example.test"

    async with session_factory() as s1:
        s1.add(
            User(
                full_name="Tx User",
                email=unique_email,
                hashed_password="$2b$12$fictionalhashvalueonlyfortesting000000000000000000000",
            )
        )
        await s1.commit()

    # Force a unique constraint failure and verify no partial record persists
    async with session_factory() as s2:
        s2.add(Skill(name="TempSkill", normalized_name="tempskill"))
        s2.add(
            User(
                full_name="Duplicate User",
                email=unique_email,
                hashed_password="$2b$12$fictionalhashvalueonlyfortesting000000000000000000000",
            )
        )
        with pytest.raises(IntegrityError):
            await s2.commit()
        await s2.rollback()

        # Session remains usable after rollback and TempSkill was rolled back
        count = (
            await s2.execute(
                text("SELECT COUNT(*) FROM skills WHERE normalized_name = 'tempskill'")
            )
        ).scalar()
        assert count == 0


@pytest.mark.asyncio
async def test_concurrent_sessions_are_isolated(session_factory):
    async def _create_skill(tag: str) -> str:
        async with session_factory() as session:
            name = f"Concurrent {tag}"
            session.add(Skill(name=name, normalized_name=name.lower()))
            await session.commit()
            return name

    names = await asyncio.gather(_create_skill("a"), _create_skill("b"), _create_skill("c"))
    assert len(names) == 3

    async with session_factory() as verify_session:
        count = (await verify_session.execute(text("SELECT COUNT(*) FROM skills"))).scalar()
        assert count == 3


@pytest.mark.asyncio
async def test_in_memory_engine_closes_cleanly():
    mem_engine = build_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        healthy, db_type = await check_database_connection(mem_engine)
        assert healthy is True
        assert db_type == "sqlite"
    finally:
        await mem_engine.dispose()
