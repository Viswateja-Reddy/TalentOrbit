# Multi-Agent Architecture

```mermaid
flowchart LR
    Req[POST /skill-gap/analyze] --> Orch[SkillGapOrchestrator]
    Orch --> PA[ProfileAgent]
    Orch --> WA[WebAgent]
    PA --> SA[SkillAgent]
    WA --> SA
    PA --> EC[EligibilityEvaluator]
    WA --> EC
    SA --> RA[RecommendationAgent]
    RA -->|Groq or Fallback| Persist[(SkillGapAnalysis Snapshot)]
```

- `ProfileAgent` and `WebAgent` execute concurrently with no shared mutable SQLAlchemy session.
- `SkillAgent` and `EligibilityEvaluator` are **100% deterministic** — the LLM never overrides scores, weights, or eligibility criteria.
- Failures in optional external agents (`WebAgent`, `RecommendationAgent`) degrade gracefully into `partial` completed snapshots.
