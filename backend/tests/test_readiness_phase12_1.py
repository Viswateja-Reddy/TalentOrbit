"""Backend regression tests for Phase 12.1 (Problems 1, 2, and 3)."""

import uuid

from httpx import AsyncClient
import pymupdf
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_role import CareerRole, RoleSkillRequirement
from models.career_twin import CareerTwin
from models.career_twin_extensions import CareerTwinSkill
from models.company import Company
from models.skill import Skill
from models.user import User


async def _register(client: AsyncClient, tag: str) -> tuple[dict, str]:
    email = f"{tag}_{uuid.uuid4().hex[:8]}@example.com"
    r = await client.post(
        "/auth/register",
        json={"full_name": f"User {tag}", "email": email, "password": "StrongPassword123!"},
    )
    assert r.status_code in (200, 201), r.text
    token = r.json().get("access_token")
    if not token:
        lr = await client.post("/auth/login", json={"email": email, "password": "StrongPassword123!"})
        assert lr.status_code == 200, lr.text
        token = lr.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, email


async def _seed_roles(db: AsyncSession) -> dict[str, str]:
    sfx = uuid.uuid4().hex[:6]
    sk_py = Skill(name="Python", normalized_name=f"python_{sfx}", category="Backend")
    sk_sql = Skill(name="SQL", normalized_name=f"sql_{sfx}", category="Database")
    sk_react = Skill(name="React.js", normalized_name=f"react_{sfx}", category="Frontend")
    sk_docker = Skill(name="Docker", normalized_name=f"docker_{sfx}", category="DevOps")
    db.add_all([sk_py, sk_sql, sk_react, sk_docker])
    await db.flush()

    r_be = CareerRole(title="Backend Developer", normalized_title=f"backend_{sfx}")
    r_fs = CareerRole(title="Full Stack Developer", normalized_title=f"fullstack_{sfx}")
    comp = Company(name=f"Acme {sfx}", normalized_name=f"acme_{sfx}")
    db.add_all([r_be, r_fs, comp])
    await db.flush()

    db.add_all([
        RoleSkillRequirement(role_id=r_be.id, skill_id=sk_py.id, required_proficiency=0.8, importance_weight=1.0),
        RoleSkillRequirement(role_id=r_be.id, skill_id=sk_sql.id, required_proficiency=0.75, importance_weight=0.8),
        RoleSkillRequirement(role_id=r_be.id, skill_id=sk_docker.id, required_proficiency=0.6, importance_weight=0.5),
        RoleSkillRequirement(role_id=r_fs.id, skill_id=sk_py.id, required_proficiency=0.7, importance_weight=0.8),
        RoleSkillRequirement(role_id=r_fs.id, skill_id=sk_react.id, required_proficiency=0.8, importance_weight=1.0),
        RoleSkillRequirement(role_id=r_fs.id, skill_id=sk_sql.id, required_proficiency=0.65, importance_weight=0.6),
    ])
    await db.commit()
    return {
        "backend": str(r_be.id),
        "fullstack": str(r_fs.id),
        "company": str(comp.id),
        "py": str(sk_py.id),
    }


@pytest.mark.asyncio
async def test_phase12_1_history_persistence_and_dedup(api_client: AsyncClient, db_session: AsyncSession):
    seed = await _seed_roles(db_session)
    headers, email = await _register(api_client, "p12_1_hist")
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()

    # No evidence yet -> explicitly skipped (never falsely claiming created!)
    r0 = await api_client.post(f"/readiness/calculate?role_id={seed['backend']}", headers=headers)
    assert r0.status_code == 200
    d0 = r0.json()
    assert d0["snapshot_created"] is False
    assert d0["persistence_status"] == "skipped_no_evidence"
    assert d0["exclusion_reason"]

    # Add CareerTwin + demonstrated Python evidence
    twin = CareerTwin(user_id=user.id)
    db_session.add(twin)
    await db_session.flush()
    db_session.add(
        CareerTwinSkill(
            career_twin_id=twin.id,
            user_id=user.id,
            skill_id=uuid.UUID(seed["py"]),
            canonical_name="Python",
            demonstrated_score=70.0,
            self_reported_score=75.0,
            estimated_score=71.0,
            confidence_score=65.0,
            freshness_status="fresh",
        )
    )
    await db_session.commit()

    # First calculate WITH evidence -> created
    r1 = await api_client.post(f"/readiness/calculate?role_id={seed['backend']}", headers=headers)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["snapshot_created"] is True
    assert d1["persistence_status"] == "created"
    assert d1["snapshot_id"]

    # Second identical calculate -> reused_unchanged
    r2 = await api_client.post(f"/readiness/calculate?role_id={seed['backend']}", headers=headers)
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["snapshot_created"] is False
    assert d2["existing_snapshot_reused"] is True
    assert d2["persistence_status"] == "reused_unchanged"

    # Company-specific calculate -> creates distinct snapshot
    r3 = await api_client.post(
        f"/readiness/calculate?role_id={seed['backend']}&company_id={seed['company']}",
        headers=headers,
    )
    assert r3.status_code == 200
    assert r3.json()["snapshot_created"] is True

    # Filters: all vs general vs specific
    h_all = (await api_client.get("/readiness/history", headers=headers)).json()
    assert h_all["total"] == 2
    h_gen = (await api_client.get("/readiness/history?company_scope=general", headers=headers)).json()
    assert h_gen["total"] == 1
    h_spec = (
        await api_client.get(
            f"/readiness/history?company_scope=specific&company_id={seed['company']}",
            headers=headers,
        )
    ).json()
    assert h_spec["total"] == 1

    # Detail & compare endpoints
    snap_ids = [item["id"] for item in h_all["history"]]
    det = await api_client.get(f"/readiness/history/{snap_ids[0]}", headers=headers)
    assert det.status_code == 200
    assert "skill_snapshot" in det.json()
    cmp_res = await api_client.post(
        "/readiness/history/compare",
        headers=headers,
        json={"snapshot_a_id": snap_ids[0], "snapshot_b_id": snap_ids[1]},
    )
    assert cmp_res.status_code == 200
    assert "readiness_delta_pts" in cmp_res.json()


