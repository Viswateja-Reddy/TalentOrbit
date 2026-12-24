"""Idempotent CLI ingestion script for the curated assessment question bank.

Syncs data/knowledge_base/assessment_questions.json into the
``assessment_question_bank`` table while preserving historical attempt snapshots.

Usage from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_assessment_bank --dry-run
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_assessment_bank --validate-only
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_assessment_bank
    .\\.venv\\Scripts\\python.exe -m scripts.ingest_assessment_bank --verify
"""

import argparse
import asyncio
import json

from sqlalchemy import func, select

from core.config import settings
from core.database import AsyncSessionLocal as SessionLocal
from models.assessment_extensions import AssessmentBankQuestion
from utils.assessment_validator import validate_mcq_dict
from utils.skill_normalizer import canonicalize_skill


async def run_ingest(*, dry_run: bool = False, validate_only: bool = False, verify: bool = False) -> dict:
    q_path = settings.knowledge_base_path / "assessment_questions.json"
    if not q_path.exists():
        raise FileNotFoundError(f"Missing compiled question bank at {q_path}")

    items = json.loads(q_path.read_text(encoding="utf-8"))
    invalid = 0
    for q in items:
        ok, _ = validate_mcq_dict(q)
        if not ok:
            invalid += 1
    if invalid:
        raise ValueError(f"Validation failed: {invalid} invalid question(s) detected.")

    if validate_only:
        return {"mode": "validate_only", "valid_items": len(items), "invalid_items": invalid}

    async with SessionLocal() as db:
        if verify:
            db_count = (await db.execute(select(func.count(AssessmentBankQuestion.id)))).scalar_one()
            return {
                "mode": "verify",
                "json_count": len(items),
                "db_count": db_count,
                "consistent": db_count == len(items),
            }

        existing_rows = {
            r.question_key: r
            for r in (await db.execute(select(AssessmentBankQuestion))).scalars().all()
        }
        inserted = 0
        updated = 0
        unchanged = 0

        for q in items:
            key = q["id"]
            _, norm, _ = canonicalize_skill(q["skill"])
            row = existing_rows.get(key)
            if row is None:
                inserted += 1
                if not dry_run:
                    db.add(
                        AssessmentBankQuestion(
                            question_key=key,
                            version=int(q.get("version") or 1),
                            question_text=q["question"],
                            options=q["options"],
                            correct_option_id=q["correct_option_id"],
                            explanation=q["explanation"],
                            distractor_explanations=q.get("distractor_explanations"),
                            primary_skill=q["skill"],
                            primary_skill_normalized=norm,
                            secondary_skills=q.get("secondary_skills") or [],
                            topic=q.get("topic") or "General",
                            difficulty=q.get("difficulty") or "medium",
                            category=q.get("category") or "conceptual",
                            career_roles=q.get("career_roles") or [],
                            company_tags=q.get("company_tags") or [],
                            estimated_seconds=int(q.get("estimated_seconds") or 60),
                            source_type=q.get("source_type") or "talentorbit_curated",
                            source_references=q.get("source_references") or [],
                            verification_status=q.get("verification_status") or "original_unreviewed",
                            content_hash=q.get("content_hash") or "",
                            is_active=bool(q.get("is_active", True)),
                        )
                    )
            else:
                if row.content_hash != q.get("content_hash") or row.verification_status != q.get("verification_status"):
                    updated += 1
                    if not dry_run:
                        row.version = max(row.version, int(q.get("version") or 1))
                        row.question_text = q["question"]
                        row.options = q["options"]
                        row.correct_option_id = q["correct_option_id"]
                        row.explanation = q["explanation"]
                        row.content_hash = q.get("content_hash") or ""
                        row.verification_status = q.get("verification_status") or "original_unreviewed"
                        row.is_active = bool(q.get("is_active", True))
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    res = asyncio.run(
        run_ingest(dry_run=args.dry_run, validate_only=args.validate_only, verify=args.verify)
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
