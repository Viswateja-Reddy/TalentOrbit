function isNonEmptyText(value) {
  return typeof value === 'string' && value.trim().length > 0
}

/**
 * Compute real profile completion across 10 fields.
 * - Zero experience (0) is treated as a valid entered value.
 * - Empty arrays and whitespace-only strings do not count as complete.
 * - Never returns NaN or undefined.
 */
export function calculateProfileCompletion(user, skills = []) {
  const safeUser = user || {}
  const safeSkills = Array.isArray(skills) ? skills : []

  const checks = [
    { id: 'full_name', label: 'Full name', done: isNonEmptyText(safeUser.full_name) },
    { id: 'email', label: 'Email address', done: isNonEmptyText(safeUser.email) },
    { id: 'college', label: 'College', done: isNonEmptyText(safeUser.college) },
    { id: 'degree', label: 'Degree', done: isNonEmptyText(safeUser.degree) },
    { id: 'branch', label: 'Branch / Major', done: isNonEmptyText(safeUser.branch) },
    {
      id: 'cgpa',
      label: 'CGPA',
      done: typeof safeUser.cgpa === 'number' && !Number.isNaN(safeUser.cgpa),
    },
    {
      id: 'graduation_year',
      label: 'Graduation year',
      done:
        typeof safeUser.graduation_year === 'number' &&
        !Number.isNaN(safeUser.graduation_year),
    },
    {
      id: 'experience_years',
      label: 'Experience',
      done:
        typeof safeUser.experience_years === 'number' &&
        !Number.isNaN(safeUser.experience_years),
    },
    {
      id: 'career_interests',
      label: 'Career interests',
      done:
        Array.isArray(safeUser.career_interests) &&
        safeUser.career_interests.some((item) => isNonEmptyText(item)),
    },
    { id: 'skills', label: 'At least one skill', done: safeSkills.length > 0 },
  ]

  const completed = checks.filter((c) => c.done).length
  const total = checks.length
  const percentage = total > 0 ? Math.round((completed / total) * 100) : 0

  return {
    percentage,
    completed,
    total,
    checks,
  }
}

export function hasEducationDetails(user) {
  if (!user) return false
  return Boolean(
    isNonEmptyText(user.college) ||
      isNonEmptyText(user.degree) ||
      isNonEmptyText(user.branch),
  )
}

export function getGreetingByLocalTime(date = new Date()) {
  const hour = date.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
}

export function getInitials(fullName) {
  if (!isNonEmptyText(fullName)) return 'TO'
  const parts = fullName.trim().split(/\s+/)
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase()
}

/**
 * Capitalize an ordinary all-lowercase first name while preserving
 * intentional mixed-case names (e.g., "McLaren", "DeVante").
 */
export function formatDisplayFirstName(fullName) {
  if (!isNonEmptyText(fullName)) return 'there'
  const first = fullName.trim().split(/\s+/)[0]
  if (first === first.toLowerCase()) {
    return first.charAt(0).toUpperCase() + first.slice(1)
  }
  return first
}
