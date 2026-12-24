import { useState } from 'react'
import { computeHoneycombPoints } from '../../../utils/skillGalaxyLayout.js'
import { getHoneycombCellStyle } from '../../../utils/skillVisualizationColors.js'

const MAX_DIRECT_HEX = 24

export default function SkillHoneycombCard({
  skills = [],
  demonstratedCount = 0,
  totalCount = 0,
  coveragePct = 0,
  selfOnlyCount = 0,
  onSelectSkill,
  onViewAll,
}) {
  const [hovered, setHovered] = useState(null)

  const isGrouped = skills.length > MAX_DIRECT_HEX
  const visibleSkills = isGrouped ? skills.slice(0, MAX_DIRECT_HEX - 1) : skills
  const hiddenCount = Math.max(0, skills.length - visibleSkills.length)

  // Responsive honeycomb geometry
  const hexR = skills.length <= 5 ? 19 : skills.length <= 14 ? 14 : 11
  const dx = hexR * Math.sqrt(3) + 3
  const dy = hexR * 1.5 + 3
  const cols = skills.length <= 5 ? Math.max(1, skills.length) : skills.length <= 12 ? 6 : 8
  const totalSlots = visibleSkills.length + (hiddenCount > 0 ? 1 : 0)
  const rows = Math.max(1, Math.ceil(totalSlots / cols))
  const svgW = Math.max(160, cols * dx + dx * 0.7)
  const svgH = Math.max(54, rows * dy + hexR * 1.2)

  return (
    <section
      aria-label="Demonstrated Skill Matrix"
      className="relative flex flex-col justify-between rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 shadow-sm transition hover:border-teal-400/50"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-teal-600 dark:text-teal-400">
            Skill Coverage Matrix
          </p>
          <p className="mt-0.5 font-heading text-2xl font-bold text-[var(--to-text)]">
            {demonstratedCount} <span className="text-sm font-medium text-[var(--to-text-muted)]">/ {totalCount}</span>
          </p>
        </div>
        <span className="rounded-full bg-teal-500/10 px-2 py-0.5 text-[11px] font-semibold text-teal-700 dark:text-teal-300">
          {Number(coveragePct ?? 0).toFixed(1)}%
        </span>
      </div>

      {skills.length === 0 ? (
        <p className="my-4 rounded-xl border border-dashed border-[var(--to-border)] py-4 text-center text-xs text-[var(--to-text-muted)]">
          No recorded skills yet.
        </p>
      ) : (
        <div className="relative my-2 flex items-center justify-center">
          <svg
            viewBox={`0 0 ${svgW.toFixed(1)} ${svgH.toFixed(1)}`}
            className="max-h-24 w-full"
            role="img"
            aria-label={`Hexagonal skill matrix showing ${demonstratedCount} demonstrated out of ${totalCount} skills`}
          >
            {visibleSkills.map((sk, idx) => {
              const row = Math.floor(idx / cols)
              const col = idx % cols
              const offsetX = row % 2 === 1 ? dx / 2 : 0
              const cx = hexR + 4 + col * dx + offsetX
              const cy = hexR + 4 + row * dy
              const st = getHoneycombCellStyle(sk)
              return (
                <polygon
                  key={sk.skill_id}
                  points={computeHoneycombPoints(cx, cy, hexR)}
                  fill={st.fill}
                  stroke={st.stroke}
                  strokeWidth="1.4"
                  strokeDasharray={st.dash || undefined}
                  className="cursor-pointer transition-transform duration-150 hover:opacity-85 focus:outline-none"
                  role="button"
                  tabIndex={0}
                  aria-label={`${sk.canonical_name}: ${st.label}`}
                  onMouseEnter={() => setHovered(sk)}
                  onMouseLeave={() => setHovered(null)}
                  onFocus={() => setHovered(sk)}
                  onBlur={() => setHovered(null)}
                  onClick={() => onSelectSkill?.(sk.skill_id)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      onSelectSkill?.(sk.skill_id)
                    }
                  }}
                />
              )
            })}
            {hiddenCount > 0 && (() => {
              const idx = visibleSkills.length
              const row = Math.floor(idx / cols)
              const col = idx % cols
              const offsetX = row % 2 === 1 ? dx / 2 : 0
              const cx = hexR + 4 + col * dx + offsetX
              const cy = hexR + 4 + row * dy
              return (
                <g
                  role="button"
                  tabIndex={0}
                  aria-label={`View ${hiddenCount} more skills`}
                  onClick={() => onViewAll?.()}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      onViewAll?.()
                    }
                  }}
                  className="cursor-pointer"
                >
                  <polygon
                    points={computeHoneycombPoints(cx, cy, hexR)}
                    fill="rgba(79,70,229,0.16)"
                    stroke="#6366f1"
                    strokeWidth="1.4"
                  />
                  <text x={cx} y={cy + 3} textAnchor="middle" className="fill-indigo-700 text-[8px] font-bold dark:fill-indigo-200">
                    +{hiddenCount}
                  </text>
                </g>
              )
            })()}
          </svg>
        </div>
      )}

      <div className="flex items-center justify-between border-t border-[var(--to-border)]/70 pt-2 text-[11px] text-[var(--to-text-muted)]">
        <span className="truncate">
          {hovered
            ? `${hovered.canonical_name}: ${hovered.demonstrated_score != null ? `${hovered.demonstrated_score}%` : hovered.self_reported_score != null ? `${hovered.self_reported_score}% (self)` : 'Unverified'}`
            : `Self-only: ${selfOnlyCount}`}
        </span>
        {onViewAll && (
          <button type="button" onClick={onViewAll} className="shrink-0 font-semibold text-[var(--to-primary)] hover:underline">
            All
          </button>
        )}
      </div>
    </section>
  )
}
