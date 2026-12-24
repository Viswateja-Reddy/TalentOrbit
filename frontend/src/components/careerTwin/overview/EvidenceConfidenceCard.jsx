import { getConfidenceBandInfo } from '../../../utils/skillVisualizationColors.js'

const TOTAL_SEGMENTS = 24

export default function EvidenceConfidenceCard({
  confidenceScore = 0,
  skillsNeedingRevision = 0,
  skillsImproving = 0,
  onClick,
}) {
  const numeric = Number.isFinite(Number(confidenceScore))
    ? Math.max(0, Math.min(100, Number(confidenceScore)))
    : 0
  const info = getConfidenceBandInfo(numeric)
  const exactFilled = (numeric / 100) * TOTAL_SEGMENTS

  return (
    <section
      aria-label="Evidence Confidence Meter"
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      onClick={onClick}
      onKeyDown={(e) => {
        if (onClick && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault()
          onClick()
        }
      }}
      className={`flex flex-col justify-between rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 shadow-sm transition hover:border-teal-400/50 ${onClick ? 'cursor-pointer' : ''}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-teal-600 dark:text-teal-400">
            Evidence Confidence
          </p>
          <p className="mt-0.5 font-heading text-2xl font-bold text-[var(--to-text)]">
            {numeric.toFixed(numeric % 1 === 0 ? 0 : 2)}%
          </p>
        </div>
        <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${info.bgClass}`}>
          {info.label}
        </span>
      </div>

      {/* 24-segment precision meter with partial fill */}
      <div
        className="my-4 grid gap-[3px]"
        style={{ gridTemplateColumns: `repeat(${TOTAL_SEGMENTS}, minmax(0, 1fr))` }}
        role="progressbar"
        aria-valuenow={Math.round(numeric)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Evidence confidence ${numeric}% (${info.label})`}
      >
        {Array.from({ length: TOTAL_SEGMENTS }).map((_, idx) => {
          const fillPct = Math.max(0, Math.min(1, exactFilled - idx))
          return (
            <div key={idx} className="h-5 overflow-hidden rounded-[3px] bg-[var(--to-surface-elevated)] ring-1 ring-[var(--to-border)]/60">
              {fillPct > 0 && (
                <div
                  className="h-full transition-all duration-500"
                  style={{
                    width: `${Math.round(fillPct * 100)}%`,
                    backgroundColor: info.color,
                  }}
                />
              )}
            </div>
          )
        })}
      </div>

      <div className="flex items-center justify-between border-t border-[var(--to-border)]/70 pt-2 text-[11px] text-[var(--to-text-muted)]">
        <span>Needs revision: <strong className="text-[var(--to-text)]">{skillsNeedingRevision}</strong></span>
        <span>Improving: <strong className="text-emerald-600 dark:text-emerald-400">{skillsImproving}</strong></span>
      </div>
    </section>
  )
}
