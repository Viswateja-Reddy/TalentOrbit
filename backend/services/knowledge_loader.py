"""Knowledge dataset loading, validation, cleaning, and idempotent SQL upsert."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_role import CareerRole, RoleSkillRequirement
from models.company import Company, CompanyRole
from models.knowledge import InterviewQuestion, LearningResource
from models.skill import Skill
from schemas.knowledge import (
    CareerFAQDatasetItem,
    CareerRoleDatasetItem,
    CompanyDatasetItem,
    InterviewQuestionDatasetItem,
    LearningResourceDatasetItem,
    SkillDatasetItem,
    SkillGuideDatasetItem,
)
from utils.skill_normalizer import canonicalize_skill

TItem = TypeVar("TItem", bound=BaseModel)


class KnowledgeValidationError(ValueError):
    """Raised when a knowledge base dataset file fails schema validation."""


def _normalize_key(value: str) -> str:
    return " ".join(str(value or "").strip().lower().split())


def _hash_obj(data: dict) -> str:
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def _load_json_list(path: Path, model: type[TItem], *, required: bool = False) -> list[TItem]:
    if not path.exists():
        if required:
            raise KnowledgeValidationError(f"Required dataset file missing: '{path.name}'.")
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise KnowledgeValidationError(f"Failed to read JSON dataset '{path.name}': {exc}") from exc

    if not isinstance(raw, list):
        raise KnowledgeValidationError(f"Dataset '{path.name}' must be a JSON array.")

    items: list[TItem] = []
    for index, entry in enumerate(raw):
        try:
            items.append(model.model_validate(entry))
        except ValidationError as exc:
            raise KnowledgeValidationError(
                f"Validation failed in '{path.name}' at index {index}: {exc.errors()[0]['msg']}"
            ) from exc
    return items


@dataclass
class LoadedDatasets:
    skills: list[SkillDatasetItem]
    companies: list[CompanyDatasetItem]
    roles: list[CareerRoleDatasetItem]
    skill_guides: list[SkillGuideDatasetItem]
    faqs: list[CareerFAQDatasetItem]
    resources: list[LearningResourceDatasetItem]
    questions: list[InterviewQuestionDatasetItem]


def load_and_validate_datasets(knowledge_dir: Path) -> LoadedDatasets:
    """Load, validate, and deduplicate all JSON knowledge datasets."""
    if not knowledge_dir.exists():
        raise KnowledgeValidationError(f"Knowledge base directory not found: {knowledge_dir}")

    skills = _load_json_list(knowledge_dir / "skills.json", SkillDatasetItem)
    companies = _load_json_list(knowledge_dir / "companies.json", CompanyDatasetItem)
    roles = _load_json_list(knowledge_dir / "career_roles.json", CareerRoleDatasetItem)
    skill_guides = _load_json_list(knowledge_dir / "skill_guides.json", SkillGuideDatasetItem)
    faqs = _load_json_list(knowledge_dir / "career_faqs.json", CareerFAQDatasetItem)
    resources = _load_json_list(knowledge_dir / "learning_resources.json", LearningResourceDatasetItem)
    questions = _load_json_list(knowledge_dir / "interview_questions.json", InterviewQuestionDatasetItem)

    def _dedup(items, key_fn):
        seen: set[str] = set()
        out = []
        for item in items:
            key = key_fn(item)
            if key not in seen:
                seen.add(key)
                out.append(item)
        return out

    unique_skills = _dedup(skills, lambda s: _normalize_key(s.name))
    unique_companies = _dedup(companies, lambda c: _normalize_key(c.name))
    unique_roles = _dedup(roles, lambda r: _normalize_key(r.title))
    unique_guides = _dedup(skill_guides, lambda g: g.id)
    unique_faqs = _dedup(faqs, lambda f: f.id)
    unique_questions = _dedup(questions, lambda q: q.question_id)

    # Deduplicate resources by both resource_id and normalized URL
    seen_res_ids: set[str] = set()
    seen_res_urls: set[str] = set()
    unique_resources: list[LearningResourceDatasetItem] = []
    for res in resources:
        norm_url = res.url.rstrip("/").lower()
        if res.resource_id not in seen_res_ids and norm_url not in seen_res_urls:
            seen_res_ids.add(res.resource_id)
            seen_res_urls.add(norm_url)
            unique_resources.append(res)

    return LoadedDatasets(
        skills=unique_skills,
        companies=unique_companies,
        roles=unique_roles,
        skill_guides=unique_guides,
        faqs=unique_faqs,
        resources=unique_resources,
        questions=unique_questions,
    )


async def _get_or_create_skill(
    db: AsyncSession,
    raw_name: str,
    fallback_category: str = "Other Skills",
) -> Skill:
    canonical, norm_key, category = canonicalize_skill(
        raw_name, fallback_category=fallback_category
    )
    result = await db.execute(select(Skill).where(Skill.normalized_name == norm_key))
    existing = result.scalar_one_or_none()
    if existing is not None:
        if not existing.category and category:
            existing.category = category
        return existing

    skill = Skill(name=canonical, normalized_name=norm_key, category=category)
    db.add(skill)
    await db.flush()
    return skill


async def upsert_structured_knowledge(
    db: AsyncSession,
    datasets: LoadedDatasets,
) -> dict[str, int]:
    """Idempotently upsert all structured knowledge records into SQL without touching user data."""
    stats = {
        "companies_upserted": 0,
        "roles_upserted": 0,
        "company_roles_upserted": 0,
        "skills_upserted": 0,
        "role_requirements_upserted": 0,
        "resources_upserted": 0,
        "questions_upserted": 0,
    }

    for skill_item in datasets.skills:
        await _get_or_create_skill(db, skill_item.name, fallback_category=skill_item.category)
        stats["skills_upserted"] += 1

    role_by_norm: dict[str, CareerRole] = {}
    for role_item in datasets.roles:
        norm_title = _normalize_key(role_item.title)
        result = await db.execute(
            select(CareerRole).where(CareerRole.normalized_title == norm_title)
        )
        role_obj = result.scalar_one_or_none()
        if role_obj is None:
            role_obj = CareerRole(
                title=role_item.title.strip(),
                normalized_title=norm_title,
                description=role_item.description.strip(),
                category=role_item.category.strip(),
            )
            db.add(role_obj)
            await db.flush()
        else:
            role_obj.title = role_item.title.strip()
            role_obj.description = role_item.description.strip()
            role_obj.category = role_item.category.strip()
        role_by_norm[norm_title] = role_obj
        stats["roles_upserted"] += 1

        for req_item in role_item.skills:
            skill_obj = await _get_or_create_skill(db, req_item.name)
            req_res = await db.execute(
                select(RoleSkillRequirement).where(
                    RoleSkillRequirement.role_id == role_obj.id,
                    RoleSkillRequirement.skill_id == skill_obj.id,
                )
            )
            req_obj = req_res.scalar_one_or_none()
            if req_obj is None:
                db.add(
                    RoleSkillRequirement(
                        role_id=role_obj.id,
                        skill_id=skill_obj.id,
                        required_proficiency=req_item.required_proficiency,
                        importance_weight=req_item.importance_weight,
                        is_mandatory=req_item.is_mandatory,
                    )
                )
            else:
                req_obj.required_proficiency = req_item.required_proficiency
                req_obj.importance_weight = req_item.importance_weight
                req_obj.is_mandatory = req_item.is_mandatory
            stats["role_requirements_upserted"] += 1

    for guide in datasets.skill_guides:
        await _get_or_create_skill(db, guide.skill, fallback_category=guide.category)

    for comp_item in datasets.companies:
        norm_name = _normalize_key(comp_item.name)
        result = await db.execute(
            select(Company).where(Company.normalized_name == norm_name)
        )
        comp_obj = result.scalar_one_or_none()
        if comp_obj is None:
            comp_obj = Company(
                name=comp_item.name.strip(),
                normalized_name=norm_name,
                description=comp_item.description.strip(),
                industry=comp_item.industry.strip(),
                website=comp_item.careers_url or comp_item.website,
            )
            db.add(comp_obj)
            await db.flush()
        else:
            comp_obj.name = comp_item.name.strip()
            comp_obj.description = comp_item.description.strip()
            comp_obj.industry = comp_item.industry.strip()
            comp_obj.website = comp_item.careers_url or comp_item.website
        stats["companies_upserted"] += 1

        for cr_item in comp_item.roles:
            role_norm = _normalize_key(cr_item.role_title)
            role_obj = role_by_norm.get(role_norm)
            if role_obj is None:
                r_res = await db.execute(
                    select(CareerRole).where(CareerRole.normalized_title == role_norm)
                )
                role_obj = r_res.scalar_one_or_none()
                if role_obj is None:
                    role_obj = CareerRole(
                        title=cr_item.role_title.strip(),
                        normalized_title=role_norm,
                        category=comp_item.industry.strip(),
                    )
                    db.add(role_obj)
                    await db.flush()
                role_by_norm[role_norm] = role_obj

            cr_res = await db.execute(
                select(CompanyRole).where(
                    CompanyRole.company_id == comp_obj.id,
                    CompanyRole.role_id == role_obj.id,
                )
            )
            cr_obj = cr_res.scalar_one_or_none()
            if cr_obj is None:
                db.add(
                    CompanyRole(
                        company_id=comp_obj.id,
                        role_id=role_obj.id,
                        minimum_cgpa=cr_item.minimum_cgpa,
                        minimum_experience=cr_item.minimum_experience,
                        eligible_branches=cr_item.eligible_branches,
                        eligibility_details=cr_item.eligibility_details,
                        source_url=cr_item.source_url,
                        last_verified_at=cr_item.last_verified_at,
                    )
                )
            else:
                cr_obj.minimum_cgpa = cr_item.minimum_cgpa
                cr_obj.minimum_experience = cr_item.minimum_experience
                cr_obj.eligible_branches = cr_item.eligible_branches
                cr_obj.eligibility_details = cr_item.eligibility_details
                cr_obj.source_url = cr_item.source_url
                cr_obj.last_verified_at = cr_item.last_verified_at
            stats["company_roles_upserted"] += 1

    for res_item in datasets.resources:
        c_hash = _hash_obj(res_item.model_dump())
        existing_res = await db.execute(
            select(LearningResource).where(LearningResource.resource_key == res_item.resource_id)
        )
        res_obj = existing_res.scalar_one_or_none()
        if res_obj is None:
            db.add(
                LearningResource(
                    resource_key=res_item.resource_id,
                    title=res_item.title,
                    description=res_item.description,
                    provider=res_item.provider,
                    url=res_item.url,
                    skill_ids=res_item.skill_ids,
                    role_ids=res_item.role_ids,
                    difficulty=res_item.difficulty,
                    resource_type=res_item.resource_type,
                    access_type=res_item.access_type,
                    language=res_item.language,
                    verification_status=res_item.verification_status,
                    last_checked_at=res_item.last_checked_at,
                    dataset_version=res_item.dataset_version,
                    content_hash=c_hash,
                )
            )
        else:
            res_obj.title = res_item.title
            res_obj.description = res_item.description
            res_obj.provider = res_item.provider
            res_obj.url = res_item.url
            res_obj.skill_ids = res_item.skill_ids
            res_obj.role_ids = res_item.role_ids
            res_obj.difficulty = res_item.difficulty
            res_obj.resource_type = res_item.resource_type
            res_obj.access_type = res_item.access_type
            res_obj.language = res_item.language
            res_obj.verification_status = res_item.verification_status
            res_obj.last_checked_at = res_item.last_checked_at
            res_obj.dataset_version = res_item.dataset_version
            res_obj.content_hash = c_hash
        stats["resources_upserted"] += 1

    for q_item in datasets.questions:
        c_hash = _hash_obj(q_item.model_dump())
        existing_q = await db.execute(
            select(InterviewQuestion).where(InterviewQuestion.question_key == q_item.question_id)
        )
        q_obj = existing_q.scalar_one_or_none()
        if q_obj is None:
            db.add(
                InterviewQuestion(
                    question_key=q_item.question_id,
                    category=q_item.category,
                    difficulty=q_item.difficulty,
                    question_type=q_item.question_type,
                    question_text=q_item.question,
                    skill_ids=q_item.skills,
                    role_ids=q_item.roles,
                    reference_answer=q_item.reference_answer,
                    expected_key_points=q_item.expected_key_points,
                    follow_ups=q_item.follow_ups,
                    source_classification=q_item.source_classification,
                    dataset_version=q_item.dataset_version,
                    content_hash=c_hash,
                )
            )
        else:
            q_obj.category = q_item.category
            q_obj.difficulty = q_item.difficulty
            q_obj.question_type = q_item.question_type
            q_obj.question_text = q_item.question
            q_obj.skill_ids = q_item.skills
            q_obj.role_ids = q_item.roles
            q_obj.reference_answer = q_item.reference_answer
            q_obj.expected_key_points = q_item.expected_key_points
            q_obj.follow_ups = q_item.follow_ups
            q_obj.source_classification = q_item.source_classification
            q_obj.dataset_version = q_item.dataset_version
            q_obj.content_hash = c_hash
        stats["questions_upserted"] += 1

    await db.commit()
    return stats
