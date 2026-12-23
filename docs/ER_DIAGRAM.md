# TalentOrbit — Entity Relationship Diagram

## Core Profile, Company, Role & Skill Relationships

```mermaid
erDiagram
    users ||--o{ user_skills : "has"
    skills ||--o{ user_skills : "tracked in"
    users ||--o{ resumes : "uploads"
    companies ||--o{ users : "targeted by"
    career_roles ||--o{ users : "targeted by"
    companies ||--o{ company_roles : "offers"
    career_roles ||--o{ company_roles : "offered at"
    career_roles ||--o{ role_skill_requirements : "requires"
    skills ||--o{ role_skill_requirements : "required by"
    users ||--o{ skill_gap_analyses : "generates"
    companies ||--o{ skill_gap_analyses : "optional context"
    career_roles ||--o{ skill_gap_analyses : "evaluated against"
```

## Roadmaps, Assessments & Interviews

```mermaid
erDiagram
    users ||--o{ roadmaps : "owns"
    companies ||--o{ roadmaps : "optional target"
    career_roles ||--o{ roadmaps : "optional target"
    roadmaps ||--o{ roadmap_topics : "contains"
    skills ||--o{ roadmap_topics : "optional skill"
    roadmap_topics ||--o| roadmap_progress : "tracks"
    users ||--o{ practice_tests : "takes"
    roadmaps ||--o{ practice_tests : "optional link"
    skills ||--o{ practice_tests : "optional focus"
    practice_tests ||--o{ practice_test_questions : "includes"
    users ||--o{ interviews : "completes"
    companies ||--o{ interviews : "optional target"
    career_roles ||--o{ interviews : "optional target"
    interviews ||--o{ interview_responses : "records"
    interview_responses ||--o{ interview_responses : "follow-up parent"
```

## Career Twin, Evidence, Readiness & Scenarios

```mermaid
erDiagram
    users ||--o| career_twins : "represented by"
    user_skills ||--o{ skill_evidence : "supported by"
    practice_tests ||--o{ skill_evidence : "optional source"
    interviews ||--o{ skill_evidence : "optional source"
    roadmap_topics ||--o{ skill_evidence : "optional source"
    resumes ||--o{ skill_evidence : "optional source"
    users ||--o{ readiness_history : "logs"
    companies ||--o{ readiness_history : "optional target"
    career_roles ||--o{ readiness_history : "optional target"
    users ||--o{ career_scenarios : "simulates"
    companies ||--o{ career_scenarios : "optional target"
    career_roles ||--o{ career_scenarios : "optional target"
```
