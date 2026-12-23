"""Central export of all TalentOrbit ORM models for Alembic metadata discovery."""

from models.auth_session import AuthSession
from models.base import Base
from models.career_role import CareerRole, RoleSkillRequirement
from models.career_twin import CareerTwin, SkillEvidence
from models.company import Company, CompanyRole
from models.interview import Interview, InterviewResponse
from models.knowledge import (
    InterviewQuestion,
    KnowledgeDocument,
    KnowledgeIndexRun,
    LearningResource,
)
from models.practice_test import PracticeTest, PracticeTestQuestion
from models.readiness import ReadinessHistory
from models.resume import Resume
from models.roadmap import Roadmap, RoadmapProgress, RoadmapTopic
from models.scenario import CareerScenario
from models.skill import Skill, UserSkill
from models.skill_gap import SkillGapAnalysis
from models.user import User

__all__ = [
    "Base",
    "User",
    "AuthSession",
    "Skill",
    "UserSkill",
    "Resume",
    "Company",
    "CareerRole",
    "CompanyRole",
    "RoleSkillRequirement",
    "SkillGapAnalysis",
    "Roadmap",
    "RoadmapTopic",
    "RoadmapProgress",
    "PracticeTest",
    "PracticeTestQuestion",
    "Interview",
    "InterviewResponse",
    "LearningResource",
    "InterviewQuestion",
    "KnowledgeDocument",
    "KnowledgeIndexRun",
    "CareerTwin",
    "SkillEvidence",
    "ReadinessHistory",
    "CareerScenario",
]
