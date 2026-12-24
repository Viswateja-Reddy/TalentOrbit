"""Balanced, duration-aware, prerequisite-ordered roadmap scheduling engine (v2.0).

Eliminates greedy front-loading and unexplained empty trailing weeks by:
1. Selecting rich, specific learning units per skill adapted to recorded proficiency.
2. Adding role-specific multi-stage practical projects when capacity supports them.
3. Adding structured spaced revision referencing actual previously scheduled topics.
4. Distributing selected activities proportionally across all eligible weeks while
   strictly honoring prerequisite ordering, daily minute caps, and excluded weekdays.
5. Labeling legitimate early completion explicitly instead of emitting blank cards.
"""

from datetime import date, timedelta
import json
from pathlib import Path
from typing import Any, Optional

from core.config import settings
from schemas.roadmap import RoadmapScheduleConfig
from utils.prerequisite_graph import topological_sort_with_priority
from utils.skill_normalizer import canonicalize_skill
from utils.workload_estimator import (
    compute_capacity_minutes,
    compute_end_date_for_weeks,
    compute_study_dates,
    estimate_skill_effort_minutes,
)

_TOPICS_CACHE: list[dict] | None = None
_PREREQ_CACHE: dict[str, list[str]] | None = None
_PROJECTS_CACHE: list[dict] | None = None


def clear_curriculum_cache() -> None:
    global _TOPICS_CACHE, _PREREQ_CACHE, _PROJECTS_CACHE
    _TOPICS_CACHE = None
    _PREREQ_CACHE = None
    _PROJECTS_CACHE = None


def load_learning_topics() -> list[dict]:
    global _TOPICS_CACHE
    if _TOPICS_CACHE is not None:
        return _TOPICS_CACHE
    path: Path = settings.knowledge_base_path / "learning_topics.json"
    if not path.exists():
        return []
    _TOPICS_CACHE = json.loads(path.read_text(encoding="utf-8"))
    return _TOPICS_CACHE


def load_skill_prerequisites() -> dict[str, list[str]]:
    global _PREREQ_CACHE
    if _PREREQ_CACHE is not None:
        return _PREREQ_CACHE
    path: Path = settings.knowledge_base_path / "skill_prerequisites.json"
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    _PREREQ_CACHE = {
        e["skill"].lower(): list(e.get("requires") or []) for e in raw.get("edges", [])
    }
    return _PREREQ_CACHE


def load_roadmap_projects() -> list[dict]:
    global _PROJECTS_CACHE
    if _PROJECTS_CACHE is not None:
        return _PROJECTS_CACHE
    path: Path = settings.knowledge_base_path / "roadmap_projects.json"
    if not path.exists():
        return []
    _PROJECTS_CACHE = json.loads(path.read_text(encoding="utf-8"))
    return _PROJECTS_CACHE


