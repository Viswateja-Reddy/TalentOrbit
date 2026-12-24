"""Strictly isolated Career Scenario Simulation service (Phase 12.1).

NEVER modifies UserSkill, CareerTwin, SkillEvidence, PracticeTest, Interview,
or Roadmap records. Only persists isolated rows inside ``career_scenarios``.
Supports full CRUD, smart duplicate numbering, revision history, rebasing,
projection-vs-actual comparison, roadmap preview, and CSV/JSON export.
"""

from datetime import datetime, timezone
import csv
import io
import json
import re
from typing import Any, Optional
import uuid

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career_role import CareerRole
from models.company import Company
from models.readiness import ReadinessHistory
from models.scenario import CareerScenario
from models.user import User
from services.readiness_service import load_role_requirements_with_user_skills
from utils.readiness_scoring import compute_role_skill_readiness
from utils.scenario_projection import (
    LEARNING_STRATEGIES,
    compute_skill_sensitivity,
    compute_study_capacity,
    simulate_strategy_outcome,
)

_COPY_SUFFIX_RE = re.compile(r"(?:\s+\(Copy(?:\s+\d+)?\))+$", re.IGNORECASE)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _csv_safe(value: Any) -> Any:
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value


def _next_copy_name(original_name: str, existing_names: set[str]) -> str:
    """Return smart non-nested copy name like ``Name (Copy 1)``, ``Name (Copy 2)``."""
    base = _COPY_SUFFIX_RE.sub("", (original_name or "Scenario").strip()).strip() or "Scenario"
    idx = 1
    while True:
        candidate = f"{base} (Copy {idx})"[:200]
        if candidate not in existing_names:
            return candidate
        idx += 1


def _serialize_scenario(sc: CareerScenario, role_map: dict, company_map: Optional[dict] = None) -> dict:
    assumptions = dict(sc.assumptions or {})
    version_history = list(assumptions.get("version_history") or [])
    is_legacy = "strategy_id" not in assumptions
    return {
        "id": str(sc.id),
        "scenario_name": sc.scenario_name,
        "strategy_description": sc.strategy_description,
        "role_id": str(sc.role_id) if sc.role_id else None,
        "role_title": role_map.get(sc.role_id),
        "company_id": str(sc.company_id) if sc.company_id else None,
        "company_name": company_map.get(sc.company_id) if company_map else None,
        "baseline_readiness": round(float(sc.baseline_readiness) * 100.0, 2),
        "predicted_readiness": round(float(sc.predicted_readiness) * 100.0, 2),
        "improvement_pts": round((float(sc.predicted_readiness) - float(sc.baseline_readiness)) * 100.0, 2),
        "projected_skill_levels": sc.projected_skill_levels or {},
        "assumptions": assumptions,
        "strategy_id": assumptions.get("strategy_id") or "balanced",
        "study_days_per_week": assumptions.get("study_days_per_week") or 5,
        "daily_minutes": assumptions.get("daily_minutes") or 90,
        "usable_hours": assumptions.get("usable_hours"),
        "conservative_score": assumptions.get("conservative_score"),
        "optimistic_score": assumptions.get("optimistic_score"),
        "skill_overrides": assumptions.get("skill_overrides") or {},
        "version_count": max(1, len(version_history)),
        "version_history": version_history,
        "is_legacy": is_legacy,
        "estimated_duration_weeks": sc.estimated_duration_weeks,
        "created_at": sc.created_at.isoformat() if sc.created_at else None,
        "updated_at": assumptions.get("updated_at") or (sc.created_at.isoformat() if sc.created_at else None),
        "is_hypothetical": True,
    }


async def _load_maps(db: AsyncSession) -> tuple[dict, dict]:
    role_map = {r.id: r.title for r in (await db.execute(select(CareerRole))).scalars().all()}
    comp_map = {c.id: c.name for c in (await db.execute(select(Company))).scalars().all()}
    return role_map, comp_map


async def _get_owned_scenario(db: AsyncSession, user_id: uuid.UUID, scenario_id: uuid.UUID) -> CareerScenario:
    sc = (
        await db.execute(
            select(CareerScenario).where(CareerScenario.id == scenario_id, CareerScenario.user_id == user_id)
        )
    ).scalar_one_or_none()
    if sc is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return sc


