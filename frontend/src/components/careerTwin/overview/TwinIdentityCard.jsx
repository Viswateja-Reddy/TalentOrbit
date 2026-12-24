import { Link } from 'react-router-dom'
import { Briefcase, Clock, User } from 'lucide-react'
import { ROUTES } from '../../../constants/routes.js'
import { getInitials } from '../../../utils/skillVisualizationColors.js'

function DigitalTwinAvatar({ initials }) {
  return (
    <div className="relative flex h-20 w-20 shrink-0 items-center justify-center" aria-hidden="true">
      <svg viewBox="0 0 96 96" className="h-20 w-20">
        <defs>
          <linearGradient id="ct-twin-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#6366f1" />
            <stop offset="55%" stopColor="#7c3aed" />
            <stop offset="100%" stopColor="#0d9488" />
          </linearGradient>
          <radialGradient id="ct-twin-glow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#6366f1" stopOpacity="0.28" />
            <stop offset="100%" stopColor="#0d9488" stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx="48" cy="48" r="46" fill="url(#ct-twin-glow)" />
        <ellipse
          cx="48"
          cy="48"
          rx="42"
          ry="18"
          fill="none"
          stroke="url(#ct-twin-grad)"
          strokeWidth="1"
          strokeOpacity="0.55"
          transform="rotate(-24 48 48)"
        />
        <ellipse
          cx="48"
          cy="48"
          rx="42"
          ry="18"
          fill="none"
          stroke="#0d9488"
          strokeWidth="0.9"
          strokeOpacity="0.4"
          transform="rotate(28 48 48)"
        />
        {/* Abstract geometric wireframe head/bust polygon mesh */}
        <polygon
          points="48,14 66,26 68,48 56,64 48,70 40,64 28,48 30,26"
          fill="url(#ct-twin-grad)"
          fillOpacity="0.2"
          stroke="url(#ct-twin-grad)"
          strokeWidth="1.4"
        />
        <line x1="48" y1="14" x2="48" y2="70" stroke="url(#ct-twin-grad)" strokeWidth="0.7" strokeOpacity="0.45" />
        <line x1="30" y1="26" x2="66" y2="26" stroke="url(#ct-twin-grad)" strokeWidth="0.7" strokeOpacity="0.4" />
        <line x1="28" y1="48" x2="68" y2="48" stroke="url(#ct-twin-grad)" strokeWidth="0.7" strokeOpacity="0.4" />
        <line x1="30" y1="26" x2="48" y2="48" stroke="url(#ct-twin-grad)" strokeWidth="0.7" strokeOpacity="0.35" />
        <line x1="66" y1="26" x2="48" y2="48" stroke="url(#ct-twin-grad)" strokeWidth="0.7" strokeOpacity="0.35" />
        <circle cx="48" cy="14" r="2.2" fill="#818cf8" />
        <circle cx="66" cy="26" r="2" fill="#a78bfa" />
        <circle cx="30" cy="26" r="2" fill="#6366f1" />
        <circle cx="68" cy="48" r="2" fill="#2dd4bf" />
        <circle cx="28" cy="48" r="2" fill="#0d9488" />
        <circle cx="48" cy="70" r="2" fill="#14b8a6" />
        <circle cx="48" cy="44" r="14" fill="url(#ct-twin-grad)" />
        <text x="48" y="49" textAnchor="middle" className="fill-white text-[13px] font-bold tracking-wide">
          {initials}
        </text>
      </svg>
    </div>
  )
}

export default function TwinIdentityCard({ learner, lastSyncedAt }) {
  const fullName = learner?.full_name || 'Learner'
  const targetRole = learner?.target_role
  const initials = getInitials(fullName)
  const syncLabel = lastSyncedAt
    ? new Date(lastSyncedAt).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
    : 'Not synced yet'

  return (
    <section
      aria-label="Digital Learner and Target Role"
      className="group relative flex flex-col justify-between overflow-hidden rounded-2xl border border-[var(--to-border)] bg-gradient-to-br from-indigo-50/70 via-[var(--to-surface)] to-teal-50/50 p-4 shadow-sm transition hover:border-indigo-400/50 dark:from-[#121c33] dark:via-[#101827] dark:to-[#0f2229]"
    >
      <div className="flex items-start gap-3">
        <DigitalTwinAvatar initials={initials} />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-300">
            Digital Twin Identity
          </p>
          <Link
            to={ROUTES.PROFILE}
            title={fullName}
            className="mt-0.5 block truncate font-heading text-base font-bold text-[var(--to-text)] hover:text-[var(--to-primary)]"
          >
            {fullName}
          </Link>
          <Link
            to={ROUTES.PROFILE}
            className="mt-1.5 inline-flex max-w-full items-center gap-1.5 rounded-lg bg-[var(--to-surface)]/80 px-2 py-1 text-[11px] font-medium text-[var(--to-text-secondary)] ring-1 ring-[var(--to-border)] transition hover:text-[var(--to-primary)]"
          >
            <Briefcase className="h-3 w-3 shrink-0 text-teal-600 dark:text-teal-400" aria-hidden="true" />
            <span className="truncate">{targetRole || 'Set target role'}</span>
          </Link>
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between border-t border-[var(--to-border)]/70 pt-2.5 text-[11px] text-[var(--to-text-muted)]">
        <span className="inline-flex min-w-0 items-center gap-1 truncate">
          <Clock className="h-3 w-3 shrink-0" aria-hidden="true" />
          <span className="truncate">Synced: {syncLabel}</span>
        </span>
        <Link
          to={ROUTES.PROFILE}
          className="inline-flex shrink-0 items-center gap-1 font-semibold text-[var(--to-primary)] hover:underline"
        >
          <User className="h-3 w-3" aria-hidden="true" />
          Profile
        </Link>
      </div>
    </section>
  )
}
