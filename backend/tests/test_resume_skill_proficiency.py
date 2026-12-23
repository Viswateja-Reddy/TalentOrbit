"""Regression tests for explicit resume skill proficiency and editable resume-imported skills."""

from unittest.mock import AsyncMock, patch

import pymupdf
import pytest
from sqlalchemy import select

from ai.llm_engine import LLMResult
from models import Skill, UserSkill
from schemas.resume_analysis import ExtractedTechnicalSkill, ResumeAnalysisOutput
from tests.conftest import TEST_PASSWORD


def _pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _ai_skills_output() -> ResumeAnalysisOutput:
    return ResumeAnalysisOutput(
        technical_skills=[
            ExtractedTechnicalSkill(name="HTML", category="Frontend", evidence_type="explicit", evidence_text="HTML"),
            ExtractedTechnicalSkill(name="CSS", category="Frontend", evidence_type="explicit", evidence_text="CSS"),
            ExtractedTechnicalSkill(name="MySQL", category="Databases", evidence_type="explicit", evidence_text="MySQL"),
        ]
    )


@pytest.mark.asyncio
async def test_resume_sync_requires_explicit_proficiency_and_allows_editing(
    api_client, session_factory, tmp_path
):
    with patch("core.config.settings.RESUME_STORAGE_DIR", str(tmp_path / "resumes")):
        reg_a = (
            await api_client.post(
                "/auth/register",
                json={"full_name": "Skill Owner", "email": "skowner@example.com", "password": TEST_PASSWORD},
            )
        ).json()
        reg_b = (
            await api_client.post(
                "/auth/register",
                json={"full_name": "Other User", "email": "skother@example.com", "password": TEST_PASSWORD},
            )
        ).json()
        ha = {"Authorization": f"Bearer {reg_a['access_token']}"}
        hb = {"Authorization": f"Bearer {reg_b['access_token']}"}

        # Existing manual skill must stay untouched
        await api_client.put(
            "/users/me/skills",
            headers=ha,
            json={"skills": [{"name": "Python, Flask", "proficiency_level": 0.75}]},
        )

        # Upload & mocked analyze
        up = await api_client.post(
            "/resume/upload",
            headers=ha,
            files={"file": ("skills.pdf", _pdf_bytes("Skills: HTML, CSS, MySQL"), "application/pdf")},
        )
        resume_id = up.json()["id"]
        mock_res = LLMResult(parsed=_ai_skills_output(), model_used="openai/gpt-oss-120b", latency_ms=100)
        with patch("ai.llm_engine.llm_engine.generate_structured", new=AsyncMock(return_value=mock_res)):
            await api_client.post("/resume/analyze", headers=ha, json={"resume_id": resume_id, "consent": True})

        # Missing proficiency rejected (422)
        missing_prof = await api_client.post(
            f"/resume/{resume_id}/sync",
            headers=ha,
            json={"approved_fields": [], "skills_to_import": [{"name": "HTML"}]},
        )
        assert missing_prof.status_code == 422

        # Out-of-range proficiency rejected (422)
        bad_prof = await api_client.post(
            f"/resume/{resume_id}/sync",
            headers=ha,
            json={"approved_fields": [], "skills_to_import": [{"name": "HTML", "proficiency_level": 1.5}]},
        )
        assert bad_prof.status_code == 422

        # Explicit 0%, 65%, and 100% accepted and stored accurately
        ok_sync = await api_client.post(
            f"/resume/{resume_id}/sync",
            headers=ha,
            json={
                "approved_fields": [],
                "skills_to_import": [
                    {"name": "HTML", "proficiency_level": 0.0},
                    {"name": "CSS", "proficiency_level": 0.65},
                    {"name": "MySQL", "proficiency_level": 1.0},
                ],
            },
        )
        assert ok_sync.status_code == 200

        # Repeated sync does not create duplicates
        dup_sync = await api_client.post(
            f"/resume/{resume_id}/sync",
            headers=ha,
            json={
                "approved_fields": [],
                "skills_to_import": [{"name": "HTML", "proficiency_level": 0.8}],
            },
        )
        assert dup_sync.status_code == 200
        assert dup_sync.json()["imported_skills"] == []

        skills = (await api_client.get("/users/me/skills", headers=ha)).json()
        by_norm = {s["normalized_name"]: s for s in skills}
        assert by_norm["python, flask"]["source"] == "manual"
        assert by_norm["html"]["proficiency_level"] == 0.0
        assert by_norm["css"]["proficiency_level"] == 0.65
        assert by_norm["mysql"]["proficiency_level"] == 1.0
        assert by_norm["html"]["source"] == "resume"

        # User A can edit resume-imported HTML proficiency while preserving source='resume'
        html_id = by_norm["html"]["id"]
        patched = await api_client.patch(
            f"/users/me/skills/{html_id}",
            headers=ha,
            json={"proficiency_level": 0.8},
        )
        assert patched.status_code == 200
        assert patched.json()["proficiency_level"] == 0.8
        assert patched.json()["source"] == "resume"

        # User B cannot edit User A's skill (404)
        cross = await api_client.patch(
            f"/users/me/skills/{html_id}",
            headers=hb,
            json={"proficiency_level": 0.2},
        )
        assert cross.status_code == 404

        # Assessed skill remains protected (403)
        async with session_factory() as s:
            assessed_skill = Skill(name="DSA", normalized_name="dsa")
            s.add(assessed_skill)
            await s.flush()
            us = UserSkill(
                user_id=reg_a["user"]["id"],
                skill_id=assessed_skill.id,
                proficiency_level=0.9,
                source="assessment",
            )
            # Use UUID object for SQLite
            import uuid
            us.user_id = uuid.UUID(reg_a["user"]["id"])
            s.add(us)
            await s.commit()
            assessed_id = str(us.id)

        blocked = await api_client.patch(
            f"/users/me/skills/{assessed_id}",
            headers=ha,
            json={"proficiency_level": 0.3},
        )
        assert blocked.status_code == 403