@pytest.mark.asyncio
async def test_phase12_1_scenario_crud_smart_copy_rebase_and_isolation(api_client: AsyncClient, db_session: AsyncSession):
    seed = await _seed_roles(db_session)
    headers_a, _ = await _register(api_client, "p12_1_sca")
    headers_b, _ = await _register(api_client, "p12_1_scb")

    created = await api_client.post(
        "/scenarios",
        headers=headers_a,
        json={
            "scenario_name": "90 day impact",
            "role_id": seed["backend"],
            "skill_overrides": {seed["py"]: 75},
            "duration_weeks": 12,
            "study_days_per_week": 5,
            "daily_minutes": 90,
            "strategy_id": "balanced",
        },
    )
    assert created.status_code == 201, created.text
    sid = created.json()["id"]

    # Detail open
    det = await api_client.get(f"/scenarios/{sid}", headers=headers_a)
    assert det.status_code == 200
    assert det.json()["version_count"] == 1

    # Cross-user isolation
    assert (await api_client.get(f"/scenarios/{sid}", headers=headers_b)).status_code == 404

    # Rename & update -> version increments
    upd = await api_client.patch(
        f"/scenarios/{sid}",
        headers=headers_a,
        json={"scenario_name": "90 day backend sprint", "duration_weeks": 10},
    )
    assert upd.status_code == 200
    assert upd.json()["scenario_name"] == "90 day backend sprint"
    assert upd.json()["version_count"] == 2

    # Smart duplicate numbering (never nested Copy Copy!)
    dup1 = await api_client.post(f"/scenarios/{sid}/duplicate", headers=headers_a)
    assert dup1.status_code == 201
    assert dup1.json()["scenario_name"] == "90 day backend sprint (Copy 1)"
    dup2 = await api_client.post(f"/scenarios/{dup1.json()['id']}/duplicate", headers=headers_a)
    assert dup2.status_code == 201
    assert dup2.json()["scenario_name"] == "90 day backend sprint (Copy 2)"

    # Compare 2 scenarios
    cmp = await api_client.post(
        "/scenarios/compare",
        headers=headers_a,
        json={"scenario_ids": [sid, dup1.json()["id"]]},
    )
    assert cmp.status_code == 200
    assert len(cmp.json()["scenarios"]) == 2

    # Rebase preview & confirm
    rp = await api_client.post(f"/scenarios/{sid}/rebase-preview", headers=headers_a)
    assert rp.status_code == 200
    rc = await api_client.post(f"/scenarios/{sid}/rebase", headers=headers_a)
    assert rc.status_code == 200
    assert rc.json()["version_count"] == 3

    # Projection vs Actual & Export CSV
    pva = await api_client.get(f"/scenarios/{sid}/projection-vs-actual", headers=headers_a)
    assert pva.status_code == 200
    assert "baseline_readiness" in pva.json()
    exp_csv = await api_client.get(f"/scenarios/{sid}/export?format=csv", headers=headers_a)
    assert exp_csv.status_code == 200
    assert "text/csv" in exp_csv.headers["content-type"]


@pytest.mark.asyncio
async def test_phase12_1_transition_insights_and_multipage_pdf(api_client: AsyncClient, db_session: AsyncSession):
    seed = await _seed_roles(db_session)
    headers, _ = await _register(api_client, "p12_1_tr")

    # Transition Analyzer (Full Stack -> Backend)
    tr = await api_client.post(
        "/readiness/career-paths/transition",
        headers=headers,
        json={
            "current_role_id": seed["fullstack"],
            "target_role_id": seed["backend"],
            "weekly_hours": 10,
        },
    )
    assert tr.status_code == 200, tr.text
    td = tr.json()
    assert td["shared_count"] == 2
    assert td["additional_count"] == 1
    assert td["transferable_unique_count"] == 1
    assert [s["skill_name"] for s in td["new_required_skills"]] == ["Docker"]
    assert 0.0 <= td["complexity"]["score"] <= 100.0
    assert len(td["learning_sequence"]) >= 3

    # Transition Advisor (no AI consent -> deterministic fallback)
    adv = await api_client.post(
        "/readiness/career-paths/transition/advisor",
        headers=headers,
        json={
            "current_role_id": seed["fullstack"],
            "target_role_id": seed["backend"],
            "weekly_hours": 10,
            "ai_consent": False,
        },
    )
    assert adv.status_code == 200
    assert adv.json()["source"] == "deterministic_engine"
    assert adv.json()["ai_consent_used"] is False

    # Insights endpoint
    ins = await api_client.get(f"/readiness/insights?role_id={seed['backend']}", headers=headers)
    assert ins.status_code == 200
    id_data = ins.json()
    assert "action_plans" in id_data and "days_7" in id_data["action_plans"]
    assert "priority_matrix" in id_data

    # Genuine multi-page PDF export verified with PyMuPDF
    pdf_resp = await api_client.get(
        f"/readiness/report/export?format=pdf&role_id={seed['backend']}",
        headers=headers,
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    doc = pymupdf.open(stream=pdf_resp.content, filetype="pdf")
    assert len(doc) >= 3
    text = "\n".join(p.get_text() for p in doc)
    doc.close()
    assert "Backend Developer" in text
    assert "Executive Summary" in text
    assert "7 / 14 / 30-Day Action Plan" in text
