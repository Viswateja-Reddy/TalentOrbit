"""Comprehensive backend tests for Phase 13 Dashboard, Analytics, Goals, Actions & PDF Reports."""

import uuid

from httpx import AsyncClient
import pymupdf
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_role import CareerRole, RoleSkillRequirement
from models.skill import Skill
from utils.analytics_math import (
    compute_assessment_accuracies,
    compute_effort_weighted_progress,
    compute_evaluated_average,
    compute_goal_progress,
    compute_period_delta,
    compute_scheduled_adherence,
)


async def _register(client: AsyncClient, tag: str) -> dict[str, str]:
    email = f"{tag}_{uuid.uuid4().hex[:8]}@example.com"
    r = await client.post(
        "/auth/register",
        json={"full_name": f"Phase13 {tag}", "email": email, "password": "StrongPassword123!"},
    )
    assert r.status_code in (200, 201), r.text
    token = r.json().get("access_token")
    if not token:
        lr = await client.post("/auth/login", json={"email": email, "password": "StrongPassword123!"})
        assert lr.status_code == 200
        token = lr.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_phase13_worked_math_examples():
    acc = compute_assessment_accuracies([{"correct": 8, "total": 10}, {"correct": 15, "total": 20}])
    assert acc["weighted_question_accuracy_pct"] == 76.67
    assert acc["unweighted_average_test_accuracy_pct"] == 77.5
    d = compute_period_delta(60.0, 75.0)
    assert d["absolute_change"] == 15.0 and d["relative_change_pct"] == 25.0
    assert compute_scheduled_adherence(8, 10) == 80.0
    assert compute_effort_weighted_progress(90, 300) == 30.0
    assert compute_goal_progress(40, 80, 60) == 50.0
    ev = compute_evaluated_average([80.0, None, 60.0])
    assert ev["average_score"] == 70.0 and ev["coverage_pct"] == 66.67


@pytest.mark.asyncio
async def test_phase13_dashboard_analytics_and_reports_end_to_end(api_client: AsyncClient, db_session: AsyncSession):
    sfx = uuid.uuid4().hex[:6]
    sk = Skill(name="Python", normalized_name=f"py_{sfx}", category="Backend")
    role = CareerRole(title="Backend Developer", normalized_title=f"be_{sfx}")
    db_session.add_all([sk, role])
    await db_session.flush()
    db_session.add(RoleSkillRequirement(role_id=role.id, skill_id=sk.id, required_proficiency=0.8, importance_weight=1.0))
    await db_session.commit()

    headers = await _register(api_client, "dash")

    # Dashboard endpoints
    dash = await api_client.get(f"/dashboard/overview?role_id={role.id}", headers=headers)
    assert dash.status_code == 200
    assert "kpis" in dash.json() and "focus_actions" in dash.json()

    assert (await api_client.get("/dashboard/today", headers=headers)).status_code == 200
    assert (await api_client.get("/dashboard/actions", headers=headers)).status_code == 200
    assert (await api_client.get("/dashboard/activity", headers=headers)).status_code == 200

    # All core Analytics endpoints
    for path in (
        "/analytics/options",
        f"/analytics/overview?role_id={role.id}",
        "/analytics/skills",
        "/analytics/learning",
        "/analytics/assessments",
        "/analytics/interviews",
        f"/analytics/readiness?role_id={role.id}",
        "/analytics/heatmap?days=90",
        "/analytics/timeline",
        "/analytics/cross-module",
        f"/analytics/insights?role_id={role.id}",
        "/analytics/actions",
    ):
        resp = await api_client.get(path, headers=headers)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"

    # Consent-gated AI Insights (no consent -> deterministic fallback)
    ins = await api_client.post(
        "/analytics/insights/generate",
        headers=headers,
        json={"role_id": str(role.id), "ai_consent": False, "force_refresh": True},
    )
    assert ins.status_code == 200
    assert ins.json()["generation_mode"] == "deterministic_fallback"

    # Multi-page PDF export verified with PyMuPDF
    pdf = await api_client.post("/analytics/reports/pdf", headers=headers, json={"role_id": str(role.id)})
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    doc = pymupdf.open(stream=pdf.content, filetype="pdf")
    assert len(doc) >= 3
    doc.close()

    # CSV & JSON exports
    csv_r = await api_client.post("/analytics/reports/csv", headers=headers, json={"role_id": str(role.id)})
    assert csv_r.status_code == 200 and "text/csv" in csv_r.headers["content-type"]
    json_r = await api_client.post("/analytics/reports/json", headers=headers, json={"role_id": str(role.id)})
    assert json_r.status_code == 200 and json_r.json()["schema_version"] == "analytics_report_v1"


@pytest.mark.asyncio
async def test_phase13_goals_crud_action_state_and_isolation(api_client: AsyncClient, db_session: AsyncSession):
    ha = await _register(api_client, "goala")
    hb = await _register(api_client, "goalb")

    # Create goal
    g = await api_client.post(
        "/goals",
        headers=ha,
        json={
            "title": "Complete 5 practice tests",
            "goal_type": "assessments_completed",
            "target_value": 5,
            "priority": "high",
        },
    )
    assert g.status_code == 201, g.text
    gid = g.json()["id"]

    # Cross-user isolation
    assert (await api_client.get(f"/goals/{gid}", headers=hb)).status_code == 404
    assert (await api_client.delete(f"/goals/{gid}", headers=hb)).status_code == 404

    # History & update & delete
    hist = await api_client.get(f"/goals/{gid}/history", headers=ha)
    assert hist.status_code == 200 and hist.json()["total"] >= 1
    upd = await api_client.patch(f"/goals/{gid}", headers=ha, json={"priority": "critical", "status": "paused"})
    assert upd.status_code == 200 and upd.json()["status"] == "paused"
    assert (await api_client.delete(f"/goals/{gid}", headers=ha)).status_code == 200

    # Action center snooze/dismiss
    st = await api_client.patch(
        "/analytics/actions/onboarding:analyze_resume",
        headers=ha,
        json={"state": "dismissed", "title": "Upload resume"},
    )
    assert st.status_code == 200 and st.json()["state"] == "dismissed"
