"""Bounded, SSRF-safe Web Agent for official company career pages + optional Tavily adapter."""

from datetime import datetime, timedelta, timezone
import hashlib
import logging

from bs4 import BeautifulSoup
import httpx

from ai.agents.base_agent import BaseAgent
from core.config import settings
from schemas.agent import AgentResult
from schemas.company_requirements import CompanyRequirementSnapshot
from utils.source_validation import UnsafeURLError, extract_domain, validate_outbound_url

logger = logging.getLogger("talentorbit.agents.web")

_KNOWN_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "SQL",
    "React.js", "Node.js", "FastAPI", "Django", "Spring Boot",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Docker", "Kubernetes",
    "AWS", "Azure", "Google Cloud", "REST APIs", "Git", "Linux",
    "Machine Learning", "Deep Learning", "PyTorch", "Embedded C", "RTOS",
]


def _extract_clean_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        tag.decompose()
    return " ".join(soup.get_text(separator=" ").split())


def _extract_mentioned_skills(text: str) -> list[str]:
    lowered = f" {text.lower()} "
    found = []
    for skill in _KNOWN_SKILLS:
        probe = skill.lower().replace(".js", "")
        if f" {probe} " in lowered or f" {skill.lower()} " in lowered:
            found.append(skill)
    return found


class WebAgent(BaseAgent):
    name = "web_agent"
    timeout_seconds = 12.0

    async def execute(self, context: dict) -> AgentResult:
        company_name: str | None = context.get("company_name")
        role_title: str | None = context.get("role_title")
        official_url: str | None = context.get("official_url")
        include_live: bool = bool(context.get("include_live_requirements", False))
        company_role_row = context.get("company_role_row")

        if not company_name:
            return AgentResult(
                agent_name=self.name,
                status="skipped",
                data=None,
                data_freshness="not_applicable",
            )

        # Build baseline snapshot from structured catalog (never invents missing numeric cutoffs)
        baseline = CompanyRequirementSnapshot(
            company_name=company_name,
            role_title=role_title,
            minimum_cgpa=getattr(company_role_row, "minimum_cgpa", None),
            eligible_branches=list(getattr(company_role_row, "eligible_branches", None) or []),
            source_url=getattr(company_role_row, "source_url", None) or official_url,
            source_type="catalog_guidance",
            freshness="catalog_guidance",
            notes=[
                "Catalog entries reference official company careers pages. "
                "Exact drive-specific cutoffs vary by cohort and location."
            ],
        )

        if not include_live or not settings.WEB_AGENT_ENABLED:
            return AgentResult(
                agent_name=self.name,
                status="completed",
                data=baseline,
                evidence_refs=[baseline.source_url] if baseline.source_url else [],
                data_freshness="catalog_guidance",
            )

        target_url = baseline.source_url
        if not target_url:
            return AgentResult(
                agent_name=self.name,
                status="partial",
                data=baseline,
                warnings=["No official careers URL configured for this company."],
                data_freshness="unavailable",
            )

        allowed_domain = extract_domain(target_url)
        allowed_domains = {allowed_domain} if allowed_domain else set()
        try:
            safe_url = validate_outbound_url(
                target_url,
                allowed_domains=allowed_domains,
                require_https=True,
                resolve_dns=False,
            )
        except UnsafeURLError as exc:
            return AgentResult(
                agent_name=self.name,
                status="partial",
                data=baseline,
                warnings=[f"Skipped external retrieval: {exc}"],
                error_code="UNSAFE_URL_BLOCKED",
                data_freshness="catalog_guidance",
            )

        # Bounded HTTPS fetch with strict redirect re-validation and size limit
        try:
            async with httpx.AsyncClient(
                timeout=float(settings.WEB_AGENT_TIMEOUT_SECONDS),
                follow_redirects=False,
                headers={"User-Agent": "TalentOrbit-CareerResearch/1.0"},
            ) as client:
                resp = await client.get(safe_url)
                if resp.is_redirect and resp.headers.get("location"):
                    redir = resp.headers["location"]
                    validate_outbound_url(
                        redir,
                        allowed_domains=allowed_domains,
                        require_https=True,
                    )
                    resp = await client.get(redir)
                resp.raise_for_status()
                raw = resp.content[: settings.WEB_AGENT_MAX_RESPONSE_BYTES]
                ctype = resp.headers.get("content-type", "").lower()
                if "html" not in ctype and "text" not in ctype:
                    return AgentResult(
                        agent_name=self.name,
                        status="partial",
                        data=baseline,
                        warnings=["Official careers page returned non-HTML content."],
                        data_freshness="catalog_guidance",
                    )
                text = _extract_clean_text(raw.decode("utf-8", errors="ignore"))
                mentioned = _extract_mentioned_skills(text)
                now_iso = datetime.now(timezone.utc).isoformat()
                baseline.required_technical_skills = mentioned[:15]
                baseline.source_type = "official_careers"
                baseline.freshness = "verified_current_source"
                baseline.retrieved_at = now_iso
                baseline.notes.append(
                    "Fetched directly from official company domain (no personal user data sent)."
                )
                return AgentResult(
                    agent_name=self.name,
                    status="completed",
                    data=baseline,
                    evidence_refs=[safe_url],
                    data_freshness="verified_current_source",
                )
        except Exception as exc:
            logger.info("WebAgent fallback for %s: %s", company_name, type(exc).__name__)
            baseline.freshness = "catalog_guidance"
            return AgentResult(
                agent_name=self.name,
                status="partial",
                data=baseline,
                warnings=[
                    "Live company careers retrieval was unavailable; continuing with catalog guidance."
                ],
                error_code="WEB_FETCH_UNAVAILABLE",
                data_freshness="catalog_guidance",
            )
