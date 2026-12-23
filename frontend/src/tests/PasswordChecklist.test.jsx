import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import PasswordChecklist from '../components/auth/PasswordChecklist.jsx'

describe('PasswordChecklist component', () => {
  it('shows unmet state initially and checks requirements live', () => {
    const { rerender } = render(
      <PasswordChecklist password="" confirmPassword="" showMatch />,
    )
    expect(screen.getByText(/At least 15 characters/i)).toBeInTheDocument()
    expect(screen.getByText(/Within the supported length limit/i)).toBeInTheDocument()
    expect(screen.getByText(/Passwords match/i)).toBeInTheDocument()

    rerender(
      <PasswordChecklist password={'é'.repeat(37)} confirmPassword="" showMatch />,
    )
    expect(screen.getByText(/72 bytes/i)).toBeInTheDocument()
  })
})
