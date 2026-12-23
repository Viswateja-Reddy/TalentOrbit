import { useId, useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'

export default function PasswordInput({
  label,
  error,
  helperText,
  id,
  className = '',
  ...props
}) {
  const [visible, setVisible] = useState(false)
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
      <div className="relative">
        <input
          id={inputId}
          type={visible ? 'text' : 'password'}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? errorId : helperText ? helperId : undefined}
          className={`w-full min-h-11 rounded-[10px] border bg-[var(--to-surface)] pl-3.5 pr-11 text-sm text-[var(--to-text)] placeholder:text-[var(--to-text-muted)]/70 transition-colors focus:outline-none focus:ring-2 focus:ring-[var(--to-primary)]/30 focus:border-[var(--to-primary)] disabled:cursor-not-allowed disabled:opacity-60 ${
            error ? 'border-[var(--to-error)]' : 'border-[var(--to-border)]'
          } ${className}`}
          {...props}
        />
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? 'Hide password' : 'Show password'}
          className="absolute right-1 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-lg text-[var(--to-text-muted)] transition-colors hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--to-primary)]"
        >
          {visible ? (
            <EyeOff className="h-4 w-4" aria-hidden="true" />
          ) : (
            <Eye className="h-4 w-4" aria-hidden="true" />
          )}
        </button>
      </div>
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
