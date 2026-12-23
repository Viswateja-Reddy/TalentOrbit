import { Loader2 } from 'lucide-react'

const SIZES = {
  sm: 'h-4 w-4',
  md: 'h-6 w-6',
  lg: 'h-8 w-8',
}

export default function Spinner({ size = 'md', label = 'Loading...' }) {
  return (
    <div role="status" className="inline-flex flex-col items-center gap-2 text-[var(--to-text-muted)]">
      <Loader2 className={`animate-spin text-[var(--to-primary)] ${SIZES[size]}`} aria-hidden="true" />
      {label && <span className="text-sm">{label}</span>}
    </div>
  )
}
