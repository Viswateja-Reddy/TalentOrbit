# TalentOrbit Roadmap Scheduling Evaluation Report (Phase 8.1)

## Methodology

Executed with [`backend/scripts/evaluate_roadmaps.py`](../backend/scripts/evaluate_roadmaps.py) using **deterministic scheduling only (AI enrichment disabled)**:

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m scripts.evaluate_roadmaps
Pop-Location
```

- **Matrix:** `15 career roles × 52 durations (1–52 weeks) × 6 daily study times (30, 60, 90, 120, 180, 240 min)` = **`4,680` plans**
- **Study schedule:** Monday–Friday (Saturday and Sunday excluded)
- **Skill state:** All role skills evaluated as `missing` (maximum curriculum load stress test)
- **Curriculum datasets:**
  - `data/knowledge_base/learning_topics.json`: `626` units across `112` skills
  - `data/knowledge_base/roadmap_projects.json`: `30` multi-stage role-specific projects (`2` per role)

## Aggregate Results (4,680 Plans)

| Metric | Result |
|---|---:|
| Total evaluated plans | **4,680** |
| Full feasible plans | **3,460** |
| Valid partial plans (honestly deferred excess) | **1,220** |
| Valid early-completion plans | **0** |
| Unexplained empty-week cases | **0** |
| Daily capacity violations | **0** |
| Deadline violations | **0** |
| Excluded-day (weekend) violations | **0** |
| Duplicate `stable_key` task violations | **0** |
| Zero/negative duration task violations | **0** |
| Average capacity utilization | **60.6%** |
| Median latency | **26.47 ms** |
| P95 latency | **45.65 ms** |
| Max latency | **255.48 ms** |

## Per-Role Unexplained Empty Weeks

All 15 career roles recorded **`0`** unexplained empty-week cases across all `312` combinations (`52 durations × 6 daily limits`) per role:

- Software Development Engineer: `0`
- Full Stack Developer: `0`
- Frontend Developer: `0`
- Backend Developer: `0`
- Python Developer: `0`
- Java Developer: `0`
- Data Analyst: `0`
- Data Scientist: `0`
- Machine Learning Engineer: `0`
- AI Engineer: `0`
- DevOps Engineer: `0`
- Cloud Engineer: `0`
- Cybersecurity Analyst: `0`
- Embedded Software Engineer: `0`
- IoT Developer: `0`

## Reported Browser Scenarios (After Fix, AI Disabled)

| Scenario | Available Min | Scheduled Min | Topics | Tasks | Empty Weeks | Early Completion | Weekly Minutes |
|---|---:|---:|---:|---:|---:|---|---|
| AI Engineer (`8w × 180m/d`) | 7,200 | 6,330 | 99 | 117 | **0** | `false` | `[795, 795, 840, 795, 795, 840, 900, 570]` |
| AI Engineer (`16w × 180m/d`) | 14,400 | 8,730 | 139 | 160 | **0** | `false` | `[570, 555, 585, 585, 555, 555, 555, 600, 570, 630, 570, 600, 600, 600, 540, 60]` |
| Backend Developer (`8w × 120m/d`) | 4,800 | 4,215 | 61 | 79 | **0** | `false` | `[570, 570, 600, 585, 585, 570, 600, 135]` |
| Frontend Developer (`16w × 120m/d`) | 9,600 | 7,605 | 113 | 141 | **0** | `false` | `[495, 495, 525, 480, 510, 510, 510, 495, 525, 510, 510, 480, 480, 480, 480, 120]` |

## Notes on Trailing Final Weeks

In longer plans where the total curriculum finishes cleanly during the final week (e.g., `60 min` in week 16 of the `AI Engineer 16w × 180m/d` plan or `120 min` in week 16 of `Frontend Developer 16w × 120m/d`), the final week still holds meaningful consolidation/project wrap-up rather than an unexplained empty buffer week.
