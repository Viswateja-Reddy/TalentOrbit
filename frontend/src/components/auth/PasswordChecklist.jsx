import { CheckCircle2, Circle } from 'lucide-react'
import {
  getCodePointLength,
  getUtf8ByteLength,
  PASSWORD_MAX_UTF8_BYTES,
  PASSWORD_MIN_LENGTH,
} from '../../utils/validation.js'

export default function PasswordChecklist({ password = '', confirmPassword = '', showMatch = false }) {
  const chars = getCodePointLength(password)
  const bytes = getUtf8ByteLength(password)
  const hasMinLength = chars >= PASSWORD_MIN_LENGTH && password.trim().length > 0
  const withinLimit = bytes <= PASSWORD_MAX_UTF8_BYTES
  const matches = Boolean(confirmPassword) && password === confirmPassword

  const items = [
    { id: 'min', label: 'At least 15 characters', met: hasMinLength },
    { id: 'limit', label: 'Within the supported length limit', met: password.length > 0 && withinLimit },
  ]
  if (showMatch) {
    items.push({ id: 'match', label: 'Passwords match', met: matches })
  }

  return (
    <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3.5 py-2.5">
      <ul className="space-y-1.5" aria-label="Password requirements">
        {items.map((item) => (
          <li
            key={item.id}
            className={`flex items-center gap-2 text-xs font-medium transition-colors ${
              item.met ? 'text-[var(--to-success)]' : 'text-[var(--to-text-muted)]'
            }`}
          >
            {item.met ? (
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            ) : (
              <Circle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            )}
            <span>{item.label}</span>
          </li>
        ))}
      </ul>
      {bytes > PASSWORD_MAX_UTF8_BYTES && (
        <p className="mt-2 text-xs text-[var(--to-error)]">
          Some characters take extra space. Please shorten your passphrase to fit within 72 bytes.
        </p>
      )}
    </div>
  )
}
