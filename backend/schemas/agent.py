"""Typed contracts for TalentOrbit multi-agent execution envelopes."""

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

AgentStatus = Literal[
    "pending",
    "running",
    "completed",
    "partial",
    "failed",
    "skipped",
]


class AgentExecutionSummary(BaseModel):
    """Safe, concise execution summary returned per agent (no internal prompts/secrets)."""

    agent_name: str
    status: AgentStatus
    duration_ms: int = 0
    warnings: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    error_code: Optional[str] = None
    data_freshness: Optional[str] = None


class AgentResult(BaseModel):
    """Generic internal result envelope passed between agents and orchestrator."""

    agent_name: str
    status: AgentStatus
    data: Any = None
    warnings: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    duration_ms: int = 0
    error_code: Optional[str] = None
    data_freshness: Optional[str] = None

    def to_summary(self) -> AgentExecutionSummary:
        return AgentExecutionSummary(
            agent_name=self.agent_name,
            status=self.status,
            duration_ms=self.duration_ms,
            warnings=self.warnings,
            evidence_refs=self.evidence_refs,
            error_code=self.error_code,
            data_freshness=self.data_freshness,
        )
