"""Pydantic schemas for Phase 8 Learning Roadmap APIs, preview, tasks, milestones, and adaptation."""

from datetime import date, datetime
from typing import Any, Literal, Optional
import uuid

from pydantic import BaseModel, Field, model_validator

LearningPace = Literal["relaxed", "balanced", "intensive"]
LearningPreference = Literal["balanced", "theory", "practical", "project"]
ResourcePreference = Literal["free", "all", "documentation", "video", "course", "mixed"]
TaskStatus = Literal["pending", "in_progress", "completed", "skipped"]
WeekdayName = Literal[
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


class RoadmapScheduleConfig(BaseModel):
    analysis_id: uuid.UUID
    start_date: date
    duration_weeks: Optional[int] = Field(default=None, ge=1, le=52)
    target_deadline: Optional[date] = None
    daily_minutes: int = Field(default=120, ge=15, le=600)
    study_days: list[WeekdayName] = Field(
        default_factory=lambda: ["monday", "tuesday", "wednesday", "thursday", "friday"]
    )
    learning_pace: LearningPace = "balanced"
    learning_preference: LearningPreference = "balanced"
    resource_preference: ResourcePreference = "free"
    include_ai_enrichment: bool = False
    timezone: str = Field(default="Asia/Kolkata", max_length=80)

    @model_validator(mode="after")
    def validate_schedule_bounds(self):
        if not self.study_days:
            raise ValueError("Select at least one study day.")
        if self.duration_weeks is None and self.target_deadline is None:
            self.duration_weeks = 8
        if self.target_deadline is not None and self.target_deadline < self.start_date:
            raise ValueError("target_deadline must not be before start_date.")
        return self


class RoadmapPreviewResponse(BaseModel):
    start_date: date
    target_end_date: date
    duration_weeks: int
    available_study_days: int
    total_available_minutes: int
    buffer_minutes: int
    usable_minutes: int
    estimated_required_minutes: int
    shortfall_minutes: int
    feasible: bool
    topics_count: int
    deferred_topics: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class RoadmapTaskResponse(BaseModel):
    id: str
    roadmap_topic_id: str
    stable_key: str
    week_number: int
    scheduled_date: date
    title: str
    description: Optional[str] = None
    learning_objective: Optional[str] = None
    skill_name: Optional[str] = None
    task_type: str
    difficulty: str
    duration_minutes: int
    priority: int
    is_required: bool
    completion_criteria: Optional[str] = None
    resources: list[dict[str, Any]] = Field(default_factory=list)
    status: TaskStatus
    is_overdue: bool = False
    completed_at: Optional[datetime] = None
    actual_minutes_spent: Optional[int] = None
    notes: Optional[str] = None
    skip_reason: Optional[str] = None


class RoadmapTaskUpdateRequest(BaseModel):
    status: Optional[TaskStatus] = None
    scheduled_date: Optional[date] = None
    actual_minutes_spent: Optional[int] = Field(default=None, ge=0, le=1440)
    notes: Optional[str] = Field(default=None, max_length=2000)
    skip_reason: Optional[str] = Field(default=None, max_length=300)


class RoadmapMilestoneResponse(BaseModel):
    id: str
    milestone_key: str
    title: str
    description: Optional[str] = None
    milestone_type: str
    week_number: int
    target_date: Optional[date] = None
    related_skills: list[str] = Field(default_factory=list)
    completion_criteria: Optional[str] = None
    status: str
    completed_at: Optional[datetime] = None


class RoadmapWeekResponse(BaseModel):
    week_number: int
    title: str
    start_date: date
    end_date: date
    objective: str
    target_skills: list[str]
    planned_minutes: int
    completed_minutes: int
    progress_percentage: float
    status: str
    tasks: list[RoadmapTaskResponse]


class RoadmapProgressSummary(BaseModel):
    total_required_tasks: int
    completed_required_tasks: int
    skipped_tasks: int
    overdue_tasks: int
    total_topics: int
    completed_topics: int
    total_milestones: int
    completed_milestones: int
    total_planned_minutes: int
    completed_planned_minutes: int
    actual_logged_minutes: int
    progress_percentage: float
    task_count_percentage: float


class RoadmapDetailResponse(BaseModel):
    roadmap_id: str
    title: str
    status: str
    target_role_id: Optional[str] = None
    target_role: Optional[str] = None
    target_company_id: Optional[str] = None
    target_company: Optional[str] = None
    source_analysis_id: Optional[str] = None
    start_date: date
    target_end_date: date
    duration_weeks: int
    current_week: int
    daily_minutes: int
    study_days: list[str]
    learning_pace: str
    learning_preference: str
    resource_preference: str
    timezone: str
    available_study_days: int
    total_available_minutes: int
    scheduled_minutes: int
    buffer_minutes: int
    progress: RoadmapProgressSummary
    weeks: list[RoadmapWeekResponse]
    milestones: list[RoadmapMilestoneResponse]
    deferred_topics: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    ai_enrichment_status: str = "disabled"
    ai_summary: Optional[str] = None
    current_version: int = 1
    created_at: datetime
    updated_at: datetime


class RoadmapListItem(BaseModel):
    roadmap_id: str
    title: str
    status: str
    target_role: Optional[str] = None
    target_company: Optional[str] = None
    duration_weeks: int
    start_date: Optional[date] = None
    target_end_date: Optional[date] = None
    progress_percentage: float = 0.0
    created_at: datetime


class RoadmapAdaptRequest(BaseModel):
    reason: str = Field(default="reschedule", max_length=200)
    daily_minutes: Optional[int] = Field(default=None, ge=15, le=600)
    study_days: Optional[list[WeekdayName]] = None
    duration_weeks: Optional[int] = Field(default=None, ge=1, le=52)
    target_deadline: Optional[date] = None
    learning_pace: Optional[LearningPace] = None
    start_date: Optional[date] = None


class RoadmapAdaptPreviewResponse(BaseModel):
    current_end_date: date
    proposed_end_date: date
    current_daily_minutes: int
    proposed_daily_minutes: int
    current_duration_weeks: int
    proposed_duration_weeks: int
    completed_tasks_preserved: int
    remaining_tasks_rescheduled: int
    deferred_tasks: int
    shortfall_minutes: int
    reason: str
    warnings: list[str] = Field(default_factory=list)


class RoadmapEnrichmentLLMOutput(BaseModel):
    """Strict structured output expected from Groq for optional roadmap enrichment."""

    summary: str = Field(..., min_length=10)
    weekly_tips: list[str] = Field(default_factory=list)
    project_idea: str = ""
    motivational_note: str = ""


class RoadmapOptionsResponse(BaseModel):
    analyses: list[dict[str, Any]]
    pace_options: list[str]
    preference_options: list[str]
    resource_options: list[str]
    ai_enrichment_available: bool
