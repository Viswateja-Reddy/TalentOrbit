"""Generate data/knowledge_base/manifest.json with checksums and unique counts."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from core.config import settings


def main() -> None:
    kb = settings.knowledge_base_path
    files = [
        ("skills.json", "skill_id", "talentorbit_curated"),
        ("companies.json", "company_id", "official_url_referenced"),
        ("career_roles.json", "role_id", "talentorbit_heuristic"),
        ("learning_resources.json", "resource_id", "url_not_checked"),
        ("interview_questions.json", "question_id", "talentorbit_original"),
        ("skill_guides.json", "id", "talentorbit_authored"),
        ("career_faqs.json", "id", "talentorbit_authored"),
    ]
    entries = []
    for fname, id_key, source_cls in files:
        p = kb / fname
        raw = p.read_bytes()
        data = json.loads(raw.decode("utf-8"))
        unique_ids = len({row[id_key] for row in data})
        entries.append(
            {
                "dataset_name": fname,
                "dataset_version": "2.0",
                "schema_version": "2.0",
                "record_count": len(data),
                "unique_count": unique_ids,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "source_classification": source_cls,
            }
        )

    roles = json.loads((kb / "career_roles.json").read_text(encoding="utf-8"))
    eval_path = kb / "evaluation" / "retrieval_queries.json"
    eval_data = json.loads(eval_path.read_text(encoding="utf-8"))

    manifest = {
        "manifest_version": "2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "datasets": entries,
        "role_skill_mappings": sum(len(r["skills"]) for r in roles),
        "evaluation_queries": len(eval_data),
        "note": "Learning resource URLs are marked url_not_checked in offline mode; company eligibility cutoffs are left null where unverified.",
    }
    out = kb / "manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
