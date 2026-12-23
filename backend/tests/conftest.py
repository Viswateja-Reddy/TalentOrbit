"""Shared Pytest fixtures using isolated temporary SQLite databases."""

from collections.abc import AsyncGenerator
from pathlib import Path
import sys
import uuid

from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from core.database import build_async_engine, get_db  # noqa: E402
from core.rate_limit import auth_rate_limiter  # noqa: E402
from main import create_app  # noqa: E402
from models import CareerRole, Company, Skill, User  # noqa: E402

TEST_PASSWORD = "Correct-Horse-Battery-Staple-2026!"
TEST_NEW_PASSWORD = "Updated-Strong-Passphrase-TalentOrbit-2027!"


def make_alembic_config(database_url: str) -> Config:
    """Build an Alembic Config pointing at an isolated test database URL."""
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Ensure process-local auth rate limiter starts fresh for every test."""
    auth_rate_limiter.reset()
    yield
    auth_rate_limiter.reset()


@pytest.fixture()
def temp_db_url(tmp_path: Path) -> str:
    """Return an isolated SQLite async URL under pytest's tmp_path."""
    db_file = tmp_path / "test_talentorbit.db"
    return f"sqlite+aiosqlite:///{db_file.as_posix()}"


@pytest.fixture()
def migrated_db_url(temp_db_url: str) -> str:
    """Create a disposable SQLite database migrated to Alembic head."""
    cfg = make_alembic_config(temp_db_url)
    command.upgrade(cfg, "head")
    return temp_db_url


@pytest_asyncio.fixture()
async def db_engine(migrated_db_url: str):
    """Provide an async SQLAlchemy engine connected to a migrated test database."""
    engine = build_async_engine(database_url=migrated_db_url, echo=False)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture()
async def session_factory(db_engine):
    """Provide an async session factory bound to the isolated test engine."""
    return async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )


@pytest_asyncio.fixture()
async def db_session(session_factory):
    """Provide a single isolated AsyncSession for each test."""
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture()
async def api_client(session_factory) -> AsyncGenerator[AsyncClient, None]:
    """Provide an AsyncClient wired to a fresh FastAPI app using the isolated test DB."""
    test_app = create_app()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    test_app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    test_app.dependency_overrides.clear()


@pytest_asyncio.fixture()
async def sample_user(db_session: AsyncSession) -> User:
    """Insert a fictional user record for test scenarios."""
    user = User(
        full_name="Asha Fictional",
        email=f"asha.{uuid.uuid4().hex[:8]}@example.test",
        hashed_password="$2b$12$fictionalhashvalueonlyfortesting000000000000000000000",
        education="B.Tech",
        college="Example Institute of Technology",
        degree="Bachelor of Technology",
        branch="Computer Science",
        cgpa=8.5,
        graduation_year=2026,
        experience_years=1.0,
        career_interests=["Backend Engineering", "AI Systems"],
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture()
async def sample_skill(db_session: AsyncSession) -> Skill:
    """Insert a fictional skill catalog record."""
    suffix = uuid.uuid4().hex[:6]
    skill = Skill(
        name=f"Python {suffix}",
        normalized_name=f"python {suffix}",
        category="Programming",
        description="General-purpose programming language",
    )
    db_session.add(skill)
    await db_session.commit()
    await db_session.refresh(skill)
    return skill


@pytest_asyncio.fixture()
async def sample_company(db_session: AsyncSession) -> Company:
    """Insert a fictional company catalog record."""
    suffix = uuid.uuid4().hex[:6]
    company = Company(
        name=f"ExampleCorp {suffix}",
        normalized_name=f"examplecorp {suffix}",
        description="Fictional software company for automated testing",
        industry="Technology",
        website="https://example.test",
    )
    db_session.add(company)
    await db_session.commit()
    await db_session.refresh(company)
    return company


@pytest_asyncio.fixture()
async def sample_role(db_session: AsyncSession) -> CareerRole:
    """Insert a fictional career role catalog record."""
    suffix = uuid.uuid4().hex[:6]
    role = CareerRole(
        title=f"Software Engineer {suffix}",
        normalized_title=f"software engineer {suffix}",
        description="Fictional engineering role for automated testing",
        category="Engineering",
    )
    db_session.add(role)
    await db_session.commit()
    await db_session.refresh(role)
    return role
