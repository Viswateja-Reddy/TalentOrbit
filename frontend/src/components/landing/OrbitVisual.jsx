import { useState } from 'react'
import { Pause, Play } from 'lucide-react'

const NODES = [
  { id: 'python', label: 'Python', cx: 230, cy: 52, color: '#4F46E5', note: 'Core skill node' },
  { id: 'sql', label: 'SQL', cx: 382, cy: 170, color: '#0D9488', note: 'Data skill node' },
  { id: 'ml', label: 'Machine Learning', cx: 326, cy: 368, color: '#7C3AED', note: 'Growth track node' },
  { id: 'react', label: 'React', cx: 74, cy: 294, color: '#0D9488', note: 'Frontend skill node' },
  { id: 'goal', label: 'Target Role', cx: 92, cy: 112, color: '#4F46E5', note: 'Career goal marker' },
]

export default function OrbitVisual({ compact = false }) {
  const [paused, setPaused] = useState(false)
  const [activeId, setActiveId] = useState(null)

  return (
    <div
      className={`relative mx-auto flex w-full flex-col items-center ${
        compact ? 'max-w-[380px]' : 'max-w-[500px]'
      }`}
    >
      <div className="relative aspect-square w-full">
        <svg
          viewBox="0 0 460 460"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="h-full w-full"
          role="img"
          aria-label="Career Orbit illustration showing a learner surrounded by illustrative skills and a target career goal"
        >
          <defs>
            <radialGradient id="to-orbit-glow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#4F46E5" stopOpacity="0.18" />
              <stop offset="55%" stopColor="#7C3AED" stopOpacity="0.06" />
              <stop offset="100%" stopColor="#0D9488" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="to-orbit-stroke" x1="60" y1="60" x2="400" y2="400" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#4F46E5" stopOpacity="0.55" />
              <stop offset="50%" stopColor="#7C3AED" stopOpacity="0.3" />
              <stop offset="100%" stopColor="#0D9488" stopOpacity="0.55" />
            </linearGradient>
          </defs>

          {/* Soft ambient halo */}
          <circle cx="230" cy="230" r="210" fill="url(#to-orbit-glow)" />

          {/* Structural orbital paths */}
          <circle cx="230" cy="230" r="178" stroke="url(#to-orbit-stroke)" strokeWidth="1.5" strokeDasharray="5 7" />
          <circle cx="230" cy="230" r="126" stroke="var(--to-border)" strokeWidth="1.5" />
          <circle cx="230" cy="230" r="76" stroke="var(--to-border)" strokeWidth="1.25" strokeOpacity="0.85" />

          {/* Subtle connector lines from central learner to skill nodes */}
          {NODES.map((node) => (
            <line
              key={`line-${node.id}`}
              x1="230"
              y1="230"
              x2={node.cx}
              y2={node.cy}
              stroke={activeId === node.id ? node.color : 'var(--to-border)'}
              strokeWidth={activeId === node.id ? '2' : '1'}
              strokeOpacity={activeId === node.id ? '0.9' : '0.6'}
              strokeDasharray="3 5"
              style={{ transition: 'stroke 160ms ease, stroke-width 160ms ease' }}
            />
          ))}

          {/* Moving orbital markers (purely geometric, text never rotates) */}
          <g
            className={`animate-orbit-slow ${paused ? 'orbit-paused' : ''}`}
            style={{ transformOrigin: '230px 230px' }}
          >
            <circle cx="230" cy="104" r="5" fill="#4F46E5" />
            <circle cx="338" cy="296" r="4" fill="#0D9488" />
          </g>
          <g
            className={`animate-orbit-slower-reverse ${paused ? 'orbit-paused' : ''}`}
            style={{ transformOrigin: '230px 230px' }}
          >
            <circle cx="408" cy="230" r="4.5" fill="#7C3AED" />
            <circle cx="88" cy="340" r="3.5" fill="#4F46E5" />
          </g>

          {/* Central Learner Emblem */}
          <circle cx="230" cy="230" r="48" fill="var(--to-surface)" stroke="var(--to-primary)" strokeWidth="2.5" />
          <circle cx="230" cy="230" r="39" fill="var(--to-primary-soft)" />
          <circle cx="230" cy="220" r="10.5" fill="var(--to-primary)" />
          <path
            d="M210 250c0-10.5 9-16.5 20-16.5s20 6 20 16.5"
            stroke="var(--to-primary)"
            strokeWidth="3.2"
            strokeLinecap="round"
          />

          {/* Interactive stable skill & goal nodes */}
          {NODES.map((node) => {
            const isActive = activeId === node.id
            const pillWidth = node.label.length * 7.2 + 30
            const pillX = node.cx - pillWidth / 2
            const pillY = node.cy - 16
            return (
              <g
                key={node.id}
                tabIndex={0}
                role="button"
                aria-label={`${node.label}: ${node.note}`}
                onMouseEnter={() => setActiveId(node.id)}
                onMouseLeave={() => setActiveId(null)}
                onFocus={() => setActiveId(node.id)}
                onBlur={() => setActiveId(null)}
                className="cursor-pointer focus:outline-none"
              >
                <rect
                  x={pillX}
                  y={pillY}
                  width={pillWidth}
                  height="32"
                  rx="16"
                  fill="var(--to-surface)"
                  stroke={isActive ? node.color : 'var(--to-border)'}
                  strokeWidth={isActive ? '2' : '1.25'}
                  style={{ transition: 'stroke 150ms ease' }}
                />
                <circle cx={pillX + 14} cy={node.cy} r="4.5" fill={node.color} />
                <text
                  x={pillX + 24}
                  y={node.cy + 4}
                  fill="var(--to-text)"
                  fontSize="12"
                  fontWeight="600"
                  fontFamily="Inter, sans-serif"
                >
                  {node.label}
                </text>
              </g>
            )
          })}
        </svg>

        {!compact && (
          <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between gap-2">
            <span className="rounded-full border border-[var(--to-border)] bg-[var(--to-surface)]/95 px-2.5 py-1 text-xs font-medium text-[var(--to-text-muted)] backdrop-blur-sm">
              Illustrative example
            </span>
            <button
              type="button"
              onClick={() => setPaused((p) => !p)}
              aria-label={paused ? 'Resume orbit animation' : 'Pause orbit animation'}
              className="inline-flex h-8 items-center gap-1.5 rounded-full border border-[var(--to-border)] bg-[var(--to-surface)]/95 px-2.5 text-xs font-medium text-[var(--to-text-muted)] transition-colors hover:text-[var(--to-text)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--to-primary)]"
            >
              {paused ? <Play className="h-3 w-3" aria-hidden="true" /> : <Pause className="h-3 w-3" aria-hidden="true" />}
              {paused ? 'Play' : 'Pause'}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