async def preview_what_if_scenario(
    db: AsyncSession,
    *,
    user: User,
    role_id: uuid.UUID,
    skill_overrides: dict[str, float],
    duration_weeks: int = 12,
    study_days_per_week: int = 5,
    daily_minutes: int = 90,
    strategy_id: str = "balanced",
    custom_allocation: Optional[dict[str, float]] = None,
) -> dict:
    role, base_reqs = await load_role_requirements_with_user_skills(db, user_id=user.id, role_id=role_id)
    base_res = compute_role_skill_readiness(base_reqs)
    base_score = base_res["score"] or 0.0

    # Clone requirements cleanly — NEVER mutate authoritative objects
    sim_reqs = []
    for r in base_reqs:
        sid = str(r["skill_id"])
        sname = r["skill_name"]
        override = skill_overrides.get(sid)
        if override is None:
            override = skill_overrides.get(sname)
        sim_val = max(0.0, min(100.0, float(override))) if override is not None else r["current_proficiency"]
        sim_reqs.append({**r, "current_proficiency": sim_val})

    sim_res = compute_role_skill_readiness(sim_reqs)
    sim_score = sim_res["score"] or 0.0
    capacity = compute_study_capacity(duration_weeks, study_days_per_week, daily_minutes)
    strategy_out = simulate_strategy_outcome(
        requirements=sim_reqs,
        strategy_id=strategy_id,
        usable_hours=capacity["usable_hours"],
        custom_allocation=custom_allocation,
    )
    impacts = compute_skill_sensitivity(base_reqs)

    return {
        "mode": "simulation_only",
        "notice": "Simulation Mode — Your actual profile and Career Twin are unchanged.",
        "role_id": str(role.id),
        "role_title": role.title,
        "baseline_readiness": base_score,
        "simulated_readiness": sim_score,
        "immediate_delta_pts": round(sim_score - base_score, 2),
        "capacity": capacity,
        "strategy_projection": strategy_out,
        "skill_impacts": impacts[:12],
        "baseline_skills": base_res["skill_details"],
        "simulated_skills": sim_res["skill_details"],
    }


