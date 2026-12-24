"""Deterministic Career Transition Intelligence Engine (Phase 12.1).

Builds rich, explainable role-to-role transition analysis using existing
knowledge datasets (`skill_prerequisites.json`, `learning_topics.json`,
`roadmap_projects.json`) — never fabricates proficiency or hiring claims.
"""

from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Optional

from utils.readiness_scoring import clamp_pct

_KB_DIR = Path(__file__).resolve().parents[2] / "data" / "knowledge_base"


@lru_cache(maxsize=1)
def _load_prerequisites() -> dict[str, list[str]]:
    path = _KB_DIR / "skill_prerequisites.json"
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        out: dict[str, list[str]] = {}
        for edge in raw.get("edges", []):
            skill = str(edge.get("skill") or "").strip()
            reqs = [str(r).strip() for r in edge.get("requires", []) if str(r).strip()]
            if skill:
                out[skill.lower()] = reqs
        return out
    except Exception:
        return {}


@lru_cache(maxsize=1)
def _load_learning_topics_by_skill() -> dict[str, list[dict[str, Any]]]:
    path = _KB_DIR / "learning_topics.json"
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = raw.get("topics", raw) if isinstance(raw, dict) else raw
        out: dict[str, list[dict[str, Any]]] = {}
        if isinstance(items, list):
            for t in items:
                sname = str(t.get("skill_name") or t.get("skill") or "").strip().lower()
                if not sname:
                    continue
                out.setdefault(sname, []).append({
                    "topic_id": t.get("topic_id") or t.get("id"),
                    "title": t.get("title") or t.get("topic_title") or "Core Concepts",
                    "difficulty": t.get("difficulty") or "intermediate",
                    "estimated_minutes": int(t.get("estimated_minutes") or 60),
                })
        return out
    except Exception:
        return {}


@lru_cache(maxsize=1)
def _load_roadmap_projects() -> list[dict[str, Any]]:
    path = _KB_DIR / "roadmap_projects.json"
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else raw.get("projects", [])
    except Exception:
        return []


def _enrich_skill_entry(
    req: dict,
    *,
    twin_map: dict[str, dict],
    current_req_map: dict[str, dict],
    prereq_map: dict[str, list[str]],
    user_met_names_lower: set[str],
    group: str,
) -> dict:
    sid = str(req["skill_id"])
    sname = str(req["skill_name"])
    s_low = sname.lower()
    ts = twin_map.get(sid) or {}
    cur_role_req = current_req_map.get(sid)

    self_rep = clamp_pct(ts.get("self_reported_score"))
    demo = clamp_pct(ts.get("demonstrated_score"))
    est = clamp_pct(ts.get("estimated_score"))
    conf = float(ts.get("confidence_score") or 0.0)
    freshness = ts.get("freshness_status") or "never_demonstrated"

    target_prof = float(req.get("target_proficiency") or 70.0)
    cur_role_target = float(cur_role_req["target_proficiency"]) if cur_role_req else None
    imp = round(float(req.get("importance_weight") or 0.5), 3)

    # Use demonstrated score first for authoritative gap; track estimate separately
    effective_cur = demo if demo is not None else None
    gap = round(max(0.0, target_prof - (effective_cur or 0.0)), 2)

    if effective_cur is not None and effective_cur >= target_prof:
        status = "meeting_target"
    elif effective_cur is not None:
        status = "below_target"
    elif est is not None or self_rep is not None:
        status = "unverified"
    else:
        status = "missing"

    prereqs = prereq_map.get(s_low, [])
    missing_prereqs = [p for p in prereqs if p.lower() not in user_met_names_lower]
    est_hours = round(gap * 0.45, 1) if gap > 0 else 0.0
    if missing_prereqs and group != "transferable_unique":
        est_hours = round(est_hours + len(missing_prereqs) * 4.0, 1)

    return {
        "skill_id": sid,
        "skill_name": sname,
        "category": req.get("category") or "General",
        "group": group,
        "importance_weight": imp,
        "current_role_target": round(cur_role_target, 2) if cur_role_target is not None else None,
        "target_proficiency": round(target_prof, 2),
        "user_self_reported": round(self_rep, 2) if self_rep is not None else None,
        "user_demonstrated": round(demo, 2) if demo is not None else None,
        "user_estimated": round(est, 2) if est is not None else None,
        "user_confidence": round(conf, 2),
        "user_freshness": freshness,
        "current_proficiency": round(effective_cur, 2) if effective_cur is not None else None,
        "proficiency_gap": gap,
        "status": status,
        "prerequisites": prereqs,
        "missing_prerequisites": missing_prereqs,
        "estimated_hours": est_hours,
        "priority_score": round((gap / 100.0) * imp * 100.0, 2),
    }


