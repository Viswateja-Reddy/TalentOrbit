import { useEffect } from 'react'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

const STYLES = {
  success: {
    container:
      'border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-500/30 dark:bg-emerald-950/80 dark:text-emerald-200',
    icon: CheckCircle2,
  },
  error: {
    container:
      'border-red-200 bg-red-50 text-red-900 dark:border-red-500/30 dark:bg-red-950/80 dark:text-red-200',
    icon: AlertCircle,
  },
  info: {
    container:
      'border-indigo-200 bg-indigo-50 text-indigo-900 dark:border-indigo-500/30 dark:bg-indigo-950/80 dark:text-indigo-200',
    icon: Info,
  },
}

export default function Toast({ message, type = 'success', onClose, duration = 4500 }) {
  useEffect(() => {
    if (!message || !duration) return undefined
    const timer = setTimeout(() => onClose?.(), duration)
    return () => clearTimeout(timer)
  }, [message, duration, onClose])

  if (!message) return null
  const config = STYLES[type] || STYLES.info
  const Icon = config.icon

  return (
    <div
      role="status"
      aria-live="polite"
      className={`fixed bottom-5 right-5 z-50 flex max-w-sm items-start gap-2.5 rounded-xl border px-4 py-3 text-sm font-medium shadow-lg ${config.container}`}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <span className="flex-1">{message}</span>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          aria-label="Dismiss notification"
          className="rounded p-0.5 opacity-70 hover:opacity-100"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      )}
    </div>
  )
}
