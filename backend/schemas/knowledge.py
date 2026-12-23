"""Pydantic schemas for Phase 6.1 knowledge datasets, chunking, hybrid retrieval, catalog APIs, and RAG."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

KnowledgeDocType = Literal[
    "company",
    "role",
    "skill_requirement",
    "skill_guide",
    "learning_resource",
    "interview_question",
    "career_faq",
    # Backwards-compatible aliases from Phase 6.0
    "company_eligibility",
    "career_role",
]

DifficultyLevel = Literal["beginner", "intermediate", "advanced"]
QuestionDifficulty = Literal["easy", "medium", "hard"]
ResourceType = Literal[
    "documentation",
    "tutorial",
    "course",
    "video",
    "practice",
    "project",
    "article",
    "reference",
]
AccessType = Literal["free", "freemium", "paid", "unknown"]
QuestionType = Literal["conceptual", "technical", "coding", "scenario_based", "behavioral"]


def _validate_http_url(value: Optional[str], field_name: str) -> Optional[str]:
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
        raise ValueError(f"{field_name} must start with http:// or https://.")
    return cleaned


class SkillDatasetItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_id: str = Field(..., min_length=2, max_length=120)
    name: str = Field(..., min_length=1, max_length=150)
    category: str = Field(..., min_length=2, max_length=120)
    aliases: list[str] = Field(default_factory=list)


class RoleSkillRequirementInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    required_proficiency: float = Field(..., gt=0.0, le=1.0)
    importance_weight: float = Field(default=1.0, gt=0.0, le=5.0)
    is_mandatory: bool = True


class CareerRoleDatasetItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    role_id: Optional[str] = None
    title: str = Field(..., min_length=2, max_length=200)
    aliases: list[str] = Field(default_factory=list)
    category: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=10, max_length=2000)
    responsibilities: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    project_categories: list[str] = Field(default_factory=list)
    methodology: str = "talentorbit_heuristic"
    dataset_version: str = "2.0"
    skills: list[RoleSkillRequirementInput] = Field(default_factory=list)


class CompanyRoleEligibilityInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    role_title: str = Field(..., min_length=2, max_length=200)
    minimum_cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    minimum_experience: Optional[float] = Field(default=None, ge=0.0, le=30.0)
    eligible_branches: list[str] = Field(default_factory=list)
    eligibility_details: Optional[dict[str, Any]] = None
    source_url: Optional[str] = Field(default=None, max_length=500)
    last_verified_at: Optional[datetime] = None

    @field_validator("source_url")
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value, "source_url")


class CompanyDatasetItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    company_id: Optional[str] = None
    name: str = Field(..., min_length=1, max_length=200)
    aliases: list[str] = Field(default_factory=list)
    description: str = Field(..., min_length=10, max_length=2000)
    industry: str = Field(..., min_length=2, max_length=120)
    website: Optional[str] = Field(default=None, max_length=500)
    careers_url: Optional[str] = Field(default=None, max_length=500)
    preparation_topics: list[str] = Field(default_factory=list)
    source_references: list[str] = Field(default_factory=list)
    verification_status: str = "official_url_referenced"
    last_verified_at: Optional[datetime] = None
    dataset_version: str = "2.0"
    roles: list[CompanyRoleEligibilityInput] = Field(default_factory=list)

    @field_validator("website")
    @classmethod
    def validate_website(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value, "website")

    @field_validator("careers_url")
    @classmethod
    def validate_careers_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value, "careers_url")


class SkillGuideDatasetItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., min_length=2, max_length=120)
    title: str = Field(..., min_length=3, max_length=200)
    skill: str = Field(..., min_length=1, max_length=120)
    category: str = Field(..., min_length=2, max_length=120)
    content: str = Field(..., min_length=20, max_length=8000)
    source_url: Optional[str] = Field(default=None, max_length=500)

    @field_validator("source_url")
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value, "source_url")


class CareerFAQDatasetItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., min_length=2, max_length=120)
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(..., min_length=2, max_length=120)
    content: str = Field(..., min_length=20, max_length=8000)
    source_url: Optional[str] = Field(default=None, max_length=500)

    @field_validator("source_url")
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value, "source_url")


class LearningResourceDatasetItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    resource_id: str = Field(..., min_length=2, max_length=120)
    title: str = Field(..., min_length=3, max_length=300)
    description: str = Field(..., min_length=15, max_length=2000)
    provider: str = Field(..., min_length=2, max_length=150)
    url: str = Field(..., min_length=8, max_length=700)
    skill_ids: list[str] = Field(default_factory=list)
    role_ids: list[str] = Field(default_factory=list)
    difficulty: DifficultyLevel
    resource_type: ResourceType
    access_type: AccessType = "free"
    language: str = "en"
    prerequisites: list[str] = Field(default_factory=list)
    estimated_duration: Optional[str] = None
    verification_status: str = "url_not_checked"
    last_checked_at: Optional[datetime] = None
    dataset_version: str = "2.0"

    @field_validator("url")
    @classmethod
    def validate_resource_url(cls, value: str) -> str:
        checked = _validate_http_url(value, "url")
        if not checked:
            raise ValueError("url is required.")
        return checked


class InterviewQuestionDatasetItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    question_id: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=120)
    skills: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    difficulty: QuestionDifficulty
    question_type: QuestionType
    question: str = Field(..., min_length=10, max_length=1500)
    # Private answer key — stored in SQL only, NEVER indexed into public vector collection
    reference_answer: str = Field(..., min_length=15, max_length=4000)
    expected_key_points: list[str] = Field(default_factory=list)
    follow_ups: list[str] = Field(default_factory=list)
    source_classification: str = "talentorbit_original"
    dataset_version: str = "2.0"


class KnowledgeChunk(BaseModel):
    """A self-contained chunk ready for embedding and Qdrant upsert."""

    chunk_id: str
    parent_doc_id: str
    text: str
    source_type: str
    source_id: str
    title: str
    section: str = "overview"
    company: Optional[str] = None
    company_ids: list[str] = Field(default_factory=list)
    role: Optional[str] = None
    role_ids: list[str] = Field(default_factory=list)
    category: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    skill_ids: list[str] = Field(default_factory=list)
    difficulty: Optional[str] = None
    resource_type: Optional[str] = None
    access_type: Optional[str] = None
    provider: Optional[str] = None
    verification_status: str = "talentorbit_authored"
    source_url: Optional[str] = None
    last_verified_at: Optional[str] = None
    dataset_version: str = "2.0"
    embedding_fingerprint: str = ""
    chunk_index: int = 0
    content_hash: str
    token_count: int = 0


class RetrievalFilters(BaseModel):
    source_type: Optional[KnowledgeDocType] = None
    company: Optional[str] = Field(default=None, max_length=200)
    role: Optional[str] = Field(default=None, max_length=200)
    skill: Optional[str] = Field(default=None, max_length=150)
    category: Optional[str] = Field(default=None, max_length=120)
    difficulty: Optional[str] = Field(default=None, max_length=40)
    resource_type: Optional[ResourceType] = None
    access_type: Optional[AccessType] = None
    verification_status: Optional[str] = Field(default=None, max_length=60)


class RetrievedChunk(BaseModel):
    chunk_id: str
    parent_doc_id: str = ""
    source_id: str = ""
    score: float
    retrieval_method: str = "hybrid"
    text: str
    source_type: str
    title: str
    section: str = "overview"
    company: Optional[str] = None
    role: Optional[str] = None
    category: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    difficulty: Optional[str] = None
    resource_type: Optional[str] = None
    access_type: Optional[str] = None
    provider: Optional[str] = None
    verification_status: str = "talentorbit_authored"
    source_url: Optional[str] = None
    last_verified_at: Optional[str] = None


class RAGRetrieveRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    min_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    mode: Literal["hybrid", "semantic"] = "hybrid"
    filters: Optional[RetrievalFilters] = None


class RAGRetrieveResponse(BaseModel):
    query: str
    mode: str = "hybrid"
    count: int
    min_score: float
    latency_ms: int = 0
    results: list[RetrievedChunk]


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=12)
    min_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    filters: Optional[RetrievalFilters] = None


class RAGSourceCitation(BaseModel):
    source_ref: str
    chunk_id: str
    source_id: str = ""
    title: str
    source_type: str
    section: str
    category: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    provider: Optional[str] = None
    verification_status: str = "talentorbit_authored"
    snippet: str
    source_url: Optional[str] = None


class RAGAnswerOutput(BaseModel):
    """Strict structured output expected from the Groq LLM."""

    answer: str = Field(..., min_length=1)
    grounded: bool
    grounding_state: Literal["grounded", "insufficient_context"]
    cited_source_ids: list[str] = Field(default_factory=list)
    follow_up_suggestions: list[str] = Field(default_factory=list)


class RAGQueryResponse(BaseModel):
    query: str
    answer: str
    grounded: bool
    grounding_state: Literal["grounded", "insufficient_context", "retrieval_only"]
    sources: list[RAGSourceCitation]
    retrieved_results: list[RetrievedChunk] = Field(default_factory=list)
    follow_up_suggestions: list[str] = Field(default_factory=list)
    retrieved_count: int
    model_used: Optional[str] = None
    latency_ms: int
    request_id: Optional[str] = None
    error_code: Optional[str] = None


class KnowledgeIngestResponse(BaseModel):
    dry_run: bool
    mode: str = "incremental"
    collection: str
    qdrant_mode: str
    embedding_model: str = ""
    embedding_fingerprint: str = ""
    companies_upserted: int = 0
    roles_upserted: int = 0
    company_roles_upserted: int = 0
    skills_upserted: int = 0
    role_requirements_upserted: int = 0
    resources_upserted: int = 0
    questions_upserted: int = 0
    documents_scanned: int = 0
    documents_new: int = 0
    documents_updated: int = 0
    documents_unchanged: int = 0
    documents_removed: int = 0
    chunks_generated: int = 0
    embeddings_generated: int = 0
    embeddings_reused: int = 0
    vectors_inserted: int = 0
    vectors_updated: int = 0
    vectors_removed: int = 0
    chunks_indexed: int = 0
    duration_ms: int = 0


class RAGStatusResponse(BaseModel):
    qdrant_mode: str
    qdrant_available: bool
    collection: str
    indexed_chunks: int
    embedding_model: str
    embedding_dimension: int
    embedding_model_cached: bool = False
    embedding_service_ready: bool = False
    active_index_valid: bool = False
    retrieval_available: bool = False
    llm_configured: bool
    llm_model: str
    embedding_fingerprint: Optional[str] = None
    detail: Optional[str] = None


class PublicCompanyItem(BaseModel):
    id: str
    name: str
    industry: Optional[str] = None
    description: Optional[str] = None
    website: Optional[str] = None
    roles: list[dict[str, Any]] = Field(default_factory=list)


class PublicRoleItem(BaseModel):
    id: str
    title: str
    category: Optional[str] = None
    description: Optional[str] = None
    skills: list[dict[str, Any]] = Field(default_factory=list)


class PublicResourceItem(BaseModel):
    resource_id: str
    title: str
    description: str
    provider: str
    url: str
    skill_ids: list[str] = Field(default_factory=list)
    role_ids: list[str] = Field(default_factory=list)
    difficulty: str
    resource_type: str
    access_type: str
    verification_status: str


class PublicInterviewQuestionItem(BaseModel):
    """Public interview question DTO — strictly excludes reference_answer and key points."""

    question_id: str
    category: str
    difficulty: str
    question_type: str
    question: str
    skill_ids: list[str] = Field(default_factory=list)
    role_ids: list[str] = Field(default_factory=list)
