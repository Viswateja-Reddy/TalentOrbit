export const PASSWORD_MIN_LENGTH = 15
export const PASSWORD_MAX_UTF8_BYTES = 72

const utf8Encoder = new TextEncoder()

export function getUtf8ByteLength(value) {
  if (typeof value !== 'string') return 0
  return utf8Encoder.encode(value).length
}

export function getCodePointLength(value) {
  if (typeof value !== 'string') return 0
  return Array.from(value).length
}

export function validateEmail(email) {
  if (!email || !email.trim()) return 'Email address is required.'
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailPattern.test(email.trim())) return 'Enter a valid email address.'
  return ''
}

export function validateFullName(name) {
  if (!name || !name.trim()) return 'Full name is required.'
  if (name.trim().length > 200) return 'Full name must be 200 characters or fewer.'
  return ''
}

export function validatePasswordPolicy(password) {
  if (typeof password !== 'string' || password.length === 0 || password.trim().length === 0) {
    return 'Password must not be blank or whitespace-only.'
  }
  const chars = getCodePointLength(password)
  if (chars < PASSWORD_MIN_LENGTH) {
    return `Password must be at least ${PASSWORD_MIN_LENGTH} characters long.`
  }
  const bytes = getUtf8ByteLength(password)
  if (bytes > PASSWORD_MAX_UTF8_BYTES) {
    return `Password must not exceed ${PASSWORD_MAX_UTF8_BYTES} UTF-8 bytes (currently ${bytes} bytes).`
  }
  return ''
}

export function normalizeSkillName(name) {
  return String(name || '')
    .trim()
    .replace(/\s+/g, ' ')
    .toLowerCase()
}

export function validateSkillEntry(name, percent) {
  const cleaned = String(name || '').trim().replace(/\s+/g, ' ')
  if (!cleaned) return 'Skill name is required.'
  if (cleaned.length > 150) return 'Skill name must be 150 characters or fewer.'
  const numeric = Number(percent)
  if (Number.isNaN(numeric) || numeric < 0 || numeric > 100) {
    return 'Proficiency must be between 0% and 100%.'
  }
  return ''
}

export function percentToProficiency(percent) {
  const clamped = Math.max(0, Math.min(100, Number(percent)))
  return Number((clamped / 100).toFixed(4))
}

export function proficiencyToPercent(proficiency) {
  const num = Number(proficiency)
  if (Number.isNaN(num)) return 0
  return Math.round(Math.max(0, Math.min(1, num)) * 100)
}

export function getSafeRedirectPath(candidate, fallback = '/dashboard') {
  if (typeof candidate !== 'string' || !candidate.startsWith('/') || candidate.startsWith('//')) {
    return fallback
  }
  if (candidate.startsWith('/login') || candidate.startsWith('/register')) {
    return fallback
  }
  return candidate
}