def compute_transition_complexity(
    *,
    shared_skills: list[dict],
    new_required_skills: list[dict],
    all_target_skills: list[dict],
) -> dict:
    """Explainable 35/25/20/10/10 Transition Complexity Index (0 = easiest, 100 = hardest)."""
    if not all_target_skills:
        return {
            "score": 0.0,
            "band": "straightforward",
            "factors": {},
            "explanation": "No target-role requirements configured.",
        }

    total_w = sum(max(0.01, s["importance_weight"]) for s in all_target_skills)
    unmet_w = sum(
        max(0.01, s["importance_weight"])
        for s in all_target_skills
        if s["status"] != "meeting_target"
    )
    unmet_ratio = unmet_w / total_w

    new_ratio = len(new_required_skills) / len(all_target_skills)
    avg_gap_norm = (
        sum(s["proficiency_gap"] for s in all_target_skills) / (len(all_target_skills) * 100.0)
    )
    skills_with_missing_prereqs = sum(1 for s in new_required_skills if s["missing_prerequisites"])
    prereq_ratio = skills_with_missing_prereqs / max(1, len(all_target_skills))
    unverified_ratio = sum(
        1 for s in all_target_skills if s["status"] in {"unverified", "missing"}
    ) / len(all_target_skills)

    raw_score = (
        unmet_ratio * 35.0
        + new_ratio * 25.0
        + avg_gap_norm * 20.0
        + prereq_ratio * 10.0
        + unverified_ratio * 10.0
    )
    score = round(max(0.0, min(100.0, raw_score)), 2)
    if score < 25:
        band = "straightforward"
    elif score < 50:
        band = "moderate"
    elif score < 75:
        band = "challenging"
    else:
        band = "major_pivot"

    return {
        "score": score,
        "band": band,
        "factors": {
            "unmet_target_weight_pts": round(unmet_ratio * 35.0, 2),
            "new_skill_ratio_pts": round(new_ratio * 25.0, 2),
            "proficiency_gap_pts": round(avg_gap_norm * 20.0, 2),
            "prerequisite_depth_pts": round(prereq_ratio * 10.0, 2),
            "unverified_evidence_pts": round(unverified_ratio * 10.0, 2),
        },
        "weights_pct": {
            "unmet_target_weight": 35,
            "new_skill_ratio": 25,
            "proficiency_gap": 20,
            "prerequisite_depth": 10,
            "unverified_evidence": 10,
        },
        "explanation": (
            f"Complexity {score}/100 ({band.replace('_', ' ')}): "
            f"{len(shared_skills)} shared skills, {len(new_required_skills)} new skills required, "
            f"{skills_with_missing_prereqs} skills with unmet prerequisites."
        ),
    }


