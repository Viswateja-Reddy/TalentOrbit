"""Base class for typed, bounded asynchronous TalentOrbit agents."""

from abc import ABC, abstractmethod
import asyncio
import logging
import time

from schemas.agent import AgentResult

logger = logging.getLogger("talentorbit.agents")


class BaseAgent(ABC):
    """Typed agent contract with automatic timing and timeout enforcement."""

    name: str = "base_agent"
    timeout_seconds: float = 20.0

    @abstractmethod
    async def execute(self, context: dict) -> AgentResult:
        """Run the agent logic and return a typed AgentResult."""

    async def run(self, context: dict, *, timeout_seconds: float | None = None) -> AgentResult:
        limit = timeout_seconds if timeout_seconds is not None else self.timeout_seconds
        start = time.perf_counter()
        try:
            result = await asyncio.wait_for(self.execute(context), timeout=limit)
            result.duration_ms = int((time.perf_counter() - start) * 1000)
            return result
        except asyncio.TimeoutError:
            elapsed = int((time.perf_counter() - start) * 1000)
            logger.warning("Agent '%s' timed out after %d ms", self.name, elapsed)
            return AgentResult(
                agent_name=self.name,
                status="failed",
                warnings=[f"{self.name} timed out before completing."],
                duration_ms=elapsed,
                error_code="AGENT_TIMEOUT",
            )
        except Exception as exc:
            elapsed = int((time.perf_counter() - start) * 1000)
            logger.warning("Agent '%s' failed with %s", self.name, type(exc).__name__)
            return AgentResult(
                agent_name=self.name,
                status="failed",
                warnings=[f"{self.name} encountered an error and fell back safely."],
                duration_ms=elapsed,
                error_code="AGENT_ERROR",
            )
