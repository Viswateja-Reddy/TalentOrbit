"""Entity relationship, delete retention, and cross-interview integrity tests."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from models import (
    CareerRole,
    CareerTwin,
    Company,
    CompanyRole,
    Interview,
    InterviewResponse,
    Roadmap,
    RoadmapProgress,
    RoadmapTopic,
    Skill,
    User,
    UserSkill,
)


@pytest.mark.asyncio
async def test_follow_up_cannot_reference_different_interview(db_session, sample_user):
    interview_a = Interview(user_id=sample_user.id, interview_type="technical")
    interview_b = Interview(user_id=sample_user.id, interview_type="hr")
    db_session.add_all([interview_a, interview_b])
    await db_session.flush()

    parent_a = InterviewResponse(
        interview_id=interview_a.id,
        question_number=1,
        question_text="Parent question in interview A",
    )
    db_session.add(parent_a)
    await db_session.commit()

    cross_follow_up = InterviewResponse(
        interview_id=interview_b.id,
        question_number=1,
        question_text="Illegal cross-interview follow-up",
        is_follow_up=True,
        parent_response_id=parent_a.id,
    )
    db_session.add(cross_follow_up)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_delete_user_cascades_owned_records_but_preserves_catalog(
    db_session, sample_user, sample_skill, sample_company, sample_role
):
    db_session.add(UserSkill(user_id=sample_user.id, skill_id=sample_skill.id, proficiency_level=0.4))
    db_session.add(CareerTwin(user_id=sample_user.id, twin_version=1))
    roadmap = Roadmap(user_id=sample_user.id, title="Owned Roadmap", total_weeks=2, current_week=1)
    db_session.add(roadmap)
    await db_session.flush()
    topic = RoadmapTopic(roadmap_id=roadmap.id, skill_id=sample_skill.id, week_number=1, topic_title="T1")
    db_session.add(topic)
    await db_session.flush()
    db_session.add(RoadmapProgress(roadmap_topic_id=topic.id, completed=False, completed_at=None))
    await db_session.commit()

    # Delete user
    await db_session.delete(sample_user)
    await db_session.commit()

    # Owned records are removed
    assert (await db_session.execute(select(UserSkill))).scalars().all() == []
    assert (await db_session.execute(select(CareerTwin))).scalars().all() == []
    assert (await db_session.execute(select(Roadmap))).scalars().all() == []
    assert (await db_session.execute(select(RoadmapTopic))).scalars().all() == []
    assert (await db_session.execute(select(RoadmapProgress))).scalars().all() == []

    # Shared catalog records are retained
    assert (await db_session.get(Skill, sample_skill.id)) is not None
    assert (await db_session.get(Company, sample_company.id)) is not None
    assert (await db_session.get(CareerRole, sample_role.id)) is not None


@pytest.mark.asyncio
async def test_restrict_delete_on_referenced_skill(db_session, sample_user, sample_skill):
    db_session.add(UserSkill(user_id=sample_user.id, skill_id=sample_skill.id, proficiency_level=0.5))
    await db_session.commit()

    await db_session.delete(sample_skill)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_company_role_relationship_loads_eagerly(db_session, sample_company, sample_role):
    db_session.add(CompanyRole(company_id=sample_company.id, role_id=sample_role.id))
    await db_session.commit()

    stmt = (
        select(Company)
        .where(Company.id == sample_company.id)
        .options(selectinload(Company.company_roles).selectinload(CompanyRole.role))
    )
    loaded = (await db_session.execute(stmt)).scalar_one()
    assert len(loaded.company_roles) == 1
    assert loaded.company_roles[0].role.id == sample_role.id