def build_learning_sequence(
    target_skills: list[dict],
    target_role_title: str,
) -> list[dict]:
    """Generate a prerequisite-aware up-to-7-stage transition learning sequence."""
    topics_by_skill = _load_learning_topics_by_skill()
    projects = _load_roadmap_projects()

    needs_work = [s for s in target_skills if s["status"] != "meeting_target"]
    needs_work.sort(
        key=lambda s: (len(s["missing_prerequisites"]), -s["importance_weight"], -s["proficiency_gap"])
    )

    stage_defs = [
        ("Stage 1: Foundations & Prerequisites", "Build missing foundational prerequisites before tackling advanced target skills."),
        ("Stage 2: Core Target-Role Skills", "Close high-importance gaps in newly required target-role skills."),
        ("Stage 3: Transferable Skill Strengthening", "Elevate shared skills where your current level is below target proficiency."),
        ("Stage 4: Applied Depth & Architecture", "Deepen remaining secondary and specialization skills."),
        ("Stage 5: Portfolio Project Integration", "Apply target skills together in realistic role-aligned projects."),
        ("Stage 6: Assessment Verification", "Validate demonstrated skill levels via targeted practice assessments."),
        ("Stage 7: Interview Readiness & Mock Practice", "Practice explaining trade-offs and architecture in mock interviews."),
    ]

    buckets: list[list[dict]] = [[] for _ in range(7)]
    for s in needs_work:
        if s["missing_prerequisites"] and s["group"] == "new_required":
            buckets[0].append(s)
        elif s["group"] == "new_required" and s["importance_weight"] >= 0.65:
            buckets[1].append(s)
        elif s["group"] == "shared":
            buckets[2].append(s)
        else:
            buckets[3].append(s)

    # Ensure stages 1-4 remain meaningful if one bucket is empty while others have items
    stages = []
    for idx in range(4):
        items = buckets[idx]
        if not items:
            continue
        stage_skills = []
        stage_hours = 0.0
        for s in items:
            s_topics = topics_by_skill.get(s["skill_name"].lower(), [])[:2]
            stage_hours += s["estimated_hours"]
            stage_skills.append({
                "skill_id": s["skill_id"],
                "skill_name": s["skill_name"],
                "gap": s["proficiency_gap"],
                "estimated_hours": s["estimated_hours"],
                "missing_prerequisites": s["missing_prerequisites"],
                "suggested_topics": [t["title"] for t in s_topics],
            })
        stages.append({
            "stage_number": len(stages) + 1,
            "title": stage_defs[idx][0],
            "description": stage_defs[idx][1],
            "skills": stage_skills,
            "estimated_hours": round(stage_hours, 1),
        })

    # Stage 5: Matched Portfolio Projects
    needed_names = {s["skill_name"].lower() for s in needs_work}
    matched_projects = []
    for p in projects:
        p_skills = [str(sk).lower() for sk in p.get("skills", [])]
        overlap = len(set(p_skills) & needed_names)
        role_match = target_role_title.lower() in str(p.get("role_title") or "").lower()
        if overlap > 0 or role_match:
            matched_projects.append({
                "project_id": p.get("project_id"),
                "title": p.get("title"),
                "difficulty": p.get("difficulty", "intermediate"),
                "estimated_hours": round(float(p.get("estimated_minutes") or 240) / 60.0, 1),
                "skills": p.get("skills", []),
                "_score": overlap + (2 if role_match else 0),
            })
    matched_projects.sort(key=lambda x: x["_score"], reverse=True)
    top_projects = [{k: v for k, v in p.items() if k != "_score"} for p in matched_projects[:3]]

    stages.append({
        "stage_number": len(stages) + 1,
        "title": stage_defs[4][0],
        "description": stage_defs[4][1],
        "skills": [],
        "projects": top_projects,
        "estimated_hours": round(sum(p["estimated_hours"] for p in top_projects), 1),
    })

    # Stage 6 & 7
    stages.append({
        "stage_number": len(stages) + 1,
        "title": stage_defs[5][0],
        "description": stage_defs[5][1],
        "skills": [{"skill_id": s["skill_id"], "skill_name": s["skill_name"], "gap": s["proficiency_gap"], "estimated_hours": 1.5} for s in needs_work[:5]],
        "estimated_hours": round(min(10.0, max(2.0, len(needs_work[:5]) * 1.5)), 1),
    })
    stages.append({
        "stage_number": len(stages) + 1,
        "title": stage_defs[6][0],
        "description": stage_defs[6][1],
        "skills": [],
        "estimated_hours": 4.0,
    })
    return stages


