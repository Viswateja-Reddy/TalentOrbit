"""Central export of all TalentOrbit ORM models for Alembic metadata discovery."""

from models.analytics import (
    AnalyticsInsight,
    RecommendationActionState,
    UserGoal,
    UserGoalProgress,
)
from models.assessment_extensions import (
    AssessmentBankQuestion,
    AssessmentQuestionReport,
)
from models.auth_session import AuthSession
from models.base import Base
from models.career_role import CareerRole, RoleSkillRequirement
from models.career_twin import CareerTwin, SkillEvidence
from models.career_twin_extensions import (
    CareerTwinEvent,
    CareerTwinInsight,
    CareerTwinSkill,
    CareerTwinSnapshot,
    CareerTwinSyncState,
)
from models.company import Company, CompanyRole
from models.company_requirements import CompanyRequirementCache
from models.interview import Interview, InterviewResponse
from models.interview_extensions import (
    InterviewAnswerRevision,
    InterviewBookmark,
    InterviewCollection,
    InterviewCollectionItem,
    InterviewCommunicationMetric,
    InterviewImprovementActivity,
    InterviewImprovementPlan,
    InterviewRound,
    InterviewSimulation,
)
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
from models.roadmap_extensions import (
    RoadmapMilestone,
    RoadmapTask,
    RoadmapVersion,
)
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
    "CompanyRequirementCache",
    "RoleSkillRequirement",
    "SkillGapAnalysis",
    "Roadmap",
    "RoadmapTopic",
    "RoadmapProgress",
    "RoadmapTask",
    "RoadmapMilestone",
    "RoadmapVersion",
    "PracticeTest",
    "PracticeTestQuestion",
    "AssessmentBankQuestion",
    "AssessmentQuestionReport",
    "Interview",
    "InterviewResponse",
    "InterviewSimulation",
    "InterviewRound",
    "InterviewAnswerRevision",
    "InterviewBookmark",
    "InterviewCollection",
    "InterviewCollectionItem",
    "InterviewCommunicationMetric",
    "InterviewImprovementPlan",
    "InterviewImprovementActivity",
    "LearningResource",
    "InterviewQuestion",
    "KnowledgeDocument",
    "KnowledgeIndexRun",
    "CareerTwin",
    "CareerTwinSkill",
    "CareerTwinSnapshot",
    "CareerTwinEvent",
    "CareerTwinInsight",
    "CareerTwinSyncState",
    "SkillEvidence",
    "ReadinessHistory",
    "CareerScenario",
    "UserGoal",
    "UserGoalProgress",
    "RecommendationActionState",
    "AnalyticsInsight",
]
