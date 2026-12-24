"""Reproducible Phase 8.1 deterministic roadmap scheduling benchmark.

Executes the full cross-product:
  15 career roles x 52 durations (1..52 weeks) x 6 daily study times (30..240 min)
  = 4,680 deterministic plans with AI DISABLED.

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.evaluate_roadmaps
"""

from datetime import date
import json
import math
import time

from core.config import settings
from schemas.roadmap import RoadmapScheduleConfig
from services.roadmap_scheduling_service import (
    build_deterministic_plan,
    load_learning_topics,
    load_roadmap_projects,
)


def _pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(math.ceil(p / 100.0 * len(s))) - 1))
    return round(s[idx], 2)


def main() -> None:
    kb = settings.knowledge_base_path
    roles = json.loads((kb / "career_roles.json").read_text(encoding="utf-8"))
    resources = json.loads((kb / "learning_resources.json").read_text(encoding="utf-8"))
    # Warm caches once
    load_learning_topics()
    load_roadmap_projects()

    durations = list(range(1, 53))
    daily_options = [30, 60, 90, 120, 180, 240]
    study_days = ["monday", "tuesday", "wednesday", "thursday", "friday"]
    start = date(2027, 1, 4)

    total = 0
    full_ok = 0
    partial_ok = 0
    early_ok = 0
    unexplained_empty = 0
    daily_cap_viol = 0
    deadline_viol = 0
    excluded_day_viol = 0
    dup_task_viol = 0
    zero_dur_viol = 0
    latencies: list[float] = []
    util_ratios: list[float] = []
    per_role_empty: dict[str, int] = {}

    for role in roles:
        evals = [
            {
                "name": sk["name"],
                "requirement_type": "required" if sk["is_mandatory"] else "recommended",
                "status": "missing",
                "target_proficiency": sk["required_proficiency"],
                "priority_score": sk["importance_weight"],
            }
            for sk in role["skills"]
        ]
        per_role_empty[role["title"]] = 0

        for w in durations:
            for dm in daily_options:
                total += 1
                cfg = RoadmapScheduleConfig(
                    analysis_id="00000000-0000-0000-0000-000000000001",
                    start_date=start,
                    duration_weeks=w,
                    daily_minutes=dm,
                    study_days=study_days,
                )
                t0 = time.perf_counter()
                plan = build_deterministic_plan(
                    config=cfg,
                    role_title=role["title"],
                    company_name=None,
                    skill_evaluations=evals,
                    catalog_resources=resources,
                )
                latencies.append((time.perf_counter() - t0) * 1000.0)

                tasks = plan["tasks"]
                end_dt = plan["target_end_date"]
                seen_keys: set[str] = set()
                by_date: dict[date, int] = {}
                for t in tasks:
                    if t["duration_minutes"] <= 0:
                        zero_dur_viol += 1
                    if t["scheduled_date"] > end_dt:
                        deadline_viol += 1
                    if t["scheduled_date"].weekday() >= 5:
                        excluded_day_viol += 1
                    if t["stable_key"] in seen_keys:
                        dup_task_viol += 1
                    seen_keys.add(t["stable_key"])
                    by_date[t["scheduled_date"]] = by_date.get(t["scheduled_date"], 0) + t["duration_minutes"]

                if any(m > dm for m in by_date.values()):
                    daily_cap_viol += 1

                empty_weeks = sum(1 for wk in plan["weeks"] if wk["planned_minutes"] == 0)
                if empty_weeks > 0 and not plan["early_completion"]:
                    unexplained_empty += 1
                    per_role_empty[role["title"]] += 1

                if plan["early_completion"]:
                    early_ok += 1
                elif plan["feasible"]:
                    full_ok += 1
                else:
                    partial_ok += 1

                if plan["total_available_minutes"] > 0:
                    util_ratios.append(plan["scheduled_minutes"] / plan["total_available_minutes"])

    # Also print the 4 exact user-reported scenarios AFTER fix
    role_by_title = {r["title"]: r for r in roles}
    repro = []
    for title, weeks, daily in [
        ("AI Engineer", 8, 180),
        ("AI Engineer", 16, 180),
        ("Backend Developer", 8, 120),
        ("Frontend Developer", 16, 120),
    ]:
        r = role_by_title[title]
        evals = [
            {
                "name": sk["name"],
                "requirement_type": "required" if sk["is_mandatory"] else "recommended",
                "status": "missing",
                "target_proficiency": sk["required_proficiency"],
                "priority_score": sk["importance_weight"],
            }
            for sk in r["skills"]
        ]
        cfg = RoadmapScheduleConfig(
            analysis_id="00000000-0000-0000-0000-000000000001",
            start_date=start,
            duration_weeks=weeks,
            daily_minutes=daily,
            study_days=study_days,
        )
        pl = build_deterministic_plan(
            config=cfg,
            role_title=title,
            company_name=None,
            skill_evaluations=evals,
            catalog_resources=resources,
        )
        wmins = [wk["planned_minutes"] for wk in pl["weeks"]]
        repro.append({
            "scenario": f"{title} ({weeks}w x {daily}m/d)",
            "available_minutes": pl["total_available_minutes"],
            "scheduled_minutes": pl["scheduled_minutes"],
            "topics": len(pl["topics"]),
            "tasks": len(pl["tasks"]),
            "empty_weeks": sum(1 for m in wmins if m == 0),
            "early_completion": pl["early_completion"],
            "weekly_minutes": wmins,
        })

    report = {
        "total_cases": total,
        "full_feasible_plans": full_ok,
        "valid_partial_plans": partial_ok,
        "valid_early_completion_plans": early_ok,
        "unexplained_empty_week_cases": unexplained_empty,
        "daily_capacity_violations": daily_cap_viol,
        "deadline_violations": deadline_viol,
        "excluded_day_violations": excluded_day_viol,
        "duplicate_task_violations": dup_task_viol,
        "zero_duration_violations": zero_dur_viol,
        "avg_utilization_pct": round(100.0 * sum(util_ratios) / max(1, len(util_ratios)), 1),
        "median_latency_ms": _pct(latencies, 50),
        "p95_latency_ms": _pct(latencies, 95),
        "max_latency_ms": round(max(latencies), 2) if latencies else 0.0,
        "per_role_unexplained_empty": per_role_empty,
        "after_fix_reported_scenarios": repro,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
