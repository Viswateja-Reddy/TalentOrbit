# Roadmap Architecture & Algorithm

## Pipeline

```mermaid
flowchart LR
    SG[Owned Phase 7 Analysis] --> DAG[Prerequisite DAG\nTopological Sort]
    LT[learning_topics.json\n224 Topics] --> DAG
    DAG --> SCH[Deterministic Scheduler\nInteger Minutes]
    LR[SQL learning_resources] --> SCH
    SCH --> MS[Milestones & Weeks]
    MS --> AI[Optional Groq Enrichment\nSingle Call]
    AI --> DB[(roadmaps, roadmap_topics,\nroadmap_tasks, roadmap_milestones,\nroadmap_versions)]
```

## Formulas

- **Capacity:** `total_minutes = eligible_study_days * daily_minutes`. Pace buffers: `relaxed` 25%, `balanced` 12%, `intensive` 5%.
- **Effort-weighted progress:** `100 * sum(duration_min of completed required tasks) / sum(duration_min of all required tasks)`.
- **Example:** `30 (done) + 60 (done) + 90 (pending) + 120 (pending) = 90/300 = 30%` (task-count completion `2/4 = 50%` shown separately).