async def compare_all_strategies(
    db: AsyncSession,
    *,
    user: User,
    role_id: uuid.UUID,
    duration_weeks: int = 12,
    study_days_per_week: int = 5,
    daily_minutes: int = 90,
    custom_allocation: Optional[dict[str, float]] = None,
) -> dict:
    role, base_reqs = await load_role_requirements_with_user_skills(db, user_id=user.id, role_id=role_id)
    capacity = compute_study_capacity(duration_weeks, study_days_per_week, daily_minutes)
    results = []
    for sid in LEARNING_STRATEGIES:
        results.append(
            simulate_strategy_outcome(
                requirements=base_reqs,
                strategy_id=sid,
                usable_hours=capacity["usable_hours"],
            )
        )
    if custom_allocation:
        try:
            results.append(
                simulate_strategy_outcome(
                    requirements=base_reqs,
                    strategy_id="custom",
                    usable_hours=capacity["usable_hours"],
                    custom_allocation=custom_allocation,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    results.sort(key=lambda x: x["projected_score"], reverse=True)
    return {
        "role_id": str(role.id),
        "role_title": role.title,
        "capacity": capacity,
        "strategies": results,
    }


async def create_saved_scenario(
    db: AsyncSession,
    *,
    user: User,
    scenario_name: str,
    role_id: uuid.UUID,
    company_id: Optional[uuid.UUID],
    skill_overrides: dict[str, float],
    duration_weeks: int,
    study_days_per_week: int,
    daily_minutes: int,
    strategy_id: str,
    strategy_description: Optional[str] = None,
) -> dict:
    preview = await preview_what_if_scenario(
        db,
        user=user,
        role_id=role_id,
        skill_overrides=skill_overrides,
        duration_weeks=duration_weeks,
        study_days_per_week=study_days_per_week,
        daily_minutes=daily_minutes,
        strategy_id=strategy_id,
    )
    if company_id is not None:
        comp = (await db.execute(select(Company).where(Company.id == company_id))).scalar_one_or_none()
        if comp is None:
            raise HTTPException(status_code=404, detail="Company not found.")

    now_iso = _utc_now_iso()
    proj_score = preview["strategy_projection"]["projected_score"]
    sc = CareerScenario(
        user_id=user.id,
        role_id=role_id,
        company_id=company_id,
        scenario_name=scenario_name.strip()[:200],
        strategy_description=strategy_description or preview["strategy_projection"]["description"],
        baseline_readiness=round(max(0.0, min(1.0, preview["baseline_readiness"] / 100.0)), 4),
        predicted_readiness=round(max(0.0, min(1.0, proj_score / 100.0)), 4),
        projected_skill_levels={
            s["skill_name"]: s["current_proficiency"] for s in preview["simulated_skills"]
        },
        assumptions={
            "strategy_id": strategy_id,
            "skill_overrides": skill_overrides,
            "study_days_per_week": study_days_per_week,
            "daily_minutes": daily_minutes,
            "usable_hours": preview["capacity"]["usable_hours"],
            "conservative_score": preview["strategy_projection"]["conservative_score"],
            "optimistic_score": preview["strategy_projection"]["optimistic_score"],
            "updated_at": now_iso,
            "version_history": [
                {
                    "version": 1,
                    "timestamp": now_iso,
                    "action": "created",
                    "scenario_name": scenario_name.strip()[:200],
                    "strategy_id": strategy_id,
                    "duration_weeks": max(1, min(52, int(duration_weeks))),
                    "baseline_readiness": preview["baseline_readiness"],
                    "predicted_readiness": proj_score,
                }
            ],
        },
        estimated_duration_weeks=max(1, min(52, int(duration_weeks))),
    )
    db.add(sc)
    await db.commit()
    await db.refresh(sc)
    role_map, comp_map = await _load_maps(db)
    return _serialize_scenario(sc, role_map, comp_map)


async def list_saved_scenarios(db: AsyncSession, *, user_id: uuid.UUID) -> list[dict]:
    rows = (
        await db.execute(
            select(CareerScenario)
            .where(CareerScenario.user_id == user_id)
            .order_by(desc(CareerScenario.created_at))
        )
    ).scalars().all()
    role_map, comp_map = await _load_maps(db)
    return [_serialize_scenario(r, role_map, comp_map) for r in rows]


async def get_saved_scenario(db: AsyncSession, *, user_id: uuid.UUID, scenario_id: uuid.UUID) -> dict:
    sc = await _get_owned_scenario(db, user_id, scenario_id)
    role_map, comp_map = await _load_maps(db)
    return _serialize_scenario(sc, role_map, comp_map)


async def update_saved_scenario(
    db: AsyncSession,
    *,
    user: User,
    scenario_id: uuid.UUID,
    scenario_name: Optional[str] = None,
    strategy_description: Optional[str] = None,
    skill_overrides: Optional[dict[str, float]] = None,
    duration_weeks: Optional[int] = None,
    study_days_per_week: Optional[int] = None,
    daily_minutes: Optional[int] = None,
    strategy_id: Optional[str] = None,
) -> dict:
    sc = await _get_owned_scenario(db, user.id, scenario_id)
    assumptions = dict(sc.assumptions or {})
    history = list(assumptions.get("version_history") or [])

    if scenario_name is not None and scenario_name.strip():
        sc.scenario_name = scenario_name.strip()[:200]
    if strategy_description is not None:
        sc.strategy_description = strategy_description[:1000]

    new_overrides = skill_overrides if skill_overrides is not None else dict(assumptions.get("skill_overrides") or {})
    new_weeks = max(1, min(52, int(duration_weeks if duration_weeks is not None else (sc.estimated_duration_weeks or 12))))
    new_days = max(1, min(7, int(study_days_per_week if study_days_per_week is not None else (assumptions.get("study_days_per_week") or 5))))
    new_mins = max(15, min(480, int(daily_minutes if daily_minutes is not None else (assumptions.get("daily_minutes") or 90))))
    new_strat = strategy_id or assumptions.get("strategy_id") or "balanced"

    recompute_needed = any(
        x is not None for x in (skill_overrides, duration_weeks, study_days_per_week, daily_minutes, strategy_id)
    )
    if recompute_needed and sc.role_id is not None:
        preview = await preview_what_if_scenario(
            db,
            user=user,
            role_id=sc.role_id,
            skill_overrides=new_overrides,
            duration_weeks=new_weeks,
            study_days_per_week=new_days,
            daily_minutes=new_mins,
            strategy_id=new_strat,
        )
        proj_score = preview["strategy_projection"]["projected_score"]
        sc.baseline_readiness = round(max(0.0, min(1.0, preview["baseline_readiness"] / 100.0)), 4)
        sc.predicted_readiness = round(max(0.0, min(1.0, proj_score / 100.0)), 4)
        sc.projected_skill_levels = {
            s["skill_name"]: s["current_proficiency"] for s in preview["simulated_skills"]
        }
        assumptions["usable_hours"] = preview["capacity"]["usable_hours"]
        assumptions["conservative_score"] = preview["strategy_projection"]["conservative_score"]
        assumptions["optimistic_score"] = preview["strategy_projection"]["optimistic_score"]

    sc.estimated_duration_weeks = new_weeks
    now_iso = _utc_now_iso()
    assumptions.update({
        "strategy_id": new_strat,
        "skill_overrides": new_overrides,
        "study_days_per_week": new_days,
        "daily_minutes": new_mins,
        "updated_at": now_iso,
    })
    history.append({
        "version": len(history) + 1,
        "timestamp": now_iso,
        "action": "updated" if recompute_needed else "renamed",
        "scenario_name": sc.scenario_name,
        "strategy_id": new_strat,
        "duration_weeks": new_weeks,
        "baseline_readiness": round(float(sc.baseline_readiness) * 100.0, 2),
        "predicted_readiness": round(float(sc.predicted_readiness) * 100.0, 2),
    })
    assumptions["version_history"] = history[-25:]
    sc.assumptions = assumptions
    await db.commit()
    await db.refresh(sc)
    role_map, comp_map = await _load_maps(db)
    return _serialize_scenario(sc, role_map, comp_map)


async def compare_saved_scenarios(
    db: AsyncSession, *, user_id: uuid.UUID, scenario_ids: list[uuid.UUID]
) -> dict:
    if len(scenario_ids) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 scenarios to compare.")
    if len(scenario_ids) > 4:
        raise HTTPException(status_code=400, detail="You can compare up to 4 scenarios at a time.")
    role_map, comp_map = await _load_maps(db)
    items = []
    for sid in scenario_ids:
        sc = await _get_owned_scenario(db, user_id, sid)
        items.append(_serialize_scenario(sc, role_map, comp_map))
    all_skills = sorted({k for it in items for k in (it.get("projected_skill_levels") or {}).keys()})
    skill_matrix = [
        {
            "skill_name": sk,
            "values": {it["id"]: (it.get("projected_skill_levels") or {}).get(sk) for it in items},
        }
        for sk in all_skills
    ]
    return {"scenarios": items, "skill_matrix": skill_matrix}


async def rebase_scenario_preview(db: AsyncSession, *, user: User, scenario_id: uuid.UUID) -> dict:
    sc = await _get_owned_scenario(db, user.id, scenario_id)
    if sc.role_id is None:
        raise HTTPException(status_code=400, detail="Scenario has no target role to rebase against.")
    assumptions = dict(sc.assumptions or {})
    preview = await preview_what_if_scenario(
        db,
        user=user,
        role_id=sc.role_id,
        skill_overrides=dict(assumptions.get("skill_overrides") or {}),
        duration_weeks=int(sc.estimated_duration_weeks or 12),
        study_days_per_week=int(assumptions.get("study_days_per_week") or 5),
        daily_minutes=int(assumptions.get("daily_minutes") or 90),
        strategy_id=assumptions.get("strategy_id") or "balanced",
    )
    old_base = round(float(sc.baseline_readiness) * 100.0, 2)
    old_pred = round(float(sc.predicted_readiness) * 100.0, 2)
    new_base = preview["baseline_readiness"]
    new_pred = preview["strategy_projection"]["projected_score"]
    return {
        "scenario_id": str(sc.id),
        "scenario_name": sc.scenario_name,
        "old_baseline": old_base,
        "new_baseline": new_base,
        "baseline_change_pts": round(new_base - old_base, 2),
        "old_predicted": old_pred,
        "new_predicted": new_pred,
        "predicted_change_pts": round(new_pred - old_pred, 2),
        "notice": "Preview only — confirm rebase to update this saved scenario.",
    }


async def rebase_scenario_confirm(db: AsyncSession, *, user: User, scenario_id: uuid.UUID) -> dict:
    sc = await _get_owned_scenario(db, user.id, scenario_id)
    if sc.role_id is None:
        raise HTTPException(status_code=400, detail="Scenario has no target role to rebase against.")
    assumptions = dict(sc.assumptions or {})
    preview = await preview_what_if_scenario(
        db,
        user=user,
        role_id=sc.role_id,
        skill_overrides=dict(assumptions.get("skill_overrides") or {}),
        duration_weeks=int(sc.estimated_duration_weeks or 12),
        study_days_per_week=int(assumptions.get("study_days_per_week") or 5),
        daily_minutes=int(assumptions.get("daily_minutes") or 90),
        strategy_id=assumptions.get("strategy_id") or "balanced",
    )
    proj_score = preview["strategy_projection"]["projected_score"]
    sc.baseline_readiness = round(max(0.0, min(1.0, preview["baseline_readiness"] / 100.0)), 4)
    sc.predicted_readiness = round(max(0.0, min(1.0, proj_score / 100.0)), 4)
    sc.projected_skill_levels = {
        s["skill_name"]: s["current_proficiency"] for s in preview["simulated_skills"]
    }
    now_iso = _utc_now_iso()
    history = list(assumptions.get("version_history") or [])
    history.append({
        "version": len(history) + 1,
        "timestamp": now_iso,
        "action": "rebased",
        "scenario_name": sc.scenario_name,
        "strategy_id": assumptions.get("strategy_id") or "balanced",
        "duration_weeks": sc.estimated_duration_weeks,
        "baseline_readiness": preview["baseline_readiness"],
        "predicted_readiness": proj_score,
    })
    assumptions.update({
        "usable_hours": preview["capacity"]["usable_hours"],
        "conservative_score": preview["strategy_projection"]["conservative_score"],
        "optimistic_score": preview["strategy_projection"]["optimistic_score"],
        "updated_at": now_iso,
        "rebased_at": now_iso,
        "version_history": history[-25:],
    })
    sc.assumptions = assumptions
    await db.commit()
    await db.refresh(sc)
    role_map, comp_map = await _load_maps(db)
    return _serialize_scenario(sc, role_map, comp_map)


async def get_projection_vs_actual(db: AsyncSession, *, user_id: uuid.UUID, scenario_id: uuid.UUID) -> dict:
    sc = await _get_owned_scenario(db, user_id, scenario_id)
    stmt = select(ReadinessHistory).where(ReadinessHistory.user_id == user_id)
    if sc.role_id is not None:
        stmt = stmt.where(ReadinessHistory.role_id == sc.role_id)
    snaps = (await db.execute(stmt.order_by(ReadinessHistory.created_at.asc()))).scalars().all()
    actual_points = [
        {
            "id": str(s.id),
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "actual_readiness": round(float(s.role_readiness_score) * 100.0, 2),
            "preparation_progress": round(float(s.preparation_progress_score), 2),
        }
        for s in snaps
    ]
    baseline = round(float(sc.baseline_readiness) * 100.0, 2)
    projected = round(float(sc.predicted_readiness) * 100.0, 2)
    latest_actual = actual_points[-1]["actual_readiness"] if actual_points else None
    gap_to_projection = round(projected - latest_actual, 2) if latest_actual is not None else None
    return {
        "scenario_id": str(sc.id),
        "scenario_name": sc.scenario_name,
        "baseline_readiness": baseline,
        "projected_readiness": projected,
        "duration_weeks": sc.estimated_duration_weeks,
        "latest_actual_readiness": latest_actual,
        "gap_to_projection_pts": gap_to_projection,
        "actual_history": actual_points,
        "status": (
            "no_actual_snapshots"
            if latest_actual is None
            else "on_or_above_projection"
            if latest_actual >= projected
            else "in_progress"
        ),
    }


async def get_scenario_roadmap_preview(db: AsyncSession, *, user_id: uuid.UUID, scenario_id: uuid.UUID) -> dict:
    sc = await _get_owned_scenario(db, user_id, scenario_id)
    role_map, _ = await _load_maps(db)
    assumptions = dict(sc.assumptions or {})
    weeks = max(1, int(sc.estimated_duration_weeks or 12))
    usable = float(assumptions.get("usable_hours") or (weeks * 5 * 1.5 * 0.85))
    overrides = dict(assumptions.get("skill_overrides") or {})
    return {
        "scenario_id": str(sc.id),
        "scenario_name": sc.scenario_name,
        "role_title": role_map.get(sc.role_id),
        "recommended_weeks": weeks,
        "hours_per_week": round(usable / weeks, 1),
        "strategy_id": assumptions.get("strategy_id") or "balanced",
        "override_skill_count": len(overrides),
        "projected_readiness": round(float(sc.predicted_readiness) * 100.0, 2),
        "notice": "Preview only — creating a live roadmap will not alter this saved scenario.",
    }


async def export_scenario(
    db: AsyncSession, *, user_id: uuid.UUID, scenario_id: uuid.UUID, fmt: str = "json"
) -> tuple[str, str, str]:
    sc_data = await get_saved_scenario(db, user_id=user_id, scenario_id=scenario_id)
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", sc_data["scenario_name"]).strip("_") or "scenario"
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Field", "Value"])
        for k in ("scenario_name", "role_title", "strategy_id", "baseline_readiness", "predicted_readiness", "improvement_pts", "estimated_duration_weeks", "usable_hours", "created_at"):
            writer.writerow([_csv_safe(k), _csv_safe(sc_data.get(k))])
        writer.writerow([])
        writer.writerow(["Skill", "Projected Proficiency %"])
        for sk, val in sorted((sc_data.get("projected_skill_levels") or {}).items()):
            writer.writerow([_csv_safe(sk), _csv_safe(val)])
        return buf.getvalue(), "text/csv; charset=utf-8", f"{safe_name}.csv"
    return json.dumps(sc_data, indent=2), "application/json", f"{safe_name}.json"


async def delete_saved_scenario(db: AsyncSession, *, user_id: uuid.UUID, scenario_id: uuid.UUID) -> dict:
    sc = await _get_owned_scenario(db, user_id, scenario_id)
    await db.delete(sc)
    await db.commit()
    return {"id": str(scenario_id), "deleted": True}


async def duplicate_saved_scenario(db: AsyncSession, *, user_id: uuid.UUID, scenario_id: uuid.UUID) -> dict:
    orig = await _get_owned_scenario(db, user_id, scenario_id)
    existing_rows = (
        await db.execute(select(CareerScenario.scenario_name).where(CareerScenario.user_id == user_id))
    ).scalars().all()
    new_name = _next_copy_name(orig.scenario_name, set(existing_rows))
    now_iso = _utc_now_iso()
    assumptions = dict(orig.assumptions or {})
    assumptions["updated_at"] = now_iso
    assumptions["copied_from_id"] = str(orig.id)
    assumptions["version_history"] = [
        {
            "version": 1,
            "timestamp": now_iso,
            "action": "duplicated",
            "scenario_name": new_name,
            "strategy_id": assumptions.get("strategy_id") or "balanced",
            "duration_weeks": orig.estimated_duration_weeks,
            "baseline_readiness": round(float(orig.baseline_readiness) * 100.0, 2),
            "predicted_readiness": round(float(orig.predicted_readiness) * 100.0, 2),
        }
    ]
    copy = CareerScenario(
        user_id=user_id,
        role_id=orig.role_id,
        company_id=orig.company_id,
        scenario_name=new_name,
        strategy_description=orig.strategy_description,
        baseline_readiness=orig.baseline_readiness,
        predicted_readiness=orig.predicted_readiness,
        projected_skill_levels=dict(orig.projected_skill_levels or {}),
        assumptions=assumptions,
        estimated_duration_weeks=orig.estimated_duration_weeks,
    )
    db.add(copy)
    await db.commit()
    await db.refresh(copy)
    role_map, comp_map = await _load_maps(db)
    return _serialize_scenario(copy, role_map, comp_map)
