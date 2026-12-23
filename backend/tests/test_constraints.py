"""Database unique, foreign key, and check constraint tests."""

from datetime import date, datetime, timezone
import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from models import (
    CareerRole,
    CareerScenario,
    CareerTwin,
    Company,
    CompanyRole,
    Interview,
    PracticeTest,
    ReadinessHistory,
    Roadmap,
    RoadmapProgress,
    RoadmapTopic,
    RoleSkillRequirement,
    Skill,
    User,
    UserSkill,
)


async def _expect_integrity_error(db_session, obj):
    db_session.add(obj)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_unique_constraints(db_session, sample_user, sample_skill, sample_company, sample_role):
    # Capture plain values before rollbacks expire ORM attributes in async sessions
    user_id = sample_user.id
    user_email = sample_user.email
    skill_id = sample_skill.id
    skill_norm = sample_skill.normalized_name
    company_id = sample_company.id
    company_norm = sample_company.normalized_name
    role_id = sample_role.id
    role_norm = sample_role.normalized_title

    await _expect_integrity_error(
        db_session,
        User(
            full_name="Dup Email",
            email=user_email,
            hashed_password="$2b$12$fictionalhashvalueonlyfortesting000000000000000000000",
        ),
    )
    await _expect_integrity_error(
        db_session,
        Skill(name="Duplicate", normalized_name=skill_norm),
    )
    await _expect_integrity_error(
        db_session,
        Company(name="Duplicate Co", normalized_name=company_norm),
    )
    await _expect_integrity_error(
        db_session,
        CareerRole(title="Duplicate Role", normalized_title=role_norm),
    )

    db_session.add(UserSkill(user_id=user_id, skill_id=skill_id, proficiency_level=0.5))
    await db_session.commit()
    await _expect_integrity_error(
        db_session,
        UserSkill(user_id=user_id, skill_id=skill_id, proficiency_level=0.7),
    )

    db_session.add(CompanyRole(company_id=company_id, role_id=role_id))
    await db_session.commit()
    await _expect_integrity_error(
        db_session,
        CompanyRole(company_id=company_id, role_id=role_id),
    )

    db_session.add(CareerTwin(user_id=user_id, twin_version=1))
    await db_session.commit()
    await _expect_integrity_error(
        db_session,
        CareerTwin(user_id=user_id, twin_version=2),
    )


@pytest.mark.asyncio
async def test_foreign_key_and_range_constraints(db_session, sample_user, sample_skill, sample_role):
    user_id = sample_user.id
    skill_id = sample_skill.id
    role_id = sample_role.id

    # Invalid foreign key
    await _expect_integrity_error(
        db_session,
        UserSkill(user_id=uuid.uuid4(), skill_id=skill_id, proficiency_level=0.5),
    )
    # Invalid CGPA
    await _expect_integrity_error(
        db_session,
        User(
            full_name="Bad CGPA",
            email="badcgpa@example.test",
            hashed_password="$2b$12$fictionalhashvalueonlyfortesting000000000000000000000",
            cgpa=10.5,
        ),
    )
    # Negative experience
    await _expect_integrity_error(
        db_session,
        User(
            full_name="Bad Exp",
            email="badexp@example.test",
            hashed_password="$2b$12$fictionalhashvalueonlyfortesting000000000000000000000",
            experience_years=-1.0,
        ),
    )
    # Invalid user skill proficiency
    await _expect_integrity_error(
        db_session,
        UserSkill(user_id=user_id, skill_id=skill_id, proficiency_level=1.2),
    )
    # Zero required proficiency
    await _expect_integrity_error(
        db_session,
        RoleSkillRequirement(
            role_id=role_id,
            skill_id=skill_id,
            required_proficiency=0.0,
            importance_weight=1.0,
        ),
    )
    # Non-positive importance weight
    await _expect_integrity_error(
        db_session,
        RoleSkillRequirement(
            role_id=role_id,
            skill_id=skill_id,
            required_proficiency=0.5,
            importance_weight=0.0,
        ),
    )
    # Invalid practice test score & question counts
    await _expect_integrity_error(
        db_session,
        PracticeTest(
            user_id=user_id,
            topic="Bad Score",
            total_questions=5,
            correct_answers=3,
            score=105.0,
        ),
    )
    await _expect_integrity_error(
        db_session,
        PracticeTest(
            user_id=user_id,
            topic="Bad Count",
            total_questions=5,
            correct_answers=6,
            score=50.0,
        ),
    )
    # Invalid interview score (> 10)
    await _expect_integrity_error(
        db_session,
        Interview(
            user_id=user_id,
            interview_type="technical",
            overall_score=11.0,
        ),
    )
    # Invalid readiness score (> 1)
    await _expect_integrity_error(
        db_session,
        ReadinessHistory(
            user_id=user_id,
            role_readiness_score=1.5,
            preparation_progress_score=50.0,
            skill_snapshot={},
        ),
    )
    # Invalid roadmap duration & date order
    await _expect_integrity_error(
        db_session,
        Roadmap(
            user_id=user_id,
            title="Zero Weeks",
            total_weeks=0,
            current_week=1,
        ),
    )
    await _expect_integrity_error(
        db_session,
        Roadmap(
            user_id=user_id,
            title="Bad Dates",
            total_weeks=4,
            current_week=1,
            start_date=date(2026, 5, 10),
            target_end_date=date(2026, 5, 1),
        ),
    )
    # Invalid scenario duration
    await _expect_integrity_error(
        db_session,
        CareerScenario(
            user_id=user_id,
            scenario_name="Zero Duration",
            baseline_readiness=0.4,
            predicted_readiness=0.7,
            estimated_duration_weeks=0,
        ),
    )


@pytest.mark.asyncio
async def test_roadmap_progress_timestamp_consistency(db_session, sample_user):
    roadmap = Roadmap(user_id=sample_user.id, title="Consistency", total_weeks=4, current_week=1)
    db_session.add(roadmap)
    await db_session.flush()
    topic = RoadmapTopic(roadmap_id=roadmap.id, week_number=1, topic_title="Topic 1")
    db_session.add(topic)
    await db_session.commit()
    topic_id = topic.id

    # completed=True without completed_at must fail
    await _expect_integrity_error(
        db_session,
        RoadmapProgress(roadmap_topic_id=topic_id, completed=True, completed_at=None),
    )
    # completed=False with completed_at must fail
    await _expect_integrity_error(
        db_session,
        RoadmapProgress(
            roadmap_topic_id=topic_id,
            completed=False,
            completed_at=datetime.now(timezone.utc),
        ),
    )
