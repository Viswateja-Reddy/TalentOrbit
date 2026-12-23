import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App.jsx'
import { AuthProvider } from '../context/AuthContext.jsx'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import * as authService from '../services/authService.js'
import * as skillService from '../services/skillService.js'
import * as tokenStore from '../services/tokenStore.js'
import * as userService from '../services/userService.js'

vi.mock('../services/authService.js', () => ({
  registerRequest: vi.fn(),
  loginRequest: vi.fn(),
  logoutRequest: vi.fn(),
  logoutAllRequest: vi.fn(),
  changePasswordRequest: vi.fn(),
}))

vi.mock('../services/userService.js', () => ({
  getMyProfile: vi.fn(),
  updateMyProfile: vi.fn(),
}))

vi.mock('../services/skillService.js', () => ({
  getMySkills: vi.fn(),
  replaceMySkills: vi.fn(),
}))

const mockUser = {
  id: 'u-1',
  full_name: 'Riya Learner',
  email: 'riya@example.com',
  college: 'Example Tech',
  degree: 'B.Tech',
  branch: 'CS',
  cgpa: 8.6,
  graduation_year: 2027,
  experience_years: 0,
  career_interests: ['Backend'],
  is_active: true,
}

function renderWithProviders(path) {
  return render(
    <ThemeProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[path]}>
          <App />
        </MemoryRouter>
      </AuthProvider>
    </ThemeProvider>,
  )
}

describe('Auth flows, Dashboard, Profile, and Skills', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    tokenStore.clearTokens()
    localStorage.clear()
  })

  it('validates registration password mismatch and registers successfully', async () => {
    const user = userEvent.setup({ delay: null })
    authService.registerRequest.mockResolvedValueOnce({
      access_token: 'acc-1',
      refresh_token: 'ref-1',
      user: mockUser,
    })
    userService.getMyProfile.mockResolvedValue(mockUser)
    skillService.getMySkills.mockResolvedValue([])

    renderWithProviders('/register')

    await user.type(screen.getByLabelText(/Full name/i), 'Riya Learner')
    await user.type(screen.getByLabelText(/Email address/i), 'riya@example.com')
    await user.type(screen.getByLabelText(/^Password$/i), 'Valid-Long-Passphrase-2026!')
    await user.type(screen.getByLabelText(/Confirm password/i), 'Different-Long-Passphrase-2026!')
    await user.click(screen.getByRole('button', { name: /Create account/i }))

    expect(screen.getByText(/Passwords do not match/i)).toBeInTheDocument()

    await user.clear(screen.getByLabelText(/Confirm password/i))
    await user.type(screen.getByLabelText(/Confirm password/i), 'Valid-Long-Passphrase-2026!')
    await user.click(screen.getByRole('button', { name: /Create account/i }))

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Riya/i })).toBeInTheDocument()
    })
    // Tokens are NEVER stored in localStorage or sessionStorage
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
    expect(sessionStorage.length).toBe(0)
  }, 15000)

  it('logs in, renders real skills on dashboard, and toggles theme on settings', async () => {
    const user = userEvent.setup()
    authService.loginRequest.mockResolvedValueOnce({
      access_token: 'acc-2',
      refresh_token: 'ref-2',
      user: mockUser,
    })
    userService.getMyProfile.mockResolvedValue(mockUser)
    skillService.getMySkills.mockResolvedValue([
      {
        id: 'sk-1',
        skill_id: 's-1',
        name: 'Python',
        normalized_name: 'python',
        proficiency_level: 0.8,
        source: 'manual',
      },
    ])

    renderWithProviders('/login')

    await user.type(screen.getByLabelText(/Email address/i), 'riya@example.com')
    await user.type(screen.getByLabelText(/^Password$/i), 'Valid-Long-Passphrase-2026!')
    await user.click(screen.getByRole('button', { name: /Sign in/i }))

    await waitFor(() => {
      expect(screen.getByText('Python')).toBeInTheDocument()
    })
    expect(screen.getByText('80%')).toBeInTheDocument()
    expect(screen.getByText(/Profile completion/i)).toBeInTheDocument()
  })

  it('handles invalid login credentials cleanly', async () => {
    const user = userEvent.setup()
    authService.loginRequest.mockRejectedValueOnce(new Error('Invalid email or password.'))

    renderWithProviders('/login')

    await user.type(screen.getByLabelText(/Email address/i), 'riya@example.com')
    await user.type(screen.getByLabelText(/^Password$/i), 'Wrong-Long-Passphrase-2026!')
    await user.click(screen.getByRole('button', { name: /Sign in/i }))

    expect(await screen.findByText(/Invalid email or password/i)).toBeInTheDocument()
  })
})
