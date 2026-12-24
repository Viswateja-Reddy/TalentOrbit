"""Career Readiness Report Generator (PDF / CSV / JSON) for Phase 12.1.

Generates genuine multi-page vector PDF reports using installed PyMuPDF (`pymupdf`)
with ZERO extra dependencies — includes executive header, scorecard tiles,
vector bar charts, strengths/weaknesses, 7/14/30-day action plans, project &
resource recommendations, performance intelligence, and page footers.
"""

import csv
import io
import json
from typing import Any

import pymupdf


def _csv_safe(value: Any) -> Any:
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value


def _wrap_text(text: str, max_chars: int = 86) -> list[str]:
    words = (text or "").split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def generate_readiness_pdf(report: dict[str, Any]) -> bytes:
    """Render a polished multi-page A4 vector PDF using PyMuPDF."""
    doc = pymupdf.open()
    page_w, page_h = 595, 842  # A4 portrait
    margin = 40
    content_w = page_w - 2 * margin

    # Color palette (normalized 0..1 RGB)
    INDIGO = (0.31, 0.27, 0.90)
    INDIGO_DARK = (0.10, 0.13, 0.27)
    TEAL = (0.05, 0.58, 0.53)
    SLATE = (0.28, 0.33, 0.41)
    MUTED = (0.45, 0.50, 0.58)
    LIGHT_BG = (0.95, 0.96, 0.99)
    BORDER = (0.85, 0.87, 0.92)
    WHITE = (1.0, 1.0, 1.0)
    AMBER = (0.85, 0.47, 0.02)

    page = None
    y = 0.0

    def new_page(title_bar: str = "TalentOrbit · Career Readiness Report") -> None:
        nonlocal page, y
        page = doc.new_page(width=page_w, height=page_h)
        page.draw_rect(pymupdf.Rect(0, 0, page_w, 30), color=None, fill=INDIGO_DARK)
        page.insert_text((margin, 19), title_bar, fontsize=8.5, fontname="helv", color=WHITE)
        page.insert_text(
            (page_w - margin - 110, 19),
            report.get("role_title", "")[:26],
            fontsize=8,
            fontname="helv",
            color=(0.78, 0.82, 0.98),
        )
        y = 50.0

    def ensure_space(needed: float) -> None:
        if page is None or y + needed > page_h - 48:
            new_page()

    def section_heading(title: str) -> None:
        nonlocal y
        ensure_space(34)
        page.draw_rect(pymupdf.Rect(margin, y, margin + 4, y + 15), color=None, fill=INDIGO)
        page.insert_text((margin + 10, y + 12), title, fontsize=12, fontname="hebo", color=INDIGO_DARK)
        page.draw_line(pymupdf.Point(margin, y + 20), pymupdf.Point(page_w - margin, y + 20), color=BORDER, width=0.8)
        y += 30

    def draw_bar_row(label: str, pct: float | None, color: tuple[float, float, float], suffix: str = "") -> None:
        nonlocal y
        ensure_space(20)
        page.insert_text((margin, y + 10), label[:28], fontsize=8.5, fontname="helv", color=SLATE)
        bar_x = margin + 150
        bar_w = content_w - 220
        page.draw_rect(pymupdf.Rect(bar_x, y + 2, bar_x + bar_w, y + 12), color=None, fill=LIGHT_BG)
        if pct is not None:
            clamped = max(0.0, min(100.0, float(pct)))
            page.draw_rect(
                pymupdf.Rect(bar_x, y + 2, bar_x + bar_w * (clamped / 100.0), y + 12),
                color=None,
                fill=color,
            )
            txt = f"{round(clamped, 1)}%{suffix}"
        else:
            txt = "—"
        page.insert_text((bar_x + bar_w + 8, y + 10), txt, fontsize=8.5, fontname="hebo", color=INDIGO_DARK)
        y += 18

    # ---------- PAGE 1: COVER / EXECUTIVE SUMMARY ----------
    new_page("TalentOrbit · Personalized Career Readiness Report")
    page.draw_rect(pymupdf.Rect(margin, y, page_w - margin, y + 88), color=None, fill=INDIGO_DARK)
    page.insert_text((margin + 18, y + 28), "Career Readiness & Intelligence Report", fontsize=18, fontname="hebo", color=WHITE)
    page.insert_text((margin + 18, y + 48), f"Target Role: {report.get('role_title', 'General')}", fontsize=11, fontname="helv", color=(0.82, 0.86, 1.0))
    page.insert_text((margin + 18, y + 66), f"Generated: {str(report.get('generated_at', ''))[:19].replace('T', ' ')} UTC", fontsize=8.5, fontname="helv", color=(0.68, 0.74, 0.88))
    y += 106

    # Scorecard 4 tiles
    sc = report.get("scorecard") or {}
    tiles = [
        ("Readiness Score", f"{sc['readiness_score']}%" if sc.get("readiness_score") is not None else "—", INDIGO),
        ("Preparation", f"{sc.get('preparation_progress', 0)}%", TEAL),
        ("Confidence", f"{sc.get('confidence_score', 0)}%", INDIGO_DARK),
        ("Coverage", f"{sc.get('evidence_coverage_pct', 0)}%", AMBER),
    ]
    tile_w = (content_w - 24) / 4
    for idx, (lbl, val, col) in enumerate(tiles):
        tx = margin + idx * (tile_w + 8)
        page.draw_rect(pymupdf.Rect(tx, y, tx + tile_w, y + 58), color=BORDER, fill=LIGHT_BG, width=0.8)
        page.draw_rect(pymupdf.Rect(tx, y, tx + tile_w, y + 4), color=None, fill=col)
        page.insert_text((tx + 10, y + 24), lbl, fontsize=8, fontname="helv", color=MUTED)
        page.insert_text((tx + 10, y + 46), val, fontsize=16, fontname="hebo", color=col)
    y += 76

    # Executive Summary
    section_heading("Executive Summary")
    es = report.get("executive_summary") or {}
    for line in _wrap_text(es.get("summary", ""), 90):
        ensure_space(15)
        page.insert_text((margin, y), line, fontsize=9.5, fontname="helv", color=SLATE)
        y += 14
    y += 6
    for tk in es.get("key_takeaways") or []:
        ensure_space(14)
        page.insert_text((margin + 10, y), f"• {tk[:95]}", fontsize=9, fontname="helv", color=INDIGO_DARK)
        y += 13
    y += 10

    # Weighted Readiness Component Breakdown (Vector Bars)
    section_heading("Weighted Readiness Component Breakdown")
    for comp in report.get("components") or []:
        label = f"{comp['component'].title()} ({int(comp['configured_weight'] * 100)}%)"
        draw_bar_row(label, comp.get("score"), INDIGO if comp.get("eligible") else MUTED)
    y += 10

    # Strengths
    section_heading("Top Verified Strengths")
    strengths = report.get("strengths") or []
    if not strengths:
        page.insert_text((margin, y), "No verified strengths recorded yet. Complete assessments or interviews to build evidence.", fontsize=9, fontname="helv", color=MUTED)
        y += 16
    else:
        for s in strengths:
            draw_bar_row(s["skill_name"], s.get("current_proficiency"), TEAL)

    # ---------- PAGE 2: WEAKNESSES & ACTION PLAN ----------
    new_page("TalentOrbit · Weaknesses & Action Plan")
    section_heading("Priority Skill Gaps & Root Cause Analysis")
    weaknesses = report.get("weaknesses") or []
    if not weaknesses:
        page.insert_text((margin, y), "No major skill gaps detected for this role.", fontsize=9, fontname="helv", color=MUTED)
        y += 16
    else:
        for w in weaknesses:
            ensure_space(40)
            draw_bar_row(f"{w['skill_name']} (target {round(w['target_proficiency'])}%)", w.get("current_proficiency") or 0, AMBER)
            page.insert_text((margin + 10, y), f"Root cause: {w.get('root_cause', '')[:88]}", fontsize=8, fontname="helv", color=MUTED)
            y += 11
            page.insert_text((margin + 10, y), f"Next step: {w.get('recommended_action', '')[:88]}", fontsize=8, fontname="helv", color=TEAL)
            y += 15

    section_heading("Personalized 7 / 14 / 30-Day Action Plan")
    plans = report.get("action_plans") or {}
    for heading, key in [("First 7 Days — Immediate Focus", "days_7"), ("Days 8–14 — Skill & Evidence Building", "days_14"), ("Days 15–30 — Projects & Consolidation", "days_30")]:
        ensure_space(55)
        page.insert_text((margin, y), heading, fontsize=10, fontname="hebo", color=INDIGO)
        y += 14
        for step in plans.get(key) or []:
            for line in _wrap_text(f"• {step}", 88):
                ensure_space(13)
                page.insert_text((margin + 8, y), line, fontsize=8.8, fontname="helv", color=SLATE)
                y += 12.5
        y += 8

    # ---------- PAGE 3: PERFORMANCE, PROJECTS & METHODOLOGY ----------
    new_page("TalentOrbit · Performance & Recommendations")
    perf = report.get("performance_intelligence") or {}
    section_heading("Assessment, Interview & Roadmap Intelligence")
    a_info = perf.get("assessments") or {}
    i_info = perf.get("interviews") or {}
    r_info = perf.get("roadmap") or {}
    summary_lines = [
        f"Practice Assessments Completed: {a_info.get('completed_count', 0)}" + (f"  |  Average Score: {a_info['average_score']}%" if a_info.get("average_score") is not None else ""),
        f"Mock Interviews Evaluated: {i_info.get('completed_count', 0)}" + (f"  |  Average Score: {i_info['average_score']}%" if i_info.get("average_score") is not None else ""),
        f"Roadmap Progress: {r_info.get('tasks_completed', 0)}/{r_info.get('tasks_total', 0)} tasks completed across {r_info.get('roadmaps_count', 0)} roadmap(s).",
    ]
    for sl in summary_lines:
        ensure_space(16)
        page.insert_text((margin, y), sl, fontsize=9.2, fontname="helv", color=INDIGO_DARK)
        y += 15
    y += 10

    section_heading("Recommended Portfolio Projects")
    projects = report.get("recommended_projects") or []
    if not projects:
        page.insert_text((margin, y), "No matched projects found.", fontsize=9, fontname="helv", color=MUTED)
        y += 15
    else:
        for pr in projects:
            ensure_space(34)
            page.insert_text((margin, y), f"{pr.get('title', '')}  ({pr.get('difficulty', 'intermediate').title()} · ~{pr.get('estimated_hours', 4)}h)", fontsize=9.5, fontname="hebo", color=INDIGO_DARK)
            y += 12
            skills_str = ", ".join(pr.get("skills") or [])
            page.insert_text((margin + 8, y), f"Skills: {skills_str[:90]}", fontsize=8.2, fontname="helv", color=TEAL)
            y += 16

    section_heading("Top Alternative Career Paths")
    for ap in (report.get("alternative_paths") or [])[:5]:
        draw_bar_row(ap.get("role_title", ""), ap.get("readiness_score"), INDIGO)
    y += 12

    section_heading("Methodology & Disclaimer")
    method_text = (
        "Weights: 45% role-specific demonstrated skills, 20% assessments, 15% interviews, "
        "10% roadmap progress, 5% evaluated projects, and 5% learning consistency. "
        "Missing components are excluded and remaining weights normalized rather than counted as zero. "
        + str(report.get("disclaimer") or "")
    )
    for line in _wrap_text(method_text, 90):
        ensure_space(13)
        page.insert_text((margin, y), line, fontsize=8.5, fontname="helv", color=MUTED)
        y += 12

    # Add page numbers footer across all pages
    total_pages = len(doc)
    for i in range(total_pages):
        p = doc[i]
        p.draw_line(pymupdf.Point(margin, page_h - 32), pymupdf.Point(page_w - margin, page_h - 32), color=BORDER, width=0.6)
        p.insert_text(
            (margin, page_h - 20),
            "TalentOrbit — Personalized Growth & Career Intelligence (Heuristic preparation indicators, not hiring guarantees)",
            fontsize=7,
            fontname="helv",
            color=MUTED,
        )
        p.insert_text(
            (page_w - margin - 52, page_h - 20),
            f"Page {i + 1} of {total_pages}",
            fontsize=7.5,
            fontname="hebo",
            color=SLATE,
        )

    pdf_bytes = doc.tobytes(deflate=True)
    doc.close()
    return pdf_bytes


def generate_readiness_csv(report: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "Metric / Item", "Value", "Notes"])
    sc = report.get("scorecard") or {}
    for k, v in sc.items():
        writer.writerow([_csv_safe("Scorecard"), _csv_safe(k), _csv_safe(v), ""])
    writer.writerow([])
    for c in report.get("components") or []:
        writer.writerow([_csv_safe("Component"), _csv_safe(c.get("component")), _csv_safe(c.get("score")), _csv_safe(c.get("exclusion_reason") or c.get("explanation") or "")])
    writer.writerow([])
    for w in report.get("weaknesses") or []:
        writer.writerow([_csv_safe("Skill Gap"), _csv_safe(w.get("skill_name")), _csv_safe(w.get("gap")), _csv_safe(w.get("recommended_action") or "")])
    writer.writerow([])
    for bucket, steps in (report.get("action_plans") or {}).items():
        for st in steps:
            writer.writerow([_csv_safe(f"Action Plan ({bucket})"), _csv_safe(st), "", ""])
    return buf.getvalue()


def generate_readiness_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2)
