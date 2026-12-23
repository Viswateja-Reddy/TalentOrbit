"""Alembic migration lifecycle tests against disposable temporary SQLite databases."""

import asyncio

from alembic import command
import pytest
from sqlalchemy import inspect, text

from core.database import build_async_engine
from tests.conftest import make_alembic_config

EXPECTED_APP_TABLES = {
    "users",
    "auth_sessions",
    "skills",
    "user_skills",
    "resumes",
    "companies",
    "career_roles",
    "company_roles",
    "role_skill_requirements",
    "skill_gap_analyses",
    "roadmaps",
    "roadmap_topics",
    "roadmap_progress",
    "practice_tests",
    "practice_test_questions",
    "interviews",
    "interview_responses",
    "career_twins",
    "skill_evidence",
    "readiness_history",
    "career_scenarios",
}


@pytest.mark.asyncio
async def test_migration_upgrade_downgrade_remigrate_cycle(temp_db_url: str):
    cfg = make_alembic_config(temp_db_url)

    # Upgrade from empty database to head in worker thread (Alembic calls asyncio.run)
    await asyncio.to_thread(command.upgrade, cfg, "head")
    # Idempotent repeated upgrade head
    await asyncio.to_thread(command.upgrade, cfg, "head")

    engine = build_async_engine(temp_db_url)
    try:
        async with engine.connect() as conn:
            tables = set(await conn.run_sync(lambda c: inspect(c).get_table_names()))
            assert "alembic_version" in tables
            assert EXPECTED_APP_TABLES.issubset(tables)
            revision = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar()
            assert revision is not None
    finally:
        await engine.dispose()

    # Downgrade to base on disposable database
    await asyncio.to_thread(command.downgrade, cfg, "base")

    engine = build_async_engine(temp_db_url)
    try:
        async with engine.connect() as conn:
            tables_after_down = set(await conn.run_sync(lambda c: inspect(c).get_table_names()))
            assert EXPECTED_APP_TABLES.isdisjoint(tables_after_down)
    finally:
        await engine.dispose()

    # Re-upgrade back to head
    await asyncio.to_thread(command.upgrade, cfg, "head")

    engine = build_async_engine(temp_db_url)
    try:
        async with engine.connect() as conn:
            tables_reup = set(await conn.run_sync(lambda c: inspect(c).get_table_names()))
            assert EXPECTED_APP_TABLES.issubset(tables_reup)
    finally:
        await engine.dispose()
