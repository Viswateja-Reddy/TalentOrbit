import { Loader2 } from 'lucide-react'

const VARIANTS = {
  primary:
    'bg-[var(--to-primary)] text-white hover:bg-[var(--to-primary-hover)] shadow-sm focus-visible:ring-[var(--to-primary)]',
  secondary:
    'bg-[var(--to-surface)] text-[var(--to-text)] border border-[var(--to-border)] hover:bg-[var(--to-surface-elevated)] focus-visible:ring-[var(--to-primary)]',
  ghost:
    'bg-transparent text-[var(--to-text-muted)] hover:text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)] focus-visible:ring-[var(--to-primary)]',
  danger:
    'bg-[var(--to-error)] text-white hover:opacity-90 shadow-sm focus-visible:ring-[var(--to-error)]',
}

const SIZES = {
  sm: 'min-h-9 px-3 text-sm rounded-lg',
  md: 'min-h-11 px-4 text-sm rounded-[10px]',
  lg: 'min-h-12 px-6 text-base rounded-xl',
}

export default function Button({
  children,
  type = 'button',
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  className = '',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 font-medium transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--to-bg)] disabled:cursor-not-allowed disabled:opacity-60 ${VARIANTS[variant]} ${SIZES[size]} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  )
}
