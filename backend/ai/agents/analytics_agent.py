"""Phase 13 AnalyticsAgent extending BaseAgent.

Interprets deterministic analytics metrics into evidence-grounded insights.
Never invents numerical scores, completed tasks, URLs, or citations.
Works completely offline via deterministic fallback when Groq AI is unavailable
or user consent is not granted.
"""

from datetime import datetime, timezone
import json
from typing import Any

from pydantic import BaseModel, Field

from ai.agents.base_agent import BaseAgent
from schemas.agent import AgentResult


class _InsightItemSchema(BaseModel):
    title: str
    explanation: str
    priority: str = "medium"
    recommended_action: str
    destination_route: str = "/analytics"


class _AnalyticsInsightsSchema(BaseModel):
    weekly_summary: str
    insights: list[_InsightItemSchema] = Field(default_factory=list)


def build_deterministic_analytics_insights(metrics: dict[str, Any]) -> dict[str, Any]:
    """Deterministic, evidence-grounded insight generator (zero external AI calls)."""
    now_iso = datetime.now(timezone.utc).isoformat()
    role = metrics.get("role_title") or "your target role"
    readiness = metrics.get("readiness_score")
    prep = metrics.get("preparation_progress")
    demo_avg = metrics.get("avg_demonstrated_proficiency")
    assess_avg = metrics.get("assessment_avg_score")
    iv_avg = metrics.get("interview_avg_score")
    streak = metrics.get("current_streak") or 0
    unverified_cnt = metrics.get("unverified_skills_count") or 0
    weak_skill = metrics.get("top_weak_skill")

    items: list[dict[str, Any]] = []
    if readiness is not None:
        items.append({
            "title": f"Readiness for {role}: {readiness}%",
            "explanation": f"Your weighted preparation indicator is {readiness}% with {prep or 0}% roadmap/activity preparation progress.",
            "priority": "high" if readiness < 60 else "medium",
            "supporting_metrics": {"readiness_score": readiness, "preparation_progress": prep},
            "evidence_source": "Career Readiness Engine (Phase 12)",
            "recommended_action": "Review missing target-role skills and simulate improvements in What-If Simulator.",
            "destination_route": "/career-readiness",
            "generated_at": now_iso,
            "generation_mode": "deterministic_fallback",
        })
    else:
        items.append({
            "title": "Build your readiness baseline",
            "explanation": "No verified role-required skill evidence is available yet to compute a readiness score.",
            "priority": "high",
            "supporting_metrics": {},
            "evidence_source": "Career Readiness Engine",
            "recommended_action": "Complete a practice assessment or add demonstrated skills to establish your baseline.",
            "destination_route": "/practice-tests/create",
            "generated_at": now_iso,
            "generation_mode": "deterministic_fallback",
        })

    if weak_skill:
        items.append({
            "title": f"Priority skill gap: {weak_skill}",
            "explanation": f"{weak_skill} currently represents your highest-priority gap relative to {role}.",
            "priority": "high",
            "supporting_metrics": {"top_weak_skill": weak_skill},
            "evidence_source": "Career Twin & Role Requirements",
            "recommended_action": f"Practice {weak_skill} via targeted assessments or roadmap tasks.",
            "destination_route": "/practice-tests/create",
            "generated_at": now_iso,
            "generation_mode": "deterministic_fallback",
        })

    if unverified_cnt > 0:
        items.append({
            "title": f"Verify {unverified_cnt} self-reported skill(s)",
            "explanation": f"{unverified_cnt} recorded skill(s) have self-ratings without independent assessment or interview evidence.",
            "priority": "medium",
            "supporting_metrics": {"unverified_skills_count": unverified_cnt},
            "evidence_source": "Career Twin Evidence Center",
            "recommended_action": "Take short quizzes to strengthen evidence confidence.",
            "destination_route": "/career-twin",
            "generated_at": now_iso,
            "generation_mode": "deterministic_fallback",
        })

    if assess_avg is not None and iv_avg is not None and assess_avg - iv_avg >= 15:
        items.append({
            "title": "Assessment vs Interview gap detected",
            "explanation": f"Your assessment average ({assess_avg}%) exceeds your mock interview average ({iv_avg}%) by {round(assess_avg - iv_avg, 1)} pts.",
            "priority": "high",
            "supporting_metrics": {"assessment_avg": assess_avg, "interview_avg": iv_avg},
            "evidence_source": "Cross-Module Intelligence",
            "recommended_action": "Focus on verbalizing concepts and trade-offs in targeted mock interviews.",
            "destination_route": "/mock-interviews/create",
            "generated_at": now_iso,
            "generation_mode": "deterministic_fallback",
        })

    if streak > 0:
        items.append({
            "title": f"{streak}-day learning streak active",
            "explanation": "Consistent daily effort sustains retention and skill freshness.",
            "priority": "low",
            "supporting_metrics": {"current_streak": streak},
            "evidence_source": "Learning Activity Tracker",
            "recommended_action": "Complete at least one scheduled task today to keep momentum.",
            "destination_route": "/roadmap",
            "generated_at": now_iso,
            "generation_mode": "deterministic_fallback",
        })

    summary = (
        f"Snapshot for {role}: readiness {f'{readiness}%' if readiness is not None else 'pending evidence'}, "
        f"avg demonstrated proficiency {f'{demo_avg}%' if demo_avg is not None else 'not yet measured'}, "
        f"assessments {f'{assess_avg}%' if assess_avg is not None else 'none'}, "
        f"interviews {f'{iv_avg}%' if iv_avg is not None else 'none'}, "
        f"active streak {streak} day(s)."
    )
    return {
        "generation_mode": "deterministic_fallback",
        "model_used": None,
        "generated_at": now_iso,
        "weekly_summary": summary,
        "insights": items,
        "disclaimer": "Deterministic interpretation of your TalentOrbit metrics — not a hiring guarantee.",
    }