def build_rich_transition_analysis(
    *,
    current_role: dict,
    target_role: dict,
    current_reqs: list[dict],
    target_reqs: list[dict],
    twin_skill_map: dict[str, dict],
    weekly_hours: float = 10.0,
) -> dict:
    prereq_map = _load_prerequisites()
    cur_req_map = {str(r["skill_id"]): r for r in current_reqs}
    tgt_ids = {str(r["skill_id"]) for r in target_reqs}
    cur_ids = set(cur_req_map.keys())

    # Skills where the user has demonstrated proficiency >= 50 (considered met for prereq checks)
    user_met_names_lower: set[str] = set()
    for r in current_reqs + target_reqs:
        ts = twin_skill_map.get(str(r["skill_id"])) or {}
        demo = clamp_pct(ts.get("demonstrated_score"))
        if demo is not None and demo >= 50.0:
            user_met_names_lower.add(str(r["skill_name"]).lower())

    shared_skills = []
    new_required_skills = []
    transferable_unique_skills = []

    total_target_w = 0.0
    shared_w = 0.0
    for r in target_reqs:
        sid = str(r["skill_id"])
        w = max(0.0, float(r.get("importance_weight") or 0.5))
        total_target_w += w
        if sid in cur_ids:
            shared_w += w
            shared_skills.append(
                _enrich_skill_entry(
                    r,
                    twin_map=twin_skill_map,
                    current_req_map=cur_req_map,
                    prereq_map=prereq_map,
                    user_met_names_lower=user_met_names_lower,
                    group="shared",
                )
            )
        else:
            new_required_skills.append(
                _enrich_skill_entry(
                    r,
                    twin_map=twin_skill_map,
                    current_req_map=cur_req_map,
                    prereq_map=prereq_map,
                    user_met_names_lower=user_met_names_lower,
                    group="new_required",
                )
            )

    for r in current_reqs:
        sid = str(r["skill_id"])
        if sid not in tgt_ids:
            transferable_unique_skills.append(
                _enrich_skill_entry(
                    r,
                    twin_map=twin_skill_map,
                    current_req_map=cur_req_map,
                    prereq_map=prereq_map,
                    user_met_names_lower=user_met_names_lower,
                    group="transferable_unique",
                )
            )

    shared_skills.sort(key=lambda s: (-s["importance_weight"], -s["proficiency_gap"], s["skill_name"]))
    new_required_skills.sort(key=lambda s: (-s["importance_weight"], -s["proficiency_gap"], s["skill_name"]))
    transferable_unique_skills.sort(key=lambda s: (-s["importance_weight"], s["skill_name"]))

    overlap_pct = round((shared_w / total_target_w) * 100.0, 2) if total_target_w > 0.0 else 0.0
    all_target = shared_skills + new_required_skills
    complexity = compute_transition_complexity(
        shared_skills=shared_skills,
        new_required_skills=new_required_skills,
        all_target_skills=all_target,
    )
    learning_sequence = build_learning_sequence(all_target, target_role["title"])

    total_est_hours = round(sum(s["estimated_hours"] for s in all_target), 1)
    safe_weekly = max(1.0, min(60.0, float(weekly_hours or 10.0)))
    est_weeks = round(total_est_hours / safe_weekly, 1) if total_est_hours > 0 else 0.0

    # Category summary for Sankey-style flow visualization
    cat_flow: dict[str, dict[str, Any]] = {}
    for s in shared_skills:
        c = s["category"]
        cat_flow.setdefault(c, {"category": c, "shared": 0, "new_required": 0, "transferable_unique": 0})
        cat_flow[c]["shared"] += 1
    for s in new_required_skills:
        c = s["category"]
        cat_flow.setdefault(c, {"category": c, "shared": 0, "new_required": 0, "transferable_unique": 0})
        cat_flow[c]["new_required"] += 1
    for s in transferable_unique_skills:
        c = s["category"]
        cat_flow.setdefault(c, {"category": c, "shared": 0, "new_required": 0, "transferable_unique": 0})
        cat_flow[c]["transferable_unique"] += 1

    # Immediate top actions (highest priority unmet skills)
    priority_skills = sorted(
        [s for s in all_target if s["status"] != "meeting_target"],
        key=lambda s: (-s["priority_score"], -s["importance_weight"]),
    )[:5]

    return {
        "current_role": current_role,
        "target_role": target_role,
        "is_same_role": current_role["id"] == target_role["id"],
        "weighted_overlap_pct": overlap_pct,
        "shared_count": len(shared_skills),
        "additional_count": len(new_required_skills),
        "transferable_unique_count": len(transferable_unique_skills),
        "shared_skills": shared_skills,
        "additional_skills": new_required_skills,
        "new_required_skills": new_required_skills,
        "transferable_unique_skills": transferable_unique_skills,
        "complexity": complexity,
        "effort": {
            "total_estimated_hours": total_est_hours,
            "weekly_hours": safe_weekly,
            "estimated_weeks": est_weeks,
            "schedule_options": [
                {"weekly_hours": hrs, "estimated_weeks": round(total_est_hours / hrs, 1) if total_est_hours > 0 else 0.0}
                for hrs in (5, 10, 15, 20)
            ],
        },
        "learning_sequence": learning_sequence,
        "category_flow": sorted(cat_flow.values(), key=lambda x: -(x["shared"] + x["new_required"])),
        "priority_skills": priority_skills,
        "summary_metrics": {
            "meeting_target": sum(1 for s in all_target if s["status"] == "meeting_target"),
            "below_target": sum(1 for s in all_target if s["status"] == "below_target"),
            "unverified": sum(1 for s in all_target if s["status"] == "unverified"),
            "missing": sum(1 for s in all_target if s["status"] == "missing"),
            "total_target_skills": len(all_target),
        },
    }


