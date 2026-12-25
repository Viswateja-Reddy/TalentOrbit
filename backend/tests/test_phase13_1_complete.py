"""Comprehensive backend tests for Phase 13.1 refinements."""

import uuid

from httpx import AsyncClient
import pymupdf
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_role import CareerRole, RoleSkillRequirement
from models.practice_test import PracticeTest
from models.skill import Skill
from models.user import User
from sqlalchemy import select
from services.coordination_service import CoordinationEvent, coordination_bus


async def _register(client: AsyncClient, tag: str) -> tuple[dict[str, str], str]:
    email = f"{tag}_{uuid.uuid4().hex[:8]}@example.com"
    r = await client.post(
        "/auth/register",
        json={"full_name": f"P131 {tag}", "email": email, "password": "StrongPassword123!"},
    )
    assert r.status_code in (200, 201), r.text
    token = r.json().get("access_token")
    if not token:
        lr = await client.post("/auth/login", json={"email": email, "password": "StrongPassword123!"})
        assert lr.status_code == 200
        token = lr.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, email


@pytest.mark.asyncio
async def test_phase13_1_dashboard_preferences_and_isolation(api_client: AsyncClient):
    ha, _ = await _register(api_client, "prefa")
    hb, _ = await _register(api_client, "prefb")

    # Defaults returned
    d0 = await api_client.get("/dashboard/preferences", headers=ha)
    assert d0.status_code == 200 and d0.json()["density"] == "comfortable"

    # Update user A prefs
    upd = await api_client.patch(
        "/dashboard/preferences",
        headers=ha,
        json={"density": "compact", "widgets": [{"id": "readiness_hero", "label": "Hero", "visible": True}]},
    )
    assert upd.status_code == 200 and upd.json()["density"] == "compact"

    # User B unaffected
    db_pref = await api_client.get("/dashboard/preferences", headers=hb)
    assert db_pref.status_code == 200 and db_pref.json()["density"] == "comfortable"

    # Coordination status endpoint accessible
    cs = await api_client.get("/dashboard/coordination-status", headers=ha)
    assert cs.status_code == 200 and "events" in cs.json()


@pytest.mark.asyncio
async def test_phase13_1_additional_goal_mode_baseline_accuracy(api_client: AsyncClient, db_session: AsyncSession):
    ha, email = await _register(api_client, "goalmode")
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()

    # Seed 2 already-completed assessments
    for i in range(2):
        db_session.add(
            PracticeTest(
                user_id=user.id,
                title=f"Prior Test {i}",
                topic="SQL",
                status="submitted",
                total_questions=10,
                correct_answers=8,
                score=80.0,
            )
        )
    await db_session.commit()

    # Goal: complete 2 ADDITIONAL assessments (baseline=2, target=4, current=2 -> 0%)
    g = await api_client.post(
        "/goals",
        headers=ha,
        json={
            "title": "Complete 2 more tests",
            "goal_type": "assessments_completed",
            "target_value": 2,
            "target_mode": "additional",
        },
    )
    assert g.status_code == 201, g.text
    gd = g.json()
    assert gd["starting_value"] == 2.0
    assert gd["target_value"] == 4.0
    assert gd["current_value"] == 2.0
    assert gd["progress_pct"] == 0.0

    # Complete 1 more assessment -> current=3 -> progress MUST equal 50%
    db_session.add(
        PracticeTest(
            user_id=user.id,
            title="New Test",
            topic="SQL",
            status="submitted",
            total_questions=10,
            correct_answers=9,
            score=90.0,
        )
    )
    await db_session.commit()

    lst = (await api_client.get("/goals", headers=ha)).json()["goals"]
    matched = [x for x in lst if x["id"] == gd["id"]][0]
    assert matched["current_value"] == 3.0
    assert matched["progress_pct"] == 50.0


@pytest.mark.asyncio
async def test_phase13_1_actions_projections_compare_insights_and_custom_pdf(
    api_client: AsyncClient, db_session: AsyncSession
):
    sfx = uuid.uuid4().hex[:6]
    sk = Skill(name="SQL", normalized_name=f"sql_{sfx}", category="Database")
    role = CareerRole(title="Data Engineer", normalized_title=f"de_{sfx}")
    db_session.add_all([sk, role])
    await db_session.flush()
    db_session.add(RoleSkillRequirement(role_id=role.id, skill_id=sk.id, required_proficiency=0.8, importance_weight=1.0))
    await db_session.commit()

    ha, _ = await _register(api_client, "p131full")
    hb, _ = await _register(api_client, "p131other")

    # Action center filters & snooze/restore
    a_act = await api_client.get("/analytics/actions?state=active", headers=ha)
    assert a_act.status_code == 200
    await api_client.patch(
        "/analytics/actions/onboarding:analyze_resume",
        headers=ha,
        json={"state": "snoozed", "snooze_days": 3, "title": "Upload resume"},
    )
    a_snz = await api_client.get("/analytics/actions?state=snoozed", headers=ha)
    assert a_snz.status_code == 200
    await api_client.patch(
        "/analytics/actions/onboarding:analyze_resume",
        headers=ha,
        json={"state": "active"},
    )

    # Heatmap 7d & 365d
    assert (await api_client.get("/analytics/heatmap?days=7", headers=ha)).status_code == 200
    assert (await api_client.get("/analytics/heatmap?days=365", headers=ha)).status_code == 200

    # Projections & Compare Periods
    proj = await api_client.get(f"/analytics/projections?role_id={role.id}&horizon_days=30&weekly_hours=12", headers=ha)
    assert proj.status_code == 200 and proj.json()["horizon_days"] == 30
    cmp = await api_client.post(
        "/analytics/compare/periods",
        headers=ha,
        json={"range_a": "30d", "range_b": "90d", "role_id": str(role.id)},
    )
    assert cmp.status_code == 200 and "assessments" in cmp.json()

    # Insights generate, history, isolation, delete
    await api_client.post(
        "/analytics/insights/generate",
        headers=ha,
        json={"role_id": str(role.id), "ai_consent": False, "force_refresh": True},
    )
    hist = await api_client.get("/analytics/insights/history", headers=ha)
    assert hist.status_code == 200 and hist.json()["total"] >= 1
    ins_id = hist.json()["history"][0]["id"]
    assert (await api_client.delete(f"/analytics/insights/{ins_id}", headers=hb)).status_code == 404
    assert (await api_client.delete(f"/analytics/insights/{ins_id}", headers=ha)).status_code == 200

    # Custom Report Builder PDF verified with PyMuPDF
    pdf_resp = await api_client.post(
        "/analytics/reports/custom",
        headers=ha,
        json={
            "role_id": str(role.id),
            "title": "Executive Q4 Readiness Brief",
            "sections": ["readiness", "skills", "insights", "methodology"],
            "ai_consent": False,
        },
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    doc = pymupdf.open(stream=pdf_resp.content, filetype="pdf")
    assert len(doc) >= 2
    txt = "\n".join(p.get_text() for p in doc)
    doc.close()
    assert "Executive Q4 Readiness Brief" in txt
