"""Centralized Multi-Agent & Cross-Module Event Coordination Bus (Phase 13.1).

Provides lightweight, idempotent, failure-isolated, circular-dependency-safe
event dispatch across TalentOrbit modules WITHOUT requiring Redis/Celery or
triggering automatic paid AI calls.
"""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import logging
from typing import Any, Awaitable, Callable, Optional
import uuid

logger = logging.getLogger("talentorbit.coordination")

SUPPORTED_EVENT_TYPES: frozenset[str] = frozenset({
    "PROFILE_UPDATED",
    "SKILL_ADDED",
    "SKILL_UPDATED",
    "SKILL_REMOVED",
    "RESUME_ANALYZED",
    "RESUME_SKILLS_SYNCED",
    "SKILL_GAP_ANALYZED",
    "ROADMAP_CREATED",
    "ROADMAP_ADAPTED",
    "ROADMAP_TASK_COMPLETED",
    "ROADMAP_TASK_UNDONE",
    "ROADMAP_MILESTONE_COMPLETED",
    "ASSESSMENT_COMPLETED",
    "INTERVIEW_COMPLETED",
    "INTERVIEW_EVALUATION_UPDATED",
    "SKILL_EVIDENCE_CHANGED",
    "CAREER_TWIN_UPDATED",
    "READINESS_CALCULATED",
    "SCENARIO_SAVED",
    "GOAL_CREATED",
    "GOAL_UPDATED",
    "GOAL_COMPLETED",
})

# Explicit acyclic dependency map (event -> downstream deterministic actions)
EVENT_HANDLERS_MAP: dict[str, list[str]] = {
    "PROFILE_UPDATED": ["invalidate_dashboard", "sync_action_center"],
    "SKILL_ADDED": ["refresh_career_twin_eligibility", "invalidate_analytics", "sync_action_center"],
    "SKILL_UPDATED": ["refresh_career_twin_eligibility", "invalidate_analytics", "sync_action_center"],
    "SKILL_REMOVED": ["reconcile_analytics", "sync_action_center"],
    "RESUME_ANALYZED": ["sync_action_center"],
    "RESUME_SKILLS_SYNCED": ["refresh_career_twin_eligibility", "invalidate_analytics", "sync_action_center"],
    "SKILL_GAP_ANALYZED": ["invalidate_analytics", "sync_action_center"],
    "ROADMAP_CREATED": ["invalidate_learning_analytics", "sync_action_center"],
    "ROADMAP_ADAPTED": ["invalidate_learning_analytics", "sync_action_center"],
    "ROADMAP_TASK_COMPLETED": ["invalidate_learning_analytics", "sync_goals", "invalidate_heatmap"],
    "ROADMAP_TASK_UNDONE": ["invalidate_learning_analytics", "sync_goals", "invalidate_heatmap"],
    "ROADMAP_MILESTONE_COMPLETED": ["sync_goals", "invalidate_learning_analytics"],
    "ASSESSMENT_COMPLETED": ["refresh_career_twin_eligibility", "sync_goals", "invalidate_assessment_analytics", "invalidate_heatmap"],
    "INTERVIEW_COMPLETED": ["refresh_career_twin_eligibility", "sync_goals", "invalidate_interview_analytics", "invalidate_heatmap"],
    "INTERVIEW_EVALUATION_UPDATED": ["refresh_career_twin_eligibility", "invalidate_interview_analytics"],
    "SKILL_EVIDENCE_CHANGED": ["invalidate_skill_analytics", "sync_goals"],
    "CAREER_TWIN_UPDATED": ["invalidate_skill_analytics", "sync_goals", "sync_action_center"],
    "READINESS_CALCULATED": ["sync_goals", "invalidate_readiness_analytics"],
    "SCENARIO_SAVED": ["invalidate_scenario_view_only"],  # Strictly isolated — never touches actual proficiency!
    "GOAL_CREATED": ["invalidate_goals"],
    "GOAL_UPDATED": ["invalidate_goals"],
    "GOAL_COMPLETED": ["invalidate_goals", "invalidate_dashboard"],
}


@dataclass
class CoordinationEvent:
    event_type: str
    user_id: str
    source_module: str
    source_record_id: str
    revision: str = "1"
    correlation_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    occurred_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def idempotency_key(self) -> str:
        raw = f"{self.event_type}|{self.user_id}|{self.source_module}|{self.source_record_id}|{self.revision}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


class AgentCoordinationBus:
    """In-process idempotent, failure-isolated event dispatcher."""

    def __init__(self, *, max_seen: int = 10000, max_log: int = 250) -> None:
        self._seen_keys: set[str] = set()
        self._seen_order: deque[str] = deque(maxlen=max_seen)
        self._max_seen = max_seen
        self._log: deque[dict[str, Any]] = deque(maxlen=max_log)
        self._subscribers: dict[str, list[Callable[[CoordinationEvent], Awaitable[None]]]] = {}

    def subscribe(self, event_type: str, handler: Callable[[CoordinationEvent], Awaitable[None]]) -> None:
        if event_type not in SUPPORTED_EVENT_TYPES:
            raise ValueError(f"Unsupported event type: {event_type}")
        self._subscribers.setdefault(event_type, []).append(handler)

    def _record_seen(self, key: str) -> None:
        if len(self._seen_order) >= self._max_seen:
            oldest = self._seen_order.popleft()
            self._seen_keys.discard(oldest)
        self._seen_order.append(key)
        self._seen_keys.add(key)

    async def dispatch(self, event: CoordinationEvent) -> dict[str, Any]:
        if event.event_type not in SUPPORTED_EVENT_TYPES:
            raise ValueError(f"Unsupported coordination event '{event.event_type}'.")

        key = event.idempotency_key
        if key in self._seen_keys:
            return {
                "event_id": key,
                "event_type": event.event_type,
                "status": "deduplicated",
                "handlers_executed": 0,
                "errors": [],
            }

        self._record_seen(key)
        planned = EVENT_HANDLERS_MAP.get(event.event_type, [])
        executed = 0
        errors: list[str] = []

        for handler in self._subscribers.get(event.event_type, []):
            try:
                await handler(event)
                executed += 1
            except Exception as exc:
                # Failure isolation: never lose source submission due to analytics error
                errors.append(type(exc).__name__)
                logger.warning(
                    "Coordination handler failed for %s (%s): %s",
                    event.event_type,
                    key,
                    type(exc).__name__,
                )

        record = {
            "event_id": key,
            "event_type": event.event_type,
            "user_id": event.user_id,
            "source_module": event.source_module,
            "source_record_id": event.source_record_id,
            "planned_actions": planned,
            "handlers_executed": executed,
            "errors": errors,
            "occurred_at": event.occurred_at,
            "status": "completed_with_warnings" if errors else "processed",
        }
        self._log.append(record)
        return record

    def recent_events(self, user_id: Optional[str] = None, limit: int = 20) -> list[dict[str, Any]]:
        items = list(self._log)
        if user_id is not None:
            items = [e for e in items if e["user_id"] == user_id]
        return list(reversed(items))[:limit]

    def reset_for_tests(self) -> None:
        self._seen_keys.clear()
        self._seen_order.clear()
        self._log.clear()


coordination_bus = AgentCoordinationBus()
