"""Comprehensive Phase 5 tests: upload, PDF/DOCX parsing, PII redaction, LLM engine, sync, ownership."""

import io
from unittest.mock import AsyncMock, patch
import uuid

from docx import Document
import pymupdf
import pytest

from ai.llm_engine import LLMConfigurationError, LLMError, LLMResult
from schemas.resume_analysis import (
    ExtractedEducation,
    ExtractedProject,
    ExtractedTechnicalSkill,
    ResumeAnalysisOutput,
)
from services.resume_analysis_service import post_process_and_validate_analysis
from tests.conftest import TEST_PASSWORD
from utils.pii_redaction import redact_pii_for_llm
from utils.text_cleaner import clean_resume_text


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _make_sample_docx_bytes(lines: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    if table_rows:
        table = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, cell in enumerate(row):
                table.cell(r_idx, c_idx).text = cell
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _sample_ai_output() -> ResumeAnalysisOutput:
    return ResumeAnalysisOutput(
        professional_summary="Backend-focused student experienced with Python and SQL.",
        technical_skills=[
            ExtractedTechnicalSkill(
                name="Python",
                category="Programming Languages",
                evidence_type="explicit",
                evidence_text="Python",
                source_section="Skills",
            ),
            ExtractedTechnicalSkill(
                name="PYTHON",  # duplicate to test deterministic dedup
                category="Programming Languages",
                evidence_type="explicit",
                evidence_text="Python",
                source_section="Skills",
            ),
            ExtractedTechnicalSkill(
                name="Rust",  # not in text -> should flag evidence_verified=False
                category="Programming Languages",
                evidence_type="explicit",
                evidence_text="Rust systems",
                source_section="Skills",
            ),
        ],
        education=[
            ExtractedEducation(
                institution="Example Institute",
                degree="B.Tech",
                branch="Computer Science",
                start_year=2023,
                end_year=2027,
                grade_value=91.4,
                grade_scale="100",
                grade_type="percentage",
                evidence_text="91.4%",
            )
        ],
        projects=[
            ExtractedProject(
                title="TalentOrbit Demo",
                description="Built REST APIs with FastAPI and PostgreSQL.",
                technologies=["FastAPI", "PostgreSQL"],
                contributions=["Implemented async endpoints"],
                evidence_text="FastAPI",
            )
        ],
    )


def test_text_cleaner_and_pii_redaction_preserve_tech_tokens():
    raw = "Skills:  C++,\tC#, .NET, Node.js, React.js, CI/CD\r\nEmail: student@example.com Phone: +91 9876543210\nhttps://example.test/me"
    cleaned = clean_resume_text(raw)
    assert "C++" in cleaned
    assert "C#" in cleaned
    assert "Node.js" in cleaned
    assert "CI/CD" in cleaned

    redacted, notes = redact_pii_for_llm(cleaned)
    assert "student@example.com" not in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_PHONE]" in redacted
    assert "[REDACTED_URL]" in redacted
    assert len(notes) == 3


def test_post_process_deduplicates_skills_and_guards_evidence_and_grades():
    source_text = "Skills: Python, FastAPI, PostgreSQL. Education: Example Institute, B.Tech, 91.4%."
    analysis, skills = post_process_and_validate_analysis(_sample_ai_output(), original_text=source_text)
    # Python deduped (explicit) + Rust (flagged unverified) + FastAPI & PostgreSQL merged from project
    assert len(skills) == 4
    by_norm = {s["normalized_name"]: s for s in skills}
    assert by_norm["python"]["evidence_verified"] is True
    assert by_norm["rust"]["evidence_verified"] is False
    assert by_norm["fastapi"]["evidence_type"] == "demonstrated"
    assert by_norm["postgresql"]["evidence_type"] == "demonstrated"
    assert analysis["education"][0]["grade_type"] == "percentage"
    assert analysis["education"][0]["grade_value"] == 91.4