def _resolve_end_date(config: RoadmapScheduleConfig) -> tuple[date, int]:
    if config.target_deadline is not None:
        days_span = (config.target_deadline - config.start_date).days + 1
        weeks = max(1, (days_span + 6) // 7)
        return config.target_deadline, weeks
    weeks = config.duration_weeks or 8
    return compute_end_date_for_weeks(config.start_date, weeks), weeks


def _pick_resources_for_skill(
    skill_name: str,
    topic_title: str,
    catalog_resources: list[dict],
    resource_preference: str,
    limit: int = 2,
) -> list[dict]:
    """Match specific resources prioritizing canonical skill, topic keywords, and user preference."""
    _, norm_key, _ = canonicalize_skill(skill_name)
    needle = norm_key.lower().replace(".js", "")
    title_words = {
        w.lower().strip(",.:;()")
        for w in topic_title.split()
        if len(w) >= 4
    }
    scored: list[tuple[int, dict]] = []
    seen_urls: set[str] = set()

    for res in catalog_resources:
        url = str(res.get("url") or "")
        if not url or url in seen_urls:
            continue
        if resource_preference == "free" and res.get("access_type") != "free":
            continue
        hay = f"{res.get('title', '')} {res.get('description', '')} {' '.join(res.get('skill_ids') or [])}".lower()
        if needle not in hay and norm_key.lower() not in hay:
            continue
        seen_urls.add(url)
        score = 2
        score += sum(1 for tw in title_words if tw in hay)
        if res.get("access_type") == "free":
            score += 2
        if resource_preference in {"documentation", "video", "course"} and res.get("resource_type") == resource_preference:
            score += 3
        scored.append((score, res))

    scored.sort(key=lambda pair: (-pair[0], pair[1].get("title", "")))
    return [
        {
            "title": r["title"],
            "provider": r.get("provider"),
            "url": r["url"],
            "resource_type": r.get("resource_type"),
            "difficulty": r.get("difficulty"),
            "access_type": r.get("access_type"),
            "verification_status": r.get("verification_status", "url_not_checked"),
        }
        for _, r in scored[:limit]
    ]


def _make_week_title(week_num: int, week_tasks: list[dict]) -> tuple[str, str]:
    if not week_tasks:
        return f"Week {week_num} — Consolidation & Flexibility", "Reserved buffer for catch-up, reflection, or optional deep dives."

    project_tasks = [t for t in week_tasks if t["task_type"] in ("project", "revise") and ":" in t["title"]]
    unique_skills = list(dict.fromkeys(t["skill_name"] for t in week_tasks if t.get("skill_name")))
    if project_tasks and len(project_tasks) >= len(week_tasks) // 2:
        proj_name = project_tasks[0]["title"].split(":", 1)[0]
        return f"Week {week_num} — {proj_name}", f"Advance practical implementation stages for {proj_name}."

    if len(unique_skills) == 1:
        s0 = unique_skills[0]
        return f"Week {week_num} — {s0} Deep Dive", f"Build structured mastery and practical fluency in {s0}."
    if len(unique_skills) == 2:
        return f"Week {week_num} — {unique_skills[0]} & {unique_skills[1]}", f"Progress through {unique_skills[0]} and {unique_skills[1]} with guided exercises."
    return (
        f"Week {week_num} — {unique_skills[0]}, {unique_skills[1]} & Applied Practice",
        f"Cover {', '.join(unique_skills[:3])} and reinforce prior concepts.",
    )


def build_deterministic_plan(
    *,
    config: RoadmapScheduleConfig,
    role_title: str,
    company_name: Optional[str],
    skill_evaluations: list[dict],
    catalog_resources: list[dict],
) -> dict[str, Any]:
    """Build a balanced, prerequisite-aware, capacity-respecting schedule with AI disabled."""
    end_date, duration_weeks = _resolve_end_date(config)
    cap = compute_capacity_minutes(
        start_date=config.start_date,
        end_date=end_date,
        study_days=config.study_days,
        daily_minutes=config.daily_minutes,
        learning_pace=config.learning_pace,
    )
    study_dates = compute_study_dates(
        start_date=config.start_date,
        end_date=end_date,
        study_days=config.study_days,
    )

    # Bucket eligible study dates per planning week (1..duration_weeks)
    dates_by_week: dict[int, list[date]] = {w: [] for w in range(1, duration_weeks + 1)}
    for dt in study_dates:
        wn = min(duration_weeks, ((dt - config.start_date).days // 7) + 1)
        dates_by_week[wn].append(dt)

    # Identify actionable skills from Phase 7 analysis
    actionable = [
        s
        for s in skill_evaluations
        if s.get("requirement_type") in ("required", "recommended")
        and s.get("status") in ("missing", "recorded_zero", "needs_improvement", "unrated")
    ]
    actionable_by_norm: dict[str, dict] = {}
    for s in actionable:
        _, norm, _ = canonicalize_skill(s.get("name", ""))
        actionable_by_norm[norm] = s

    prereq_map = load_skill_prerequisites()
    all_topics = load_learning_topics()
    topics_by_norm: dict[str, list[dict]] = {}
    for t in all_topics:
        _, norm, _ = canonicalize_skill(t.get("skill_name", ""))
        topics_by_norm.setdefault(norm, []).append(t)

    # Deterministic topological ordering respecting prerequisites + priority weights
    nodes = list(actionable_by_norm.keys())
    deps: dict[str, list[str]] = {}
    priorities: dict[str, float] = {}
    for norm, ev in actionable_by_norm.items():
        raw_reqs = prereq_map.get(ev["name"].lower(), [])
        deps[norm] = [
            canonicalize_skill(rn)[1]
            for rn in raw_reqs
            if canonicalize_skill(rn)[1] in actionable_by_norm
        ]
        priorities[norm] = float(ev.get("priority_score") or 0.0) + (
            1.0 if ev.get("requirement_type") == "required" else 0.0
        )
    ordered_norms = topological_sort_with_priority(nodes, deps, priorities)

    # Select depth-appropriate specific curriculum units per skill
    candidate_units: list[dict] = []
    for norm in ordered_norms:
        ev = actionable_by_norm[norm]
        skill_name = ev["name"]
        u_prof = ev.get("user_proficiency")
        t_prof = float(ev.get("target_proficiency") or 0.8)
        status = ev.get("status")

        raw_units = topics_by_norm.get(norm, [])
        if not raw_units:
            raw_units = [
                {
                    "topic_id": f"topic-dyn-{norm.replace(' ', '-')}-01",
                    "title": f"{skill_name} core concepts and practical foundations",
                    "description": f"Learn essential concepts and practical usage of {skill_name}.",
                    "learning_objective": f"Understand and apply core {skill_name} concepts.",
                    "practical_exercise": f"Complete an introductory hands-on exercise using {skill_name}.",
                    "expected_output": f"Small working example demonstrating {skill_name}.",
                    "completion_criteria": f"Completed core exercise for {skill_name}.",
                    "difficulty": "beginner",
                    "estimated_minutes": 60,
                    "activity_type": "learn",
                }
            ]

        # Adapt unit depth based on recorded proficiency (never assumes mastery of subtopics silently)
        if status == "needs_improvement" and u_prof is not None and float(u_prof) >= 0.65 and len(raw_units) > 3:
            selected = raw_units[len(raw_units) // 2 :]
        elif status == "needs_improvement" and u_prof is not None and float(u_prof) >= 0.40 and len(raw_units) > 3:
            selected = raw_units[1:]
        else:
            selected = raw_units

        resources = _pick_resources_for_skill(
            skill_name, selected[0].get("title", ""), catalog_resources, config.resource_preference, limit=2
        )

        for idx, u in enumerate(selected):
            base_min = int(u.get("estimated_minutes") or 60)
            est_min = max(30, min(120, base_min))
            if config.learning_preference == "practical" and u.get("activity_type") in ("practice", "implement"):
                est_min = min(120, int(round(est_min * 1.1)))
            elif config.learning_preference == "theory" and u.get("activity_type") == "learn":
                est_min = min(120, int(round(est_min * 1.1)))

            unit_res = _pick_resources_for_skill(
                skill_name, u.get("title", ""), catalog_resources, config.resource_preference, limit=2
            ) or resources

            candidate_units.append(
                {
                    "topic_key": u.get("topic_id", f"topic-{norm}-{idx}"),
                    "skill_id": ev.get("skill_id"),
                    "skill_name": skill_name,
                    "title": u.get("title", f"{skill_name} study unit"),
                    "description": u.get("practical_exercise") or u.get("description", ""),
                    "learning_objective": u.get("learning_objective", ""),
                    "activity_type": u.get("activity_type", "learn"),
                    "difficulty": u.get("difficulty", "intermediate"),
                    "estimated_minutes": est_min,
                    "priority": 1 if ev.get("requirement_type") == "required" else 2,
                    "completion_criteria": u.get("completion_criteria") or u.get("expected_output", "Complete the unit exercise."),
                    "resources": unit_res,
                }
            )

    usable = cap["usable_minutes"]
    total_avail = cap["total_available_minutes"]
    core_minutes = sum(u["estimated_minutes"] for u in candidate_units)

    # Fit core units within usable capacity (defer excess when capacity is tight)
    selected_units: list[dict] = []
    deferred_topics: list[str] = []
    consumed = 0

    for u in candidate_units:
        if consumed + u["estimated_minutes"] <= usable or not selected_units:
            if consumed + u["estimated_minutes"] <= total_avail:
                selected_units.append(u)
                consumed += u["estimated_minutes"]
            else:
                deferred_topics.append(u["title"])
        else:
            deferred_topics.append(u["title"])

    # When extra capacity remains, append role-specific multi-stage practical projects
    role_projects = [
        p for p in load_roadmap_projects() if p.get("role_title", "").lower() == role_title.lower()
    ]
    for proj in role_projects:
        proj_min = int(proj.get("estimated_minutes") or 390)
        if duration_weeks >= 3 and consumed + proj_min <= usable:
            for stage in proj.get("stages", []):
                s_min = int(stage.get("estimated_minutes") or 60)
                if consumed + s_min <= usable:
                    selected_units.append(
                        {
                            "topic_key": stage["stage_id"],
                            "skill_id": None,
                            "skill_name": proj["skills"][0] if proj.get("skills") else role_title,
                            "title": stage["title"],
                            "description": stage["description"],
                            "learning_objective": f"Deliver stage artifact: {stage['deliverable']}",
                            "activity_type": stage.get("activity_type", "implement"),
                            "difficulty": proj.get("difficulty", "intermediate"),
                            "estimated_minutes": s_min,
                            "priority": 2,
                            "completion_criteria": stage["deliverable"],
                            "resources": [],
                        }
                    )
                    consumed += s_min

    # When capacity still remains, add meaningful spaced revision referencing actual scheduled units
    if duration_weeks >= 2 and selected_units:
        rev_candidates = [
            u for u in selected_units if u["activity_type"] in ("learn", "implement", "practice")
        ]
        rev_idx = 0
        while consumed + 45 <= usable and rev_idx < len(rev_candidates):
            ref = rev_candidates[rev_idx]
            rev_idx += 2  # space across distinct topics
            rev_min = min(60, usable - consumed)
            if rev_min < 30:
                break
            selected_units.append(
                {
                    "topic_key": f"rev-{ref['topic_key']}",
                    "skill_id": ref.get("skill_id"),
                    "skill_name": ref["skill_name"],
                    "title": f"Consolidation & Review: {ref['title']}",
                    "description": (
                        f"Without notes, recall key concepts from '{ref['title']}', "
                        "re-run or debug your earlier exercise, and note remaining gaps."
                    ),
                    "learning_objective": f"Strengthen retention of {ref['skill_name']} concepts.",
                    "activity_type": "revise",
                    "difficulty": ref["difficulty"],
                    "estimated_minutes": rev_min,
                    "priority": 3,
                    "completion_criteria": f"Write a 3-bullet summary and verify understanding of {ref['title']}.",
                    "resources": ref.get("resources", [])[:1],
                }
            )
            consumed += rev_min

    total_estimated = core_minutes
    shortfall = max(0, total_estimated - usable)
    warnings: list[str] = []
    if shortfall > 0:
        warnings.append(
            f"Full curriculum ({round(total_estimated / 60, 1)} hrs) exceeds usable capacity "
            f"({round(usable / 60, 1)} hrs). Prioritized high-value topics and deferred "
            f"{len(deferred_topics)} item(s)."
        )

    # BALANCED PROPORTIONAL WEEKLY DISTRIBUTION (eliminates greedy front-loading!)
    active_week_nums = [w for w in range(1, duration_weeks + 1) if dates_by_week[w]]
    tasks: list[dict] = []

    if active_week_nums and selected_units:
        # Compute proportional target minutes per active week
        total_days = sum(len(dates_by_week[w]) for w in active_week_nums)
        total_sel_min = sum(u["estimated_minutes"] for u in selected_units)
        week_targets: dict[int, float] = {
            w: (total_sel_min * (len(dates_by_week[w]) / max(1, total_days)))
            for w in active_week_nums
        }

        # Assign units chronologically into weeks so every week receives a balanced share
        week_buckets: dict[int, list[dict]] = {w: [] for w in active_week_nums}
        w_ptr = 0
        w_used = 0.0
        for u in selected_units:
            while (
                w_ptr < len(active_week_nums) - 1
                and week_buckets[active_week_nums[w_ptr]]
                and w_used >= week_targets[active_week_nums[w_ptr]]
            ):
                w_ptr += 1
                w_used = 0.0
            cur_w = active_week_nums[w_ptr]
            week_buckets[cur_w].append(u)
            w_used += u["estimated_minutes"]

        # Rebalance pass: if any later active week is empty while an earlier week has >=2 items, shift tail item
        for i in range(len(active_week_nums) - 1, 0, -1):
            w_empty = active_week_nums[i]
            if not week_buckets[w_empty]:
                for j in range(i - 1, -1, -1):
                    w_donor = active_week_nums[j]
                    if len(week_buckets[w_donor]) >= 2:
                        week_buckets[w_empty].insert(0, week_buckets[w_donor].pop())
                        break

        # Schedule each week's units onto that week's eligible dates respecting daily_minutes ceiling
        overflow_pool: list[dict] = []
        for w_num in active_week_nums:
            w_dates = dates_by_week[w_num]
            d_idx = 0
            used_today = 0
            queue = overflow_pool + week_buckets[w_num]
            overflow_pool = []

            for u in queue:
                rem_min = u["estimated_minutes"]
                part = 1
                while rem_min > 0:
                    while d_idx < len(w_dates) and (config.daily_minutes - used_today) < min(rem_min, 30):
                        d_idx += 1
                        used_today = 0
                    if d_idx >= len(w_dates):
                        # Push remaining portion to next week's overflow rather than dropping or breaking daily cap
                        overflow_pool.append({**u, "estimated_minutes": rem_min})
                        break
                    slot_date = w_dates[d_idx]
                    chunk_min = min(rem_min, config.daily_minutes - used_today)
                    if part == 1:
                        task_title = u["title"]
                        suffix = ""
                    else:
                        task_title = f"{u['title']} — Practice & Verification"
                        suffix = f"-v{part}"
                    tasks.append(
                        {
                            "stable_key": f"{u['topic_key']}{suffix}",
                            "topic_key": u["topic_key"],
                            "skill_id": u.get("skill_id"),
                            "skill_name": u["skill_name"],
                            "week_number": w_num,
                            "scheduled_date": slot_date,
                            "title": task_title,
                            "description": u["description"],
                            "learning_objective": u["learning_objective"],
                            "task_type": u["activity_type"],
                            "difficulty": u["difficulty"],
                            "duration_minutes": chunk_min,
                            "priority": u["priority"],
                            "is_required": True,
                            "completion_criteria": u["completion_criteria"],
                            "resources": u["resources"],
                        }
                    )
                    used_today += chunk_min
                    rem_min -= chunk_min
                    part += 1

        # Defer any tail overflow beyond the final deadline honestly
        for left in overflow_pool:
            deferred_topics.append(left["title"])

    # Deduplicate any accidental repeated stable_key
    seen_keys: set[str] = set()
    unique_tasks: list[dict] = []
    for t in tasks:
        k = t["stable_key"]
        if k in seen_keys:
            suffix = 2
            while f"{k}-{suffix}" in seen_keys:
                suffix += 1
            t["stable_key"] = f"{k}-{suffix}"
        seen_keys.add(t["stable_key"])
        unique_tasks.append(t)
    tasks = unique_tasks

    # Build informative weekly summaries
    weeks_summary: list[dict] = []
    for w in range(1, duration_weeks + 1):
        w_start = config.start_date + timedelta(days=(w - 1) * 7)
        w_end = min(end_date, w_start + timedelta(days=6))
        w_tasks = [t for t in tasks if t["week_number"] == w]
        w_title, w_obj = _make_week_title(w, w_tasks)
        weeks_summary.append(
            {
                "week_number": w,
                "start_date": w_start,
                "end_date": w_end,
                "title": w_title,
                "objective": w_obj,
                "target_skills": sorted({t["skill_name"] for t in w_tasks}),
                "planned_minutes": sum(t["duration_minutes"] for t in w_tasks),
            }
        )

    # Milestones
    milestones: list[dict] = []
    active_weeks = [w for w in weeks_summary if w["planned_minutes"] > 0]
    if active_weeks:
        fw = active_weeks[0]
        milestones.append(
            {
                "milestone_key": "ms-foundation",
                "title": "Foundation Checkpoint",
                "description": f"Complete initial core topics for {role_title}.",
                "milestone_type": "foundation",
                "week_number": fw["week_number"],
                "target_date": fw["end_date"],
                "related_skills": fw["target_skills"],
                "required_task_keys": [t["stable_key"] for t in tasks if t["week_number"] == fw["week_number"]],
                "completion_criteria": "Complete all scheduled Week 1 tasks.",
            }
        )
        if len(active_weeks) >= 3:
            mw = active_weeks[len(active_weeks) // 2]
            milestones.append(
                {
                    "milestone_key": "ms-midpoint",
                    "title": "Midpoint Implementation Checkpoint",
                    "description": "Demonstrate consistent applied practice midway through your plan.",
                    "milestone_type": "practical",
                    "week_number": mw["week_number"],
                    "target_date": mw["end_date"],
                    "related_skills": mw["target_skills"],
                    "required_task_keys": [t["stable_key"] for t in tasks if t["week_number"] == mw["week_number"]],
                    "completion_criteria": "Finish core midpoint practice exercises.",
                }
            )
        lw = active_weeks[-1]
        milestones.append(
            {
                "milestone_key": "ms-completion",
                "title": f"{role_title} Preparation Complete",
                "description": "Finish all scheduled learning, practice, and project stages.",
                "milestone_type": "completion",
                "week_number": lw["week_number"],
                "target_date": lw["end_date"],
                "related_skills": sorted({t["skill_name"] for t in tasks}),
                "required_task_keys": [t["stable_key"] for t in tasks],
                "completion_criteria": "All required roadmap tasks marked completed.",
            }
        )

    # Check whether legitimate early completion occurred
    early_completion = bool(tasks and len(active_weeks) < len(active_week_nums) and shortfall == 0)
    if early_completion:
        warnings.append(
            "Planned learning finishes early relative to your selected availability. "
            "Remaining time is available for optional deep dives or an earlier target date."
        )

    return {
        "target_end_date": end_date,
        "duration_weeks": duration_weeks,
        "available_study_days": cap["available_study_days"],
        "total_available_minutes": cap["total_available_minutes"],
        "buffer_minutes": cap["buffer_minutes"],
        "usable_minutes": cap["usable_minutes"],
        "estimated_required_minutes": total_estimated,
        "scheduled_minutes": sum(t["duration_minutes"] for t in tasks),
        "shortfall_minutes": shortfall,
        "feasible": shortfall == 0,
        "early_completion": early_completion,
        "topics": selected_units,
        "tasks": tasks,
        "weeks": weeks_summary,
        "milestones": milestones,
        "deferred_topics": list(dict.fromkeys(deferred_topics)),
        "warnings": warnings,
    }
