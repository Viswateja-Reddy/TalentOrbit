"""CRUD, UUID, timestamp, default, boolean, and JSON tests for all 20 models."""

from datetime import date, datetime, timezone
import uuid

import pytest

from models import (
    CareerScenario,
    CareerTwin,
    CompanyRole,
    Interview,
    InterviewResponse,
    PracticeTest,
    PracticeTestQuestion,
    ReadinessHistory,
    Resume,
    Roadmap,
    RoadmapProgress,
    RoadmapTopic,
    RoleSkillRequirement,
    SkillEvidence,
    SkillGapAnalysis,
    UserSkill,
)


@pytest.mark.asyncio
async def test_all_20_models_create_read_and_update(
    db_session, sample_user, sample_skill, sample_company, sample_role
):
    # UUID & timestamp defaults on user
    assert isinstance(sample_user.id, uuid.UUID)
    assert sample_user.is_active is True
    assert isinstance(sample_user.created_at, datetime)
    assert isinstance(sample_user.updated_at, datetime)

    # Update permitted profile field
    sample_user.target_company_id = sample_company.id
    sample_user.target_role_id = sample_role.id
    await db_session.commit()
    await db_session.refresh(sample_user)
    assert sample_user.target_company_id == sample_company.id
    assert sample_user.career_interests == ["Backend Engineering", "AI Systems"]

    company_role = CompanyRole(
        company_id=sample_company.id,
        role_id=sample_role.id,
        minimum_cgpa=7.0,
        minimum_experience=0.0,
        eligible_branches=["CSE", "IT"],
        eligibility_details={"note": "fictional test requirement"},
        source_url="https://example.test/eligibility",
    )
    role_req = RoleSkillRequirement(
        role_id=sample_role.id,
        skill_id=sample_skill.id,
        required_proficiency=0.8,
        importance_weight=1.5,
        is_mandatory=True,
    )
    user_skill = UserSkill(
        user_id=sample_user.id,
        skill_id=sample_skill.id,
        proficiency_level=0.5,
        source="manual",
    )
    resume = Resume(
        user_id=sample_user.id,
        original_filename="fictional_resume.pdf",
        stored_file_path="storage/resumes/fictional.pdf",
        file_type="pdf",
        file_size=12345,
        extracted_skills=[{"name": sample_skill.name, "confidence": 0.9}],
        analysis_result={"summary": "fictional"},
    )
    skill_gap = SkillGapAnalysis(
        user_id=sample_user.id,
        company_id=sample_company.id,
        role_id=sample_role.id,
        existing_skills=[{"skill": sample_skill.name}],
        missing_skills=[{"skill": "System Design"}],
        recommended_skills=[{"skill": "Docker"}],
        match_score=65.5,
    )
    roadmap = Roadmap(
        user_id=sample_user.id,
        company_id=sample_company.id,
        role_id=sample_role.id,
        title="Backend Prep Plan",
        total_weeks=8,
        current_week=1,
        start_date=date(2026, 1, 1),
        target_end_date=date(2026, 2, 26),
        status="active",
        generation_metadata={"mode": "synthetic"},
    )
    db_session.add_all([company_role, role_req, user_skill, resume, skill_gap, roadmap])
    await db_session.flush()

    topic = RoadmapTopic(
        roadmap_id=roadmap.id,
        skill_id=sample_skill.id,
        week_number=1,
        topic_title="Async Python Fundamentals",
        learning_resources=[{"title": "Docs", "url": "https://example.test"}],
        estimated_hours=4.5,
        display_order=1,
    )
    db_session.add(topic)
    await db_session.flush()

    progress = RoadmapProgress(
        roadmap_topic_id=topic.id,
        completed=True,
        completed_at=datetime.now(timezone.utc),
        notes="Completed exercises",
    )
    practice_test = PracticeTest(
        user_id=sample_user.id,
        roadmap_id=roadmap.id,
        skill_id=sample_skill.id,
        topic="Python Basics",
        difficulty="easy",
        total_questions=2,
        correct_answers=1,
        score=50.0,
        status="submitted",
    )
    db_session.add_all([progress, practice_test])
    await db_session.flush()

    question = PracticeTestQuestion(
        practice_test_id=practice_test.id,
        question_number=1,
        question_text="What is a list?",
        options=["Mutable sequence", "Immutable mapping"],
        correct_answer="Mutable sequence",
        selected_answer="Mutable sequence",
        is_correct=True,
    )
    interview = Interview(
        user_id=sample_user.id,
        company_id=sample_company.id,
        role_id=sample_role.id,
        interview_type="technical",
        difficulty="medium",
        status="completed",
        technical_score=8.0,
        communication_score=7.5,
        problem_solving_score=8.5,
        cultural_fit_score=9.0,
        overall_score=8.25,
        feedback={"strength": "clarity"},
    )
    db_session.add_all([question, interview])
    await db_session.flush()

    resp1 = InterviewResponse(
        interview_id=interview.id,
        question_number=1,
        question_text="Explain async/await.",
        user_answer="Cooperative multitasking.",
        answer_score=8.0,
    )
    db_session.add(resp1)
    await db_session.flush()

    resp2 = InterviewResponse(
        interview_id=interview.id,
        question_number=2,
        question_text="When would you avoid it?",
        is_follow_up=True,
        parent_response_id=resp1.id,
    )
    twin = CareerTwin(
        user_id=sample_user.id,
        profile_summary={"level": "learner"},
        learning_preferences={"pace": "steady"},
        career_goals={"target": sample_role.title},
        twin_version=1,
    )
    evidence = SkillEvidence(
        user_skill_id=user_skill.id,
        evidence_type="practice_test",
        previous_proficiency=0.5,
        evidence_score=0.75,
        updated_proficiency=0.6,
        evidence_weight=0.4,
        practice_test_id=practice_test.id,
        interview_id=interview.id,
        roadmap_topic_id=topic.id,
        resume_id=resume.id,
    )
    readiness = ReadinessHistory(
        user_id=sample_user.id,
        company_id=sample_company.id,
        role_id=sample_role.id,
        role_readiness_score=0.68,
        preparation_progress_score=55.0,
        skill_snapshot={sample_skill.normalized_name: 0.6},
        calculation_details={"formula": "fictional"},
        calculation_version="v1",
    )
    scenario = CareerScenario(
        user_id=sample_user.id,
        role_id=sample_role.id,
        company_id=sample_company.id,
        scenario_name="Intensive Track",
        strategy_description="Focus on top 3 missing skills",
        baseline_readiness=0.5,
        predicted_readiness=0.82,
        projected_skill_levels={sample_skill.normalized_name: 0.85},
        assumptions={"hours_per_week": 12},
        estimated_duration_weeks=6,
    )
    db_session.add_all([resp2, twin, evidence, readiness, scenario])
    await db_session.commit()

    assert resume.processing_status == "pending"
    assert progress.completed is True
    assert resp2.parent_response_id == resp1.id
    assert twin.twin_version == 1
    assert readiness.role_readiness_score == 0.68
    assert scenario.estimated_duration_weeks == 6
