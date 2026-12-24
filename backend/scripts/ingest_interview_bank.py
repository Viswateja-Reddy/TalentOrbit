"""Idempotent CLI ingestion & verification script for the Phase 10.1 interview bank.

Syncs the complete file-backed open-ended interview question bank (legacy 200 +
modular data/knowledge_base/interviews/**/*.json) into ``interview_questions``
so SQL and file-backed runtime inventory stay consistent (NEVER indexes private
reference answers into Qdrant).

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_interview_bank --validate-only
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_interview_bank --dry-run
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_interview_bank
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_interview_bank --verify
"""

import argparse
import asyncio
import hashlib
import json

from sqlalchemy import func, select

from core.database import AsyncSessionLocal
from models.knowledge import InterviewQuestion
from services.interview_question_bank_service import (
    clear_interview_bank_cache,
    load_interview_bank,
)


def _hash(q: dict) -> str:
    payload = "||".join([
        str(q.get("question", "")).strip().lower(),
        str(q.get("difficulty", "")).strip().lower(),
        str(q.get("reference_answer", "")).strip().lower(),
    ])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def run_ingest(*, dry_run: bool = False, validate_only: bool = False, verify: bool = False) -> dict:
    clear_interview_bank_cache()
    items = load_interview_bank()
    invalid = sum(1 for q in items if not str(q.get("question", "")).strip())
    if invalid:
        raise ValueError(f"{invalid} empty interview question(s) detected.")

    if validate_only:
        return {"mode": "validate_only", "valid_items": len(items), "invalid_items": invalid}

    async with AsyncSessionLocal() as db:
        if verify:
            db_count = (await db.execute(select(func.count(InterviewQuestion.id)))).scalar_one()
            return {
                "mode": "verify",
                "file_count": len(items),
                "db_count": db_count,
                "consistent": db_count == len(items),
            }

        existing = {
            r.question_key: r
            for r in (await db.execute(select(InterviewQuestion))).scalars().all()
        }
        inserted = 0
        updated = 0
        unchanged = 0

        for q in items:
            key = q["question_id"]
            h = _hash(q)
            row = existing.get(key)
            if row is None:
                inserted += 1
                if not dry_run:
                    db.add(
                        InterviewQuestion(
                            question_key=key,
                            category=q.get("norm_category") or "technical",
                            difficulty=str(q.get("difficulty") or "medium").lower(),
                            question_type=str(q.get("question_type") or "conceptual"),
                            question_text=q["question"],
                            skill_ids=list(q.get("skills") or []),
                            role_ids=list(q.get("norm_roles") or []),
                            reference_answer=str(q.get("reference_answer") or ""),
                            expected_key_points=list(q.get("expected_key_points") or []),
                            follow_ups=list(q.get("follow_ups") or []),
                            source_classification=str(q.get("source_classification") or "talentorbit_original"),
                            dataset_version=str(q.get("dataset_version") or "3.1"),
                            content_hash=h,
                        )
                    )
            else:
                if row.content_hash != h:
                    updated += 1
                    if not dry_run:
                        row.question_text = q["question"]
                        row.difficulty = str(q.get("difficulty") or "medium").lower()
                        row.role_ids = list(q.get("norm_roles") or [])
                        row.reference_answer = str(q.get("reference_answer") or "")
                        row.expected_key_points = list(q.get("expected_key_points") or [])
                        row.follow_ups = list(q.get("follow_ups") or [])
                        row.content_hash = h
                else:
                    unchanged += 1

        if not dry_run:
            await db.commit()

        return {
            "mode": "dry_run" if dry_run else "ingest",
            "total_source": len(items),
            "inserted": inserted,
            "updated": updated,
            "unchanged": unchanged,
        }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--validate-only", action="store_true")
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    print(json.dumps(asyncio.run(run_ingest(dry_run=args.dry_run, validate_only=args.validate_only, verify=args.verify)), indent=2))


if __name__ == "__main__":
    main()
