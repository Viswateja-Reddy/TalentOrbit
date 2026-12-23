import { describe, expect, it } from 'vitest'
import {
  calculateProfileCompletion,
  formatDisplayFirstName,
  getInitials,
} from '../utils/profileCompletion.js'
import {
  getSafeRedirectPath,
  normalizeSkillName,
  percentToProficiency,
  proficiencyToPercent,
  validatePasswordPolicy,
} from '../utils/validation.js'

describe('validation and profileCompletion utilities', () => {
  it('enforces 15-char min and 72 UTF-8 byte max password policy', () => {
    expect(validatePasswordPolicy('')).toMatch(/blank/i)
    expect(validatePasswordPolicy('short')).toMatch(/15 characters/i)
    expect(validatePasswordPolicy('a'.repeat(73))).toMatch(/72 UTF-8 bytes/i)
    expect(validatePasswordPolicy('é'.repeat(37))).toMatch(/72 UTF-8 bytes/i)
    expect(validatePasswordPolicy('Correct Horse Battery Staple 2026')).toBe('')
  })

  it('converts skill percentages to and from 0..1 safely', () => {
    expect(percentToProficiency(80)).toBe(0.8)
    expect(percentToProficiency(0)).toBe(0)
    expect(percentToProficiency(100)).toBe(1)
    expect(proficiencyToPercent(0.7)).toBe(70)
    expect(normalizeSkillName('  Python   3 ')).toBe('python 3')
  })

  it('prevents unsafe external redirect URLs', () => {
    expect(getSafeRedirectPath('https://evil.example.com')).toBe('/dashboard')
    expect(getSafeRedirectPath('//evil.example.com')).toBe('/dashboard')
    expect(getSafeRedirectPath('/login')).toBe('/dashboard')
    expect(getSafeRedirectPath('/profile')).toBe('/profile')
  })

  it('computes profile completion accurately including zero experience', () => {
    const empty = calculateProfileCompletion(
      { full_name: 'Asha', email: 'a@example.com', experience_years: null, career_interests: [] },
      [],
    )
    expect(empty.percentage).toBe(20)
    expect(empty.completed).toBe(2)

    const withZeroExp = calculateProfileCompletion(
      {
        full_name: 'Asha',
        email: 'a@example.com',
        college: 'NIT',
        degree: 'B.Tech',
        branch: 'CSE',
        cgpa: 8.5,
        graduation_year: 2027,
        experience_years: 0,
        career_interests: ['AI'],
      },
      [{ id: '1', name: 'Python', proficiency_level: 0.8 }],
    )
    expect(withZeroExp.percentage).toBe(100)
    expect(getInitials('Asha Verma')).toBe('AV')
    expect(formatDisplayFirstName('abhinav kumar')).toBe('Abhinav')
    expect(formatDisplayFirstName('McLaren')).toBe('McLaren')
  })
})