class AnalyticsAgent(BaseAgent):
    """Interprets cross-module career analytics safely using optional Groq AI."""

    name = "analytics_agent"
    timeout_seconds = 25.0

    async def execute(self, context: dict) -> AgentResult:
        metrics: dict[str, Any] = context.get("metrics") or {}
        ai_consent: bool = bool(context.get("ai_consent", False))
        fallback = build_deterministic_analytics_insights(metrics)

        if not ai_consent:
            return AgentResult(agent_name=self.name, status="completed", data=fallback)

        try:
            from ai.llm_engine import get_llm_engine

            engine = get_llm_engine()
            if not engine.is_configured():
                fallback["fallback_reason"] = "AI provider not configured."
                return AgentResult(agent_name=self.name, status="completed", data=fallback)

            now_iso = datetime.now(timezone.utc).isoformat()
            safe_metrics = {
                k: v for k, v in metrics.items()
                if k in {
                    "role_title", "readiness_score", "preparation_progress",
                    "confidence_score", "avg_demonstrated_proficiency",
                    "assessment_avg_score", "interview_avg_score",
                    "current_streak", "unverified_skills_count", "top_weak_skill",
                }
            }
            res = await engine.generate_structured(
                system_prompt=(
                    "You are TalentOrbit's AnalyticsAgent. Interpret the provided JSON learner metrics "
                    "into concise, actionable career insights. Never invent numbers, completed tasks, URLs, "
                    "or hiring guarantees. Return only valid structured JSON."
                ),
                user_prompt=json.dumps(safe_metrics),
                response_model=_AnalyticsInsightsSchema,
                schema_name="analytics_insights_v1",
            )
            parsed = res.parsed
            enriched_items = [
                {
                    "title": it.title,
                    "explanation": it.explanation,
                    "priority": it.priority if it.priority in ("low", "medium", "high", "critical") else "medium",
                    "supporting_metrics": safe_metrics,
                    "evidence_source": "TalentOrbit Cross-Module Metrics",
                    "recommended_action": it.recommended_action,
                    "destination_route": it.destination_route if it.destination_route.startswith("/") else "/analytics",
                    "generated_at": now_iso,
                    "generation_mode": "ai_groq",
                }
                for it in parsed.insights[:8]
            ]
            return AgentResult(
                agent_name=self.name,
                status="completed",
                data={
                    "generation_mode": "ai_groq",
                    "model_used": res.model_used,
                    "generated_at": now_iso,
                    "weekly_summary": parsed.weekly_summary,
                    "insights": enriched_items or fallback["insights"],
                    "disclaimer": "AI-generated interpretation of your TalentOrbit metrics — not a hiring guarantee.",
                },
            )
        except Exception:
            fallback["fallback_reason"] = "AI provider unavailable; returned deterministic insights."
            return AgentResult(
                agent_name=self.name,
                status="completed",
                data=fallback,
                warnings=["AnalyticsAgent fell back to deterministic mode."],
            )
