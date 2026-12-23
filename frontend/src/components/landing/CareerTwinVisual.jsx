export default function CareerTwinVisual() {
  const inputs = [
    { label: 'Existing skills', y: 46, color: '#4F46E5' },
    { label: 'Learning milestones', y: 120, color: '#0D9488' },
    { label: 'Assessment results', y: 194, color: '#7C3AED' },
    { label: 'Interview feedback', y: 268, color: '#0D9488' },
  ]

  const outputs = [
    { label: 'Career readiness', y: 82, color: '#4F46E5' },
    { label: 'Personalized guidance', y: 158, color: '#0D9488' },
    { label: 'Learning strategies', y: 234, color: '#7C3AED' },
  ]

  return (
    <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 sm:p-6">
      <svg
        viewBox="0 0 600 314"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="h-auto w-full"
        role="img"
        aria-label="Conceptual Career Twin diagram connecting skills, milestones, assessments, and interviews into career readiness, guidance, and strategies"
      >
        {/* Connectors: inputs -> central hub */}
        {inputs.map((item) => (
          <path
            key={`in-line-${item.label}`}
            d={`M184 ${item.y} C232 ${item.y}, 230 157, 260 157`}
            stroke="var(--to-border)"
            strokeWidth="2"
          />
        ))}

        {/* Connectors: central hub -> outputs */}
        {outputs.map((item) => (
          <path
            key={`out-line-${item.label}`}
            d={`M340 157 C370 157, 368 ${item.y}, 416 ${item.y}`}
            stroke="var(--to-border)"
            strokeWidth="2"
          />
        ))}

        {/* Input nodes */}
        {inputs.map((item) => (
          <g key={`in-${item.label}`}>
            <rect
              x="12"
              y={item.y - 22}
              width="172"
              height="44"
              rx="12"
              fill="var(--to-surface)"
              stroke="var(--to-border)"
              strokeWidth="1.25"
            />
            <circle cx="32" cy={item.y} r="5" fill={item.color} />
            <text
              x="46"
              y={item.y + 4.5}
              fill="var(--to-text)"
              fontSize="12.5"
              fontWeight="600"
              fontFamily="Inter, sans-serif"
            >
              {item.label}
            </text>
          </g>
        ))}

        {/* Central Career Twin Hub */}
        <circle cx="300" cy="157" r="48" fill="var(--to-primary-soft)" />
        <circle cx="300" cy="157" r="40" fill="var(--to-surface)" stroke="var(--to-primary)" strokeWidth="2.5" />
        <text
          x="300"
          y="153"
          textAnchor="middle"
          fill="var(--to-text)"
          fontSize="13"
          fontWeight="700"
          fontFamily="Plus Jakarta Sans, sans-serif"
        >
          Career
        </text>
        <text
          x="300"
          y="170"
          textAnchor="middle"
          fill="var(--to-primary)"
          fontSize="13"
          fontWeight="700"
          fontFamily="Plus Jakarta Sans, sans-serif"
        >
          Twin
        </text>

        {/* Output nodes */}
        {outputs.map((item) => (
          <g key={`out-${item.label}`}>
            <rect
              x="416"
              y={item.y - 22}
              width="172"
              height="44"
              rx="12"
              fill="var(--to-surface)"
              stroke="var(--to-border)"
              strokeWidth="1.25"
            />
            <circle cx="436" cy={item.y} r="5" fill={item.color} />
            <text
              x="450"
              y={item.y + 4.5}
              fill="var(--to-text)"
              fontSize="12.5"
              fontWeight="600"
              fontFamily="Inter, sans-serif"
            >
              {item.label}
            </text>
          </g>
        ))}
      </svg>
      <p className="mt-2 text-center text-xs text-[var(--to-text-muted)]">
        Conceptual preview · Coming soon
      </p>
    </div>
  )
}