@pytest.mark.asyncio
async def test_full_resume_upload_consent_mocked_analysis_sync_and_ownership(api_client, tmp_path):
    with patch("core.config.settings.RESUME_STORAGE_DIR", str(tmp_path / "resumes")):
        reg_a = (
            await api_client.post(
                "/auth/register",
                json={"full_name": "User A", "email": "resa@example.com", "password": TEST_PASSWORD},
            )
        ).json()
        reg_b = (
            await api_client.post(
                "/auth/register",
                json={"full_name": "User B", "email": "resb@example.com", "password": TEST_PASSWORD},
            )
        ).json()
        ha = {"Authorization": f"Bearer {reg_a['access_token']}"}
        hb = {"Authorization": f"Bearer {reg_b['access_token']}"}

        # Status endpoint works without exposing keys
        st = await api_client.get("/resume/status", headers=ha)
        assert st.status_code == 200
        assert "supported_formats" in st.json()

        # Upload PDF
        pdf_bytes = _make_sample_pdf_bytes(
            "Skills: Python, FastAPI, PostgreSQL\nEducation: Example Institute, B.Tech, Computer Science, 91.4%\nEmail: private@example.com"
        )
        up = await api_client.post(
            "/resume/upload",
            headers=ha,
            files={"file": ("../evil_name.pdf", pdf_bytes, "application/pdf")},
        )
        assert up.status_code == 201
        resume_id = up.json()["id"]
        assert ".." not in up.json()["original_filename"]
        assert up.json()["processing_status"] == "text_extracted"

        # Upload DOCX with table
        docx_bytes = _make_sample_docx_bytes(
            ["Skills: C++, C#, React.js, Node.js, Docker"],
            table_rows=[["Degree", "B.Tech"], ["Branch", "CSE"]],
        )
        up_docx = await api_client.post(
            "/resume/upload",
            headers=ha,
            files={
                "file": (
                    "resume.docx",
                    docx_bytes,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert up_docx.status_code == 201

        # Reject unsupported format, empty file, and corrupted PDF
        bad_ext = await api_client.post(
            "/resume/upload",
            headers=ha,
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        assert bad_ext.status_code == 415

        empty_pdf = await api_client.post(
            "/resume/upload",
            headers=ha,
            files={"file": ("empty.pdf", b"", "application/pdf")},
        )
        assert empty_pdf.status_code == 400

        scanned_pdf = _make_sample_pdf_bytes("")
        scan_resp = await api_client.post(
            "/resume/upload",
            headers=ha,
            files={"file": ("scan.pdf", scanned_pdf, "application/pdf")},
        )
        assert scan_resp.status_code == 400
        assert "image-based" in scan_resp.json()["detail"].lower()

        # Redacted text preview hides email
        txt = await api_client.get(f"/resume/{resume_id}/text", headers=ha)
        assert txt.status_code == 200
        assert "private@example.com" not in txt.json()["redacted_text"]

        # Consent=False rejected BEFORE calling LLM
        no_consent = await api_client.post(
            "/resume/analyze",
            headers=ha,
            json={"resume_id": resume_id, "consent": False},
        )
        assert no_consent.status_code == 400

        # Ownership isolation: User B cannot access/delete User A's resume
        assert (await api_client.get(f"/resume/{resume_id}", headers=hb)).status_code == 404
        assert (await api_client.delete(f"/resume/{resume_id}", headers=hb)).status_code == 404

        # Missing Groq API key returns safe 503
        with patch("ai.llm_engine.llm_engine.generate_structured", new=AsyncMock(side_effect=LLMConfigurationError())):
            unconf = await api_client.post(
                "/resume/analyze",
                headers=ha,
                json={"resume_id": resume_id, "consent": True},
            )
            assert unconf.status_code == 503

        # Mocked successful analysis
        mock_result = LLMResult(
            parsed=_sample_ai_output(),
            model_used="openai/gpt-oss-120b",
            latency_ms=420,
            prompt_tokens=200,
            completion_tokens=150,
            total_tokens=350,
        )
        with patch("ai.llm_engine.llm_engine.generate_structured", new=AsyncMock(return_value=mock_result)):
            analyzed = await api_client.post(
                "/resume/analyze",
                headers=ha,
                json={"resume_id": resume_id, "consent": True},
            )
            assert analyzed.status_code == 200
            assert analyzed.json()["processing_status"] == "analyzed"
            assert analyzed.json()["analysis_metadata"]["model_used"] == "openai/gpt-oss-120b"

        # Sync preview does NOT mutate profile and omits percentage from CGPA
        prev = await api_client.get(f"/resume/{resume_id}/sync-preview", headers=ha)
        assert prev.status_code == 200
        fp_names = {f["field"] for f in prev.json()["field_proposals"]}
        assert "college" in fp_names
        assert "cgpa" not in fp_names  # 91.4% must NOT become CGPA!

        # Apply only approved college + Python skill
        sync = await api_client.post(
            f"/resume/{resume_id}/sync",
            headers=ha,
            json={
                "expected_profile_updated_at": prev.json()["profile_updated_at"],
                "approved_fields": ["college"],
                "skills_to_import": [{"name": "Python", "proficiency_level": 0.6}],
            },
        )
        assert sync.status_code == 200
        assert sync.json()["applied_fields"] == ["college"]
        assert sync.json()["imported_skills"] == ["Python"]

        me = (await api_client.get("/users/me", headers=ha)).json()
        assert me["college"] == "Example Institute"

        # Delete resume preserves imported profile & skills
        del_resp = await api_client.delete(f"/resume/{resume_id}", headers=ha)
        assert del_resp.status_code == 204
        assert (await api_client.get(f"/resume/{resume_id}", headers=ha)).status_code == 404
        assert (await api_client.get("/users/me", headers=ha)).json()["college"] == "Example Institute"
        skills = (await api_client.get("/users/me/skills", headers=ha)).json()
        assert len(skills) == 1
        assert skills[0]["source"] == "resume"
