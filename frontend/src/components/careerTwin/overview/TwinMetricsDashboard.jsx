import TwinIdentityCard from './TwinIdentityCard.jsx'
import SkillHoneycombCard from './SkillHoneycombCard.jsx'
import DemonstratedGaugeCard from './DemonstratedGaugeCard.jsx'
import EvidenceConfidenceCard from './EvidenceConfidenceCard.jsx'

export default function TwinMetricsDashboard({
  overview,
  skills = [],
  onSelectSkill,
  onOpenSkillsTab,
  onOpenEvidenceTab,
}) {
  const m = overview?.metrics || {}
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <TwinIdentityCard learner={overview?.learner} lastSyncedAt={overview?.last_synced_at} />
      <SkillHoneycombCard
        skills={skills}
        demonstratedCount={m.demonstrated_skills ?? 0}
        totalCount={m.total_skills ?? 0}
        coveragePct={m.evidence_coverage_pct ?? 0}
        selfOnlyCount={m.self_reported_only_skills ?? 0}
        onSelectSkill={onSelectSkill}
        onViewAll={onOpenSkillsTab}
      />
      <DemonstratedGaugeCard
        avgDemonstrated={m.avg_demonstrated_score ?? null}
        avgEstimated={m.avg_estimated_score ?? null}
        demonstratedCount={m.demonstrated_skills ?? 0}
        onClick={onOpenSkillsTab}
      />
      <EvidenceConfidenceCard
        confidenceScore={m.avg_confidence_score ?? 0}
        skillsNeedingRevision={m.skills_needing_revision ?? 0}
        skillsImproving={m.skills_improving ?? 0}
        onClick={onOpenEvidenceTab}
      />
    </div>
  )
}
