import { useId } from 'react'

export default function Input({
  label,
  error,
  helperText,
  id,
  className = '',
  ...props
}) {
  const generatedId = useId()
  const inputId = id || generatedId
  const errorId = `${inputId}-error`
  const helperId = `${inputId}-helper`

  return (
    <div className="space-y-1.5">
      {label && (
        <label
          htmlFor={inputId}
          className="block text-sm font-medium text-[var(--to-text)]"
        >
          {label}
        </label>
      )}
      <input
        id={inputId}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? errorId : helperText ? helperId : undefined}
        className={`w-full min-h-11 rounded-[10px] border bg-[var(--to-surface)] px-3.5 text-sm text-[var(--to-text)] placeholder:text-[var(--to-text-muted)]/70 transition-colors focus:outline-none focus:ring-2 focus:ring-[var(--to-primary)]/30 focus:border-[var(--to-primary)] disabled:cursor-not-allowed disabled:opacity-60 ${
          error ? 'border-[var(--to-error)]' : 'border-[var(--to-border)]'
        } ${className}`}
        {...props}
      />
      {error ? (
        <p id={errorId} role="alert" className="text-xs font-medium text-[var(--to-error)]">
          {error}
        </p>
      ) : helperText ? (
        <p id={helperId} className="text-xs text-[var(--to-text-muted)]">
          {helperText}
        </p>
      ) : null}
    </div>
  )
}
