"""Deterministic verification of Phase 13.1 Multi-Agent Coordination Bus."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.coordination_service import (
    AgentCoordinationBus,
    CoordinationEvent,
    EVENT_HANDLERS_MAP,
    SUPPORTED_EVENT_TYPES,
)


async def main() -> None:
    bus = AgentCoordinationBus()
    calls = {"ok": 0}

    async def ok_handler(ev: CoordinationEvent) -> None:
        calls["ok"] += 1

    async def failing_handler(ev: CoordinationEvent) -> None:
        raise RuntimeError("Simulated downstream analytics error")

    bus.subscribe("ASSESSMENT_COMPLETED", ok_handler)
    bus.subscribe("ASSESSMENT_COMPLETED", failing_handler)

    passed = 0
    total = 0

    def check(label: str, cond: bool) -> None:
        nonlocal passed, total
        total += 1
        if not cond:
            raise AssertionError(f"FAILED: {label}")
        passed += 1

    check("22 event types registered", len(SUPPORTED_EVENT_TYPES) == 22)
    check("every event has mapped handlers", all(et in EVENT_HANDLERS_MAP for et in SUPPORTED_EVENT_TYPES))

    ev1 = CoordinationEvent(
        event_type="ASSESSMENT_COMPLETED",
        user_id="user-1",
        source_module="assessments",
        source_record_id="test-101",
        revision="1",
    )
    r1 = await bus.dispatch(ev1)
    check("first dispatch processed with isolation warning", r1["status"] == "completed_with_warnings")
    check("ok handler still executed", calls["ok"] == 1)
    check("failing handler captured cleanly", len(r1["errors"]) == 1)

    # Duplicate event MUST be deduplicated
    r2 = await bus.dispatch(ev1)
    check("duplicate deduplicated", r2["status"] == "deduplicated")
    check("ok handler not re-run", calls["ok"] == 1)

    # Verify all 22 events dispatch cleanly
    for et in sorted(SUPPORTED_EVENT_TYPES):
        res = await bus.dispatch(
            CoordinationEvent(
                event_type=et,
                user_id="user-2",
                source_module="benchmark",
                source_record_id=f"rec-{et}",
            )
        )
        expected = "completed_with_warnings" if et == "ASSESSMENT_COMPLETED" else "processed"
        check(f"dispatch {et}", res["status"] == expected)

    # Scenario event strictly isolated
    check(
        "scenario isolated from actual skills",
        EVENT_HANDLERS_MAP["SCENARIO_SAVED"] == ["invalidate_scenario_view_only"],
    )

    print(f"Agent coordination benchmark: {passed}/{total} passed")


if __name__ == "__main__":
    asyncio.run(main())
