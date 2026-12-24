export default function DemonstratedGaugeCard({
  avgDemonstrated = null,
  avgEstimated = null,
  demonstratedCount = 0,
  onClick,
}) {
  const hasDemo = avgDemonstrated != null && !Number.isNaN(Number(avgDemonstrated))
  const demoVal = hasDemo ? Math.max(0, Math.min(100, Number(avgDemonstrated))) : null
  const hasEst = avgEstimated != null && !Number.isNaN(Number(avgEstimated))
  const estVal = hasEst ? Math.max(0, Math.min(100, Number(avgEstimated))) : null

  // Semicircle geometry: center (100, 88), radius 66
  const cx = 100
  const cy = 88
  const r = 66
  const arcLen = Math.PI * r
  const progressOffset = hasDemo ? arcLen * (1 - demoVal / 100) : arcLen

  // Secondary marker position for Career Twin estimate
  const markerAngle = hasEst ? Math.PI - (estVal / 100) * Math.PI : null
  const mx = hasEst ? cx + Math.cos(markerAngle) * (r + 1) : 0
  const my = hasEst ? cy - Math.sin(markerAngle) * (r + 1) : 0

  const ticks = [0, 25, 50, 75, 100]

  return (
    <section
      aria-label="Average Demonstrated Proficiency Gauge"
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      onClick={onClick}
      onKeyDown={(e) => {
        if (onClick && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault()
          onClick()
        }
      }}
      className={`flex flex-col justify-between rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 shadow-sm transition hover:border-indigo-400/50 ${onClick ? 'cursor-pointer' : ''}`}
    >
      <div className="flex items-start justify-between gap-2">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-300">
          Demonstrated Proficiency
        </p>
        <span className="text-[11px] text-[var(--to-text-muted)]">n={demonstratedCount}</span>
      </div>

      <div className="relative mx-auto w-full max-w-[205px]">
        <svg viewBox="0 0 200 104" className="w-full" role="img" aria-label={hasDemo ? `Average demonstrated proficiency ${demoVal}%` : 'Not yet evaluated'}>
          <defs>
            <linearGradient id="ct-gauge-grad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#6366f1" />
              <stop offset="50%" stopColor="#0d9488" />
              <stop offset="100%" stopColor="#10b981" />
            </linearGradient>
          </defs>
          {/* Background track */}
          <path
            d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
            fill="none"
            stroke="var(--to-border)"
            strokeWidth="12"
            strokeLinecap="round"
          />
          {/* Progress arc */}
          {hasDemo && (
            <path
              d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
              fill="none"
              stroke="url(#ct-gauge-grad)"
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={arcLen}
              strokeDashoffset={progressOffset}
              style={{ transition: 'stroke-dashoffset 600ms ease-out' }}
            />
          )}
          {/* Ticks */}
          {ticks.map((t) => {
            const ang = Math.PI - (t / 100) * Math.PI
            const x1 = cx + Math.cos(ang) * (r - 10)
            const y1 = cy - Math.sin(ang) * (r - 10)
            const x2 = cx + Math.cos(ang) * (r - 6)
            const y2 = cy - Math.sin(ang) * (r - 6)
            return <line key={t} x1={x1} y1={y1} x2={x2} y2={y2} stroke="var(--to-text-muted)" strokeOpacity="0.45" strokeWidth="1.2" />
          })}
          {/* Secondary estimate marker */}
          {hasEst && (
            <g>
              <circle cx={mx} cy={my} r="4.5" fill="#7c3aed" stroke="var(--to-surface)" strokeWidth="1.8" />
            </g>
          )}
          <text x={cx} y={cy - 20} textAnchor="middle" className="fill-[var(--to-text)] font-heading text-[22px] font-bold">
            {hasDemo ? `${demoVal}%` : '—'}
          </text>
          <text x={cx} y={cy - 3} textAnchor="middle" className="fill-[var(--to-text-muted)] text-[10px]">
            {hasDemo ? 'Demonstrated avg' : 'Not yet evaluated'}
          </text>
        </svg>
      </div>

      <div className="flex items-center justify-between border-t border-[var(--to-border)]/70 pt-2 text-[11px] text-[var(--to-text-muted)]">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-violet-600" aria-hidden="true" />
          Estimate: <strong className="text-[var(--to-text)]">{hasEst ? `${estVal}%` : '—'}</strong>
        </span>
        <span>0–100%</span>
      </div>
    </section>
  )
}
