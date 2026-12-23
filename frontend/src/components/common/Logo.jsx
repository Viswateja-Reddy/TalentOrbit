export default function Logo({ compact = false, className = '' }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg
        width="34"
        height="34"
        viewBox="0 0 36 36"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="h-8 w-8 shrink-0"
      >
        <defs>
          <linearGradient id="talentorbit-logo-grad" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#4F46E5" />
            <stop offset="100%" stopColor="#0D9488" />
          </linearGradient>
        </defs>
        <rect width="36" height="36" rx="10" fill="url(#talentorbit-logo-grad)" />
        <ellipse
          cx="18"
          cy="18"
          rx="11.5"
          ry="5.5"
          transform="rotate(-32 18 18)"
          stroke="#FFFFFF"
          strokeWidth="2"
          strokeOpacity="0.92"
        />
        <circle cx="18" cy="18" r="3.4" fill="#FFFFFF" />
        <circle cx="27.2" cy="12.2" r="2.1" fill="#5EEAD4" />
      </svg>
      {!compact && (
        <span className="font-heading text-lg font-bold tracking-tight text-[var(--to-text)]">
          Talent<span className="text-[var(--to-primary)]">Orbit</span>
        </span>
      )}
    </span>
  )
}
