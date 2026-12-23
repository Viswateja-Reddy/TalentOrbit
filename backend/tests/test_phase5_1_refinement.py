"""Phase 5.1 regression tests: normalization, hybrid extraction, certs, matching, and LLM errors."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx2
from openai import AuthenticationError, RateLimitError
import pytest

from ai.llm_engine import LLMEngine, LLMError
from schemas.resume_analysis import (
    ExtractedExperience,
    ExtractedProject,
    ExtractedTechnicalSkill,
    ResumeAnalysisOutput,
)
from services.resume_analysis_service import post_process_and_validate_analysis
from utils.education_matcher import compare_education_field
from utils.skill_normalizer import canonicalize_skill


def test_skill_normalizer_aliases_and_strict_separation():
    assert canonicalize_skill("ReactJS")[:2] == ("React.js", "react.js")
    assert canonicalize_skill("NodeJS")[:2] == ("Node.js", "node.js")
    assert canonicalize_skill("Express")[:2] == ("Express.js", "express.js")
    assert canonicalize_skill("Postgres")[:2] == ("PostgreSQL", "postgresql")
    assert canonicalize_skill("DSA")[:2] == ("Data Structures and Algorithms", "data structures and algorithms")
    assert canonicalize_skill("DBMS")[:2] == ("Database Management Systems", "database management systems")
    assert canonicalize_skill("SDLC")[:2] == ("Software Development Life Cycle", "software development life cycle")
    assert canonicalize_skill("REST API")[:2] == ("REST APIs", "rest apis")
    assert canonicalize_skill("JSON Web Token")[:2] == ("JWT", "jwt")

    # Distinct technologies must NEVER merge
    assert canonicalize_skill("Java")[1] != canonicalize_skill("JavaScript")[1]
    assert canonicalize_skill("C")[1] != canonicalize_skill("C++")[1]
    assert canonicalize_skill("C++")[1] != canonicalize_skill("C#")[1]
    assert canonicalize_skill("SQL")[1] != canonicalize_skill("MySQL")[1]
    assert canonicalize_skill("React.js")[1] != canonicalize_skill("React Native")[1]
    assert canonicalize_skill("Git")[1] != canonicalize_skill("GitHub")[1]

    # Taxonomy separation
    assert canonicalize_skill("HTML")[2] == "Web Technologies"
    assert canonicalize_skill("React.js")[2] == "Frontend Libraries and Frameworks"
    assert canonicalize_skill("SQL")[2] == "Query Languages"
    assert canonicalize_skill("Java")[2] == "Programming Languages"
    assert canonicalize_skill("Supabase")[2] == "Platforms"


def test_hybrid_extraction_merges_project_and_internship_skills_and_certs():
    raw_text = (
        "Skills: ReactJS, Python.\n"
        "Projects: Community-Driven Problem-Solving System using React.js, Node.js, Express.js, Supabase, REST APIs.\n"
        "Campus Platform using React.js, MongoDB, JWT.\n"
        "Achievements: NPTEL Elite Certification: Data Structures & Algorithms using Java (Score: 71/100). "
        "Solved 250+ problems across LeetCode, GFG and CodeChef."
    )
    output = ResumeAnalysisOutput(
        technical_skills=[
            ExtractedTechnicalSkill(name="ReactJS", category="Development", evidence_type="explicit", evidence_text="ReactJS"),
            ExtractedTechnicalSkill(name="Python", category="Programming Languages", evidence_type="explicit", evidence_text="Python"),
        ],
        projects=[
            ExtractedProject(
                title="Community-Driven Problem-Solving System",
                technologies=["React.js", "Node.js", "Express.js", "Supabase", "REST APIs"],
            ),
            ExtractedProject(
                title="Integrated Student & Campus Services Platform",
                technologies=["React.js", "MongoDB", "JWT"],
            ),
        ],
        experience=[
            ExtractedExperience(
                organization="Example Labs",
                role="Backend Intern",
                employment_type="internship",
                technologies=["Docker"],
            )
        ],
        achievements=[
            "NPTEL Elite Certification: Data Structures & Algorithms using Java (Score: 71/100)",
            "Solved 250+ problems across LeetCode, GFG and CodeChef",
        ],
    )

    analysis, skills = post_process_and_validate_analysis(output, original_text=raw_text)
    by_norm = {s["normalized_name"]: s for s in skills}

    for expected in ("react.js", "python", "node.js", "express.js", "supabase", "rest apis", "mongodb", "jwt", "docker"):
        assert expected in by_norm

    # React.js keeps multiple evidence sources without duplicating the skill chip
    assert len(by_norm["react.js"]["evidence_sources"]) >= 2

    # NPTEL moved to certifications; coding milestone stays in achievements
    assert len(analysis["certifications"]) == 1
    cert = analysis["certifications"][0]
    assert cert["issuer"] == "NPTEL"
    assert cert["distinction"] == "Elite"
    assert cert["score"] == "71/100"
    assert cert["issued_date"] is None
    assert len(analysis["achievements"]) == 1
    assert "250+" in analysis["achievements"][0]


def test_education_abbreviation_and_numeric_matching():
    assert compare_education_field("degree", "BTech", "Bachelor of Technology") == "equivalent"
    assert compare_education_field("degree", "B.E.", "B.Tech") == "different"
    assert compare_education_field("branch", "IT", "Information Technology") == "equivalent"
    assert compare_education_field("branch", "CSE", "IT") == "different"
    assert compare_education_field("college", "MLRIT", "MLR Institute of Technology") == "equivalent"
    assert compare_education_field("cgpa", 8.35, 8.350) == "up_to_date"
    assert compare_education_field("graduation_year", 2027, "2027") == "up_to_date"
    assert compare_education_field("graduation_year", 2013, 2027) == "different"
    assert compare_education_field("college", None, "MLRIT") == "new"


@pytest.mark.asyncio
async def test_llm_engine_classifies_provider_auth_error_as_503_not_401():
    engine = LLMEngine()
    fake_response = httpx2.Response(
        status_code=401,
        request=httpx2.Request("POST", "https://api.groq.com/openai/v1/chat/completions"),
    )
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(
                    side_effect=AuthenticationError(
                        message="bad key",
                        response=fake_response,
                        body=None,
                    )
                )
            )
        )
    )
    with patch.object(engine, "_get_client", return_value=fake_client):
        with pytest.raises(LLMError) as exc_info:
            await engine.generate_structured(
                system_prompt="sys",
                user_prompt="usr",
                response_model=ResumeAnalysisOutput,
                schema_name="test_schema",
            )
    assert exc_info.value.status_code == 503
    assert exc_info.value.error_code == "AI_PROVIDER_AUTH_FAILED"
    assert exc_info.value.retryable is False


@pytest.mark.asyncio
async def test_llm_engine_enforces_max_3_attempts_on_rate_limit():
    engine = LLMEngine()
    fake_response = httpx2.Response(
        status_code=429,
        headers={"retry-after": "1"},
        request=httpx2.Request("POST", "https://api.groq.com/openai/v1/chat/completions"),
    )
    mock_create = AsyncMock(
        side_effect=RateLimitError(
            message="limit",
            response=fake_response,
            body=None,
        )
    )
    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=mock_create)))
    with patch.object(engine, "_get_client", return_value=fake_client), patch("asyncio.sleep", new=AsyncMock()):
        with pytest.raises(LLMError) as exc_info:
            await engine.generate_structured(
                system_prompt="sys",
                user_prompt="usr",
                response_model=ResumeAnalysisOutput,
                schema_name="test_schema",
            )
    assert exc_info.value.status_code == 429
    assert exc_info.value.error_code == "AI_RATE_LIMITED"
    assert mock_create.await_count <= 3