def build_deterministic_transition_advice(analysis: dict) -> dict:
    """Deterministic fallback advice when AI consent is declined or provider unavailable."""
    cur_title = analysis["current_role"]["title"]
    tgt_title = analysis["target_role"]["title"]
    ov = analysis["weighted_overlap_pct"]
    cx = analysis["complexity"]
    prio = analysis.get("priority_skills", [])
    top_names = [s["skill_name"] for s in prio[:3]]
    effort = analysis["effort"]

    recommendations = []
    if top_names:
        recommendations.append(
            f"Prioritize {', '.join(top_names)} first — they carry the highest weighted gap toward {tgt_title}."
        )
    if analysis["shared_count"] > 0:
        recommendations.append(
            f"Leverage your {analysis['shared_count']} shared skills ({ov}% weighted overlap) to accelerate project-based learning."
        )
    if analysis["summary_metrics"]["unverified"] > 0:
        recommendations.append(
            f"Verify {analysis['summary_metrics']['unverified']} unverified skill(s) through practice assessments or mock interviews to raise confidence."
        )
    recommendations.append(
        f"At {effort['weekly_hours']} hrs/week, expect approximately {effort['estimated_weeks']} weeks (~{effort['total_estimated_hours']} hrs total) of focused preparation."
    )

    return {
        "source": "deterministic_engine",
        "headline": f"Transition from {cur_title} to {tgt_title} ({cx['band'].replace('_', ' ').title()})",
        "summary": (
            f"Moving from {cur_title} to {tgt_title} has {ov}% weighted skill overlap and a "
            f"Transition Complexity Index of {cx['score']}/100 ({cx['band'].replace('_', ' ')}). "
            f"You have {analysis['shared_count']} shared skills and {analysis['additional_count']} new skills to build."
        ),
        "key_strengths": [s["skill_name"] for s in analysis["shared_skills"][:4]],
        "critical_gaps": [s["skill_name"] for s in analysis["new_required_skills"][:4]],
        "recommendations": recommendations,
        "disclaimer": "Deterministic analysis based on TalentOrbit skill requirements and your current Career Twin evidence.",
    }
