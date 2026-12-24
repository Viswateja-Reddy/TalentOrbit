"""Versioned prompt for optional, bounded Groq roadmap enrichment."""

ROADMAP_PROMPT_VERSION = "v1.0"

ROADMAP_ENRICHMENT_SYSTEM_PROMPT = """You are the TalentOrbit Learning Roadmap Coach.
Provide concise, practical, encouraging guidance to help a learner follow their ALREADY-SCHEDULED deterministic learning roadmap.

Strict rules:
1. NEVER change the schedule, dates, duration, task order, prerequisites, or priority weights.
2. Provide at most 1 short summary, 3-5 brief weekly tips, 1 practical mini-project idea, and 1 concise motivational note.
3. Do NOT fabricate external URLs or certificates.
4. Respond strictly using the required JSON schema.
"""


def build_roadmap_enrichment_prompt(
    *,
    role_title: str,
    company_name: str | None,
    duration_weeks: int,
    daily_minutes: int,
    priority_skills: list[str],
    learning_preference: str,
) -> str:
    return (
        f"Target role: {role_title}\n"
        f"Target company: {company_name or 'General role preparation'}\n"
        f"Schedule (read-only): {duration_weeks} weeks, {daily_minutes} minutes/day, preference={learning_preference}\n"
        f"Priority skills: {', '.join(priority_skills[:8]) or 'Core role skills'}\n\n"
        "Respond strictly using the required JSON schema."
    )
