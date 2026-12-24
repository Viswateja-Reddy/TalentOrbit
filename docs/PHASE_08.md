# Phase 8 — Personalized and Adaptive Learning Roadmap

## Implemented Scope

- **Datasets (`data/knowledge_base/`):**
  - `learning_topics.json`: **224** structured learning topics covering **112** catalog skills and all **15** career roles.
  - `skill_prerequisites.json`: Directed prerequisite graph across CS, Web, Backend, Data, AI/ML, Cloud/DevOps, Security, and Embedded/IoT.
  - Existing **389-vector** Qdrant collection preserved untouched.
- **Database Migration:** `aab999a9b051` → **`09ae35b74ee7`** (`add_roadmap_extensions`: `roadmap_tasks`, `roadmap_milestones`, `roadmap_versions`). Reuses existing `roadmaps`, `roadmap_topics`, and `roadmap_progress` tables.
- **Core Modules:**
  - `backend/utils/prerequisite_graph.py`: Deterministic DAG topological sort with priority tie-breaking and cycle detection.
  - `backend/utils/workload_estimator.py`: Integer-minute capacity math, pace buffer fractions (`relaxed`/`balanced`/`intensive`), effort estimation, and effort-weighted progress formula.
  - `backend/services/roadmap_scheduling_service.py`: Builds prerequisite-ordered, daily-capacity-respecting weekly plans, attaches catalog learning resources, identifies deferred topics & shortfall, and generates milestones.
  - `backend/ai/agents/roadmap_agent.py`: Coordinates deterministic plan generation + optional single Groq enrichment call with safe fallback.
  - `backend/services/roadmap_service.py` & `backend/routers/roadmaps.py`: Full authenticated lifecycle (`/options`, `/preview`, `/generate`, `/active`, `/{id}`, `/{id}/tasks/{tid}`, `/adapt-preview`, `/adapt`, `/pause`, `/resume`, `/archive`, `/versions`, `/enrich`, `DELETE`).
- **Frontend (`frontend/src/pages/LearningRoadmap.jsx`):** Protected `/roadmap` route enabled in sidebar, connected from Dashboard and Skill Gap Analysis (`Generate learning roadmap`). Includes 3-step creation wizard, live capacity calculation, Recharts weekly planned vs completed effort chart, expandable timeline, calendar view toggle, milestones, Adapt roadmap modal preserving completed tasks, pause/resume, and version history.
