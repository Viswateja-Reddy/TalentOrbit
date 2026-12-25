"""Phase 13 Complete Analytics Report Exporter (reuses PyMuPDF vector architecture)."""

import csv
import io
import json
from typing import Any, Optional

from services.readiness_report_service import _csv_safe, generate_readiness_pdf


def generate_custom_analytics_pdf(
    analytics_overview: dict[str, Any],
    insights: dict[str, Any],
    *,
    title: Optional[str] = None,
    sections: Optional[list[str]] = None,
) -> bytes:
    """Build a tailored multi-page PDF honoring custom title & selected sections."""
    chosen = set(sections or ["readiness", "skills", "learning", "assessments", "interviews", "insights", "methodology"])
    rd = analytics_overview.get("readiness") or {}
    kpis = analytics_overview.get("kpis") or {}
    skills = analytics_overview.get("skills") or {}
    strengths = (
        [
            {"skill_name": s["skill_name"], "current_proficiency": s["demonstrated"]}
            for s in (skills.get("skills") or [])
            if s.get("demonstrated") is not None and s["demonstrated"] >= 60
        ][:6]
        if "skills" in chosen
        else []
    )
    weaknesses = (
        [
            {
                "skill_name": s["skill_name"],
                "current_proficiency": s.get("demonstrated") or 0,
                "target_proficiency": 75.0,
                "gap": max(0.0, 75.0 - (s.get("demonstrated") or 0)),
                "root_cause": s.get("freshness_status", "Needs evidence"),
                "recommended_action": s.get("recommended_action") or "Practice this skill.",
            }
            for s in (skills.get("skills") or [])
            if (s.get("demonstrated") or 0) < 60
        ][:6]
        if "skills" in chosen
        else []
    )
    report_payload = {
        "generated_at": analytics_overview.get("generated_at"),
        "role_title": title or analytics_overview.get("role_title") or "Target Role",
        "scorecard": {
            "readiness_score": kpis.get("readiness_score"),
            "preparation_progress": kpis.get("preparation_progress", 0),
            "confidence_score": kpis.get("confidence_score", 0),
            "evidence_coverage_pct": rd.get("evidence_coverage_pct", 0),
        },
        "executive_summary": {
            "summary": (
                insights.get("weekly_summary")
                if "insights" in chosen
                else "Custom TalentOrbit career analytics report generated from live verified records."
            ),
            "key_takeaways": (
                [it.get("title", "") for it in (insights.get("insights") or [])[:5]]
                if "insights" in chosen
                else []
            ),
        },
        "components": (rd.get("components") or []) if "readiness" in chosen else [],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "action_plans": (
            {
                "days_7": [it.get("recommended_action", "") for it in (insights.get("insights") or [])[:3]],
                "days_14": ["Complete targeted practice assessments to strengthen evidence confidence."],
                "days_30": ["Re-evaluate Career Readiness and compare actual progress to your target goal."],
            }
            if "insights" in chosen
            else {"days_7": [], "days_14": [], "days_30": []}
        ),
        "performance_intelligence": {
            "assessments": (
                {
                    "completed_count": (analytics_overview.get("assessments") or {}).get("completed_tests", 0),
                    "average_score": (analytics_overview.get("assessments") or {}).get("average_score"),
                }
                if "assessments" in chosen
                else {"completed_count": 0, "average_score": None}
            ),
            "interviews": (
                {
                    "completed_count": (analytics_overview.get("interviews") or {}).get("evaluated_interviews", 0),
                    "average_score": (analytics_overview.get("interviews") or {}).get("average_score"),
                }
                if "interviews" in chosen
                else {"completed_count": 0, "average_score": None}
            ),
            "roadmap": (
                {
                    "roadmaps_count": (analytics_overview.get("learning") or {}).get("roadmaps_count", 0),
                    "tasks_completed": (analytics_overview.get("learning") or {}).get("completed_tasks", 0),
                    "tasks_total": (analytics_overview.get("learning") or {}).get("total_tasks", 0),
                }
                if "learning" in chosen
                else {"roadmaps_count": 0, "tasks_completed": 0, "tasks_total": 0}
            ),
        },
        "recommended_projects": [],
        "alternative_paths": [],
        "disclaimer": (
            rd.get("disclaimer")
            if "methodology" in chosen
            else "Heuristic preparation indicators — not hiring guarantees."
        ),
    }
    return generate_readiness_pdf(report_payload)


def generate_analytics_pdf(analytics_overview: dict[str, Any], insights: dict[str, Any]) -> bytes:
    """Reuse the verified Phase 12.1 multi-page vector PDF renderer with complete analytics data."""
    return generate_custom_analytics_pdf(analytics_overview, insights)


def generate_analytics_csv(analytics_overview: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "Metric", "Value"])
    for k, v in (analytics_overview.get("kpis") or {}).items():
        writer.writerow([_csv_safe("KPI"), _csv_safe(k), _csv_safe(v)])
    writer.writerow([])
    writer.writerow(["Skill", "Category", "Self-Reported", "Demonstrated", "Confidence", "Freshness"])
    for s in (analytics_overview.get("skills") or {}).get("skills") or []:
        writer.writerow([
            _csv_safe(s["skill_name"]),
            _csv_safe(s["category"]),
            _csv_safe(s["self_reported"]),
            _csv_safe(s["demonstrated"]),
            _csv_safe(s["confidence"]),
            _csv_safe(s["freshness_status"]),
        ])
    return buf.getvalue()


def generate_analytics_json(analytics_overview: dict[str, Any], insights: dict[str, Any]) -> str:
    return json.dumps(
        {
            "schema_version": "analytics_report_v1",
            "overview": analytics_overview,
            "insights": insights,
        },
        indent=2,
        default=str,
    )
