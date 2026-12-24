import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance.js'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import PracticeTests from '../pages/PracticeTests.jsx'
import CreateAssessment from '../pages/CreateAssessment.jsx'
import AssessmentAnalytics from '../pages/AssessmentAnalytics.jsx'

vi.mock('../services/assessmentService.js', () => ({
  getAssessmentOverview: vi.fn().mockResolvedValue({
    completed_count: 0,
    average_score: null,
    best_score: null,
    questions_answered: 0,
    in_progress: [],
    recent_results: [],
  }),
  getAssessmentRecommendations: vi.fn().mockResolvedValue({ recommendations: [] }),
  getAssessmentAnalytics: vi.fn().mockResolvedValue({ has_data: false }),
  getAssessmentOptions: vi.fn().mockResolvedValue({
    skills: ['Python', 'SQL'],
    topics: [],
    roles: [{ id: 'r1', title: 'Backend Developer' }],
    companies: [],
    modes: [{ id: 'skill', label: 'Skill Practice' }],
  }),
  getAssessmentAvailability: vi.fn().mockResolvedValue({
    total_matching: 60,
    available_easy: 20,
    available_medium: 20,
    available_hard: 20,
    available_unseen: 60,
    max_supported_count: 60,
    insufficient_inventory: false,
  }),
  previewAssessment: vi.fn().mockResolvedValue({
    title: 'Python Practice Test',
    requested_question_count: 10,
    available_question_count: 60,
    planned_question_count: 10,
    insufficient_inventory: false,
    instructions: ['Correct answers earn +1 mark.'],
  }),
  generateAssessment: vi.fn(),
  startAssessment: vi.fn(),
}))

function renderWithProviders(ui, initialEntry = '/practice-tests') {
  const authValue = {
    user: { id: 'u1', full_name: 'Test User', email: 'test@example.com', is_active: true },
    skills: [],
    isAuthenticated: true,
    isInitializing: false,
    logout: vi.fn(),
    refreshProfileAndSkills: vi.fn(),
  }
  return render(
    <ThemeProvider>
      <AuthContext.Provider value={authValue}>
        <MemoryRouter initialEntries={[initialEntry]}>
          {ui}
        </MemoryRouter>
      </AuthContext.Provider>
    </ThemeProvider>
  )
}

describe('Practice Tests frontend workspace (Phase 9.1)', () => {
  it('renders Practice Tests home empty state cleanly', async () => {
    renderWithProviders(<PracticeTests />, '/practice-tests')
    await waitFor(() => {
      expect(screen.getByText('No completed assessments yet')).toBeInTheDocument()
    })
    expect(screen.getByText('Create practice test')).toBeInTheDocument()
    expect(screen.getByText('Practice a skill')).toBeInTheDocument()
  })

  it('shows live matching question inventory on CreateAssessment when selecting a skill', async () => {
    const user = userEvent.setup()
    renderWithProviders(<CreateAssessment />, '/practice-tests/create')
    const pyBtn = await screen.findByRole('button', { name: 'Python' })
    await user.click(pyBtn)
    await waitFor(() => {
      expect(screen.getByText(/60 matching question\(s\) available/i)).toBeInTheDocument()
    })
  })

  it('gates Start assessment behind explicit AI consent when AI generation is toggled', async () => {
    const user = userEvent.setup()
    renderWithProviders(<CreateAssessment />, '/practice-tests/create')
    const aiToggle = await screen.findByLabelText(/Optional AI-generated questions/i)
    await user.click(aiToggle)
    expect(screen.getByRole('button', { name: /Start assessment/i })).toBeDisabled()
  })

  it('renders Analytics empty state cleanly', async () => {
    renderWithProviders(<AssessmentAnalytics />, '/practice-tests/analytics')
    await waitFor(() => {
      expect(screen.getByText('No analytics data yet')).toBeInTheDocument()
    })
  })
})
