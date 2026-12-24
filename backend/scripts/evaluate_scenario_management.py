"""Deterministic verification of smart duplicate numbering, CSV escaping, and PDF output."""

import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.readiness_report_service import generate_readiness_csv, generate_readiness_pdf
from services.scenario_service import _csv_safe, _next_copy_name


def main() -> None:
    passed = 0
    total = 0

    def check(name: str, cond: bool) -> None:
        nonlocal passed, total
        total += 1
        if not cond:
            raise AssertionError(f"FAILED: {name}")
        passed += 1

    # Smart copy numbering
    existing = {"90 day impact", "90 day impact (Copy)", "90 day impact (Copy) (Copy)"}
    c1 = _next_copy_name("90 day impact (Copy) (Copy)", existing)
    check("no nested copy", c1 == "90 day impact (Copy 1)")
    existing.add(c1)
    c2 = _next_copy_name("90 day impact", existing)
    check("increments to Copy 2", c2 == "90 day impact (Copy 2)")

    # Formula injection protection
    check("escapes =SUM()", _csv_safe("=SUM(A1:A2)").startswith("'"))
    check("escapes +1", _csv_safe("+1").startswith("'"))
    check("keeps normal text", _csv_safe("Backend Developer") == "Backend Developer")

    # PDF generation + real PyMuPDF verification
    sample_report = {
        "generated_at": "2026-12-24T18:00:00+00:00",
        "role_title": "Backend Developer",
        "scorecard": {
            "readiness_score": 68.5,
            "preparation_progress": 52.0,
            "confidence_score": 71.2,
            "evidence_coverage_pct": 80.0,
        },
        "executive_summary": {
            "summary": "You are progressing well toward Backend Developer with strong Python foundations.",
            "key_takeaways": ["Readiness is 68.5%.", "Focus next on System Design and Docker."],
        },
        "components": [
            {"component": "skills", "configured_weight": 0.45, "score": 72.0, "eligible": True},
            {"component": "assessments", "configured_weight": 0.20, "score": 65.0, "eligible": True},
            {"component": "interviews", "configured_weight": 0.15, "score": 60.0, "eligible": True},
        ],
        "strengths": [{"skill_name": "Python", "current_proficiency": 82.0}],
        "weaknesses": [
            {
                "skill_name": "System Design",
                "current_proficiency": 30.0,
                "target_proficiency": 75.0,
                "gap": 45.0,
                "root_cause": "Foundational gap.",
                "recommended_action": "Study distributed caching and load balancing.",
            }
        ],
        "action_plans": {
            "days_7": ["Complete 2 System Design sessions."],
            "days_14": ["Take 1 SQL assessment."],
            "days_30": ["Build a REST API portfolio project."],
        },
        "performance_intelligence": {
            "assessments": {"completed_count": 3, "average_score": 65.0},
            "interviews": {"completed_count": 2, "average_score": 60.0},
            "roadmap": {"roadmaps_count": 1, "tasks_completed": 5, "tasks_total": 12},
        },
        "recommended_projects": [
            {"title": "Distributed Task Queue API", "difficulty": "intermediate", "estimated_hours": 8.0, "skills": ["Python", "Redis"]}
        ],
        "alternative_paths": [{"role_title": "Full Stack Developer", "readiness_score": 62.0}],
        "disclaimer": "Heuristic preparation indicators — not hiring probabilities.",
    }
    pdf_bytes = generate_readiness_pdf(sample_report)
    check("pdf non-empty", len(pdf_bytes) > 1500)
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    check("multi-page pdf >= 3 pages", len(doc) >= 3)
    full_text = "\n".join(page.get_text() for page in doc)
    doc.close()
    check("pdf contains role title", "Backend Developer" in full_text)
    check("pdf contains readiness score", "68.5%" in full_text)
    check("pdf contains action plan", "7 / 14 / 30-Day Action Plan" in full_text)
    check("pdf contains disclaimer", "not hiring probabilities" in full_text)

    csv_out = generate_readiness_csv(sample_report)
    check("csv contains header", "Metric / Item" in csv_out)

    print(f"Scenario management & PDF benchmark: {passed}/{total} passed (PDF size={len(pdf_bytes)} bytes)")


if __name__ == "__main__":
    main()
