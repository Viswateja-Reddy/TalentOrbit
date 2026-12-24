"""Idempotent CLI backfill for existing users' Career Twins (Phase 11).

Usage:
    python -m scripts.backfill_career_twins --dry-run
    python -m scripts.backfill_career_twins
"""

import argparse
import asyncio
import json

from sqlalchemy import select

from core.database import AsyncSessionLocal
from models.user import User
from services.career_twin_service import sync_career_twin


async def _run(dry_run: bool) -> dict:
    async with AsyncSessionLocal() as db:
        users = (await db.execute(select(User))).scalars().all()
        if dry_run:
            return {"dry_run": True, "users_found": len(users)}
        created = 0
        updated = 0
        snaps = 0
        for u in users:
            res = await sync_career_twin(db, user=u, trigger_reason="backfill")
            if res["created_twin"]:
                created += 1
            else:
                updated += 1
            if res["snapshot_created"]:
                snaps += 1
        return {
            "dry_run": False,
            "users_processed": len(users),
            "twins_created": created,
            "twins_updated": updated,
            "snapshots_created": snaps,
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(_run(args.dry_run)), indent=2))


if __name__ == "__main__":
    main()
