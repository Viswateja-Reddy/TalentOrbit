# Phase 13.1 Requirement Gap Audit

Audit performed against the actual Phase 13 implementation prior to Phase 13.1 refinements.

| Area | Existing Phase 13 Support | Gap Identified | Phase 13.1 Correction |
|---|---|---|---|
| **Dashboard (`Dashboard.jsx`)** | Bento layout, orbital hero, KPIs, schedule, actions, activity, goals | Missing prominent "Your Next Best Move" card, clickable readiness component drawer, and per-user widget personalization (show/hide/reorder/density) | Add `GET/PATCH /dashboard/preferences` (persisted per user), interactive readiness component drawer, "Your Next Best Move" card, and accessible widget customization controls |
| **Skill Analytics** | Radar (top 8), scatter confidence matrix, searchable table | Missing category treemap, bullet gap view, evidence source breakdown, and cross-module skill matrix | Extend `get_skills_analytics` with treemap hierarchy, evidence breakdown, and fastest-improving/stale summary |
| **Learning & Roadmaps** | Effort-weighted %, weekly workload bars, milestones | Missing burndown chart data and roadmap health classification | Add burndown points & health classification to `get_learning_analytics` |
| **Assessments** | Score trend, weighted vs unweighted accuracy, difficulty breakdown | Missing rolling average, score volatility, and completion rate | Extend `get_assessments_analytics` with rolling avg, volatility, and completion rate |
| **Mock Interviews** | Evaluated avg, coverage %, type comparison, score trend | Missing evaluation quality distribution summary | Extend `get_interviews_analytics` safely (never converting `None` to `0`) |
| **Activity Heatmap** | Fixed 180-day total event count grid + streaks | Missing `7/30/90/180/365d` selector and metric switcher | Upgrade `get_activity_heatmap` + interactive Heatmap controls & event detail drawer |
| **Cross-Module Intelligence** | 2 discrepancy rules + safe Pearson (`min_samples=5`) | Missing additional rules (high readiness + low confidence, stale high-importance skills, goals at risk) and skill matrix | Expand `get_cross_module_intelligence` with full deterministic rule set + skill matrix |
| **Multi-Agent Coordination** | `SkillGapOrchestrator` + `AnalyticsAgent` | Missing centralized idempotent event bus covering the 22 domain event types | Create `backend/services/coordination_service.py` with idempotent event ledger, circular-loop guard, and bounded execution |
| **AI Analytics Workflows** | Single overview `AnalyticsAgent` run | Missing 4 named workflows (`performance_summary`, `explain_weaknesses`, `next_7_days`, `explain_changes`), insight history, and delete | Extend `AnalyticsAgent` + `analytics_service.py` + endpoints (`GET /analytics/insights/history`, `DELETE /analytics/insights/{id}`) |
| **Predictive Intelligence** | Fixed 8-week projection inside `/analytics/overview` | Missing dedicated **Predictions & Outlook** tab with horizon (`7/14/30/60/90d`) & sensitivity (`weekly_hours`) controls | Add `GET /analytics/projections` and dedicated Predictions & Outlook tab |
| **Action Center** | Active ranked list + snooze/dismiss/complete | Missing state filters (`all/today/high/overdue/snoozed/completed/dismissed`), snooze durations (`1/3/7d`), and restore | Upgrade `action_center_service.py` + `GET /analytics/actions` filter parameter |
| **Personal Goals** | CRUD + auto-tracking + history | Missing explicit `target_mode` (`absolute` vs `additional`) so `13 + 2 = 15` tracks `14 -> 50%` accurately | Upgrade `goal_service.py` & `routers/goals.py` + creation wizard UI |
| **Historical Comparison** | Single `POST /analytics/compare` | Missing real DB date-range period comparison endpoint & tab | Add `POST /analytics/compare/periods` comparing real DB periods with sample counts |
| **Custom Report Builder** | Fixed complete PDF/CSV/JSON export | Missing selectable sections & custom title in PDF report | Add `POST /analytics/reports/custom` + interactive Report Builder UI |
| **Bundle Performance** | Only `Analytics` & `SkillGalaxyMap` lazy-loaded | Main `index` chunk `>1.4 MB` | Route-level `React.lazy` code splitting across heavy pages in `AppRoutes.jsx` |
| **Automated Tests** | 3 backend + 2 frontend Phase 13 tests | Insufficient coverage for advanced features & workflows | Add comprehensive Phase 13.1 backend, frontend, benchmark, and PDF verification tests |
