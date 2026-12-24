"""Deterministic benchmark across all 15 x 15 = 225 ordered role transition pairs."""

import asyncio
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from core.database import AsyncSessionLocal
from models.career_role import CareerRole, RoleSkillRequirement
from models.skill import Skill
from utils.transition_engine import build_rich_transition_analysis


async def main() -> None:
    async with AsyncSessionLocal() as db:
        roles = (await db.execute(select(CareerRole).order_by(CareerRole.title))).scalars().all()
        rows = (await db.execute(select(RoleSkillRequirement, Skill).join(Skill, Skill.id == RoleSkillRequirement.skill_id))).all()
        reqs_by_role = {}
        for rq, sk in rows:
            tgt = float(rq.required_proficiency) * 100.0 if (rq.required_proficiency and rq.required_proficiency <= 1.0) else float(rq.required_proficiency or 70.0)
            reqs_by_role.setdefault(rq.role_id, []).append({
                "skill_id": str(sk.id),
                "skill_name": sk.name,
                "category": sk.category or "General",
                "target_proficiency": tgt,
                "importance_weight": float(rq.importance_weight or 0.5),
                "current_proficiency": None,
            })

    total = 0
    passed = 0
    failures = []
    for src in roles:
        for dst in roles:
            total += 1
            res = build_rich_transition_analysis(
                current_role={"id": str(src.id), "title": src.title},
                target_role={"id": str(dst.id), "title": dst.title},
                current_reqs=reqs_by_role.get(src.id, []),
                target_reqs=reqs_by_role.get(dst.id, []),
                twin_skill_map={},
                weekly_hours=10.0,
            )
            ov = res["weighted_overlap_pct"]
            cx = res["complexity"]["score"]
            hrs = res["effort"]["total_estimated_hours"]
            ok = (
                0.0 <= ov <= 100.0
                and 0.0 <= cx <= 100.0
                and hrs >= 0.0
                and not math.isnan(ov)
                and not math.isnan(cx)
                and len(res["learning_sequence"]) >= 3
            )
            if src.id == dst.id and reqs_by_role.get(src.id):
                ok = ok and abs(ov - 100.0) < 0.01 and res["additional_count"] == 0
            if ok:
                passed += 1
            else:
                failures.append((src.title, dst.title, ov, cx, hrs))

    print(f"Transition benchmark: {passed}/{total} passed ({len(roles)}x{len(roles)} ordered role pairs)")
    if failures:
        print("Failures:", failures[:5])
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
