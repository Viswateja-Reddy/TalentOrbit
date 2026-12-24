import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance.js'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import CareerReadiness from '../pages/CareerReadiness.jsx'

vi.mock('../services/readinessService.js', () => ({
  getReadinessOptions: vi.fn().mockResolvedValue({
    roles: [
      { id: 'r1', title: 'Backend Developer' },
      { id: 'r2', title: 'AI Engineer' },
    ],
    companies: [{ id: 'c1', name: 'Acme Cloud' }],
    default_role_id: 'r1',
  }),
  getScenarioOptions: vi.fn().mockResolvedValue({
    strategies: [
      {
        id: 'balanced',
        name: 'Balanced Preparation',
        description: 'Even mix',
        allocation: { foundations: 25, practice: 25, projects: 15, assessments: 15, interviews: 10, revision: 10 },
      },
    ],
  }),
  getReadinessOverview: vi.fn().mockResolvedValue({
    role_id: 'r1',
    role_title: 'Backend Developer',
    readiness_score: 75.0,
    preparation_progress: 60.0,
    confidence_score: 72.0,
    confidence_band: 'moderate',
    readiness_band: 'well_prepared',
    evidence_coverage_pct: 80.0,
    components: [
      {
        component: 'skills',
        score: 75.0,
        configured_weight: 0.45,
        effective_weight: 0.45,
        weighted_contribution: 33.75,
        eligible: true,
        evidence_count: 3,
        explanation: 'Role-required demonstrated skills.',
      },
    ],
    skill_readiness: { missing_skills: ['Docker'], skill_details: [] },
    requirements: [
      { skill_id: 's1', skill_name: 'Python', current_proficiency: 70, target_proficiency: 80 },
    ],
    disclaimer: 'Heuristic preparation indicator.',
  }),
  getCareerPaths: vi.fn().mockResolvedValue({
    career_paths: [
      {
        role_id: 'r1',
        role_title: 'Backend Developer',
        readiness_score: 75,
        coverage_pct: 80,
        skills_meeting_target: 2,
        total_required_skills: 3,
        missing_skills: ['Docker'],
        estimated_remaining_hours: 12,
      },
    ],
  }),
  getReadinessHistory: vi.fn().mockResolvedValue({ history: [] }),
  listScenarios: vi.fn().mockResolvedValue({ scenarios: [] }),
  previewScenario: vi.fn().mockResolvedValue({
    mode: 'simulation_only',
    baseline_readiness: 75,
    strategy_projection: { projected_score: 82, conservative_score: 79, optimistic_score: 85, feasibility: 'high' },
    capacity: { usable_hours: 76.5 },
    skill_impacts: [],
  }),
  compareStrategies: vi.fn().mockResolvedValue({ capacity: { usable_hours: 76.5 }, strategies: [] }),
  calculateReadiness: vi.fn(),
  saveScenario: vi.fn(),
  duplicateScenario: vi.fn(),
  deleteScenario: vi.fn(),
  analyzeCareerTransition: vi.fn(),
}))

function renderReadiness() {
  const authValue = {
    user: { id: 'u1', full_name: 'Asha', email: 'asha@example.com', is_active: true },
    skills: [],
    isAuthenticated: true,
    isInitializing: false,
    logout: vi.fn(),
    refreshProfileAndSkills: vi.fn(),
  }
  return render(
    <ThemeProvider>
      <AuthContext.Provider value={authValue}>
        <MemoryRouter initialEntries={['/career-readiness']}>
          <CareerReadiness />
        </MemoryRouter>
      </AuthContext.Provider>
    </ThemeProvider>
  )
}

describe('Phase 12 Career Readiness & Scenario Simulator', () => {
  it('renders Readiness Overview with 7 tabs and multi-ring gauge', async () => {
    renderReadiness()
    await waitFor(() => {
      expect(screen.getByText('75%')).toBeInTheDocument()
    })
    expect(screen.getByRole('tab', { name: 'Overview' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Breakdown' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Career Paths' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'What-If Simulator' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Strategies' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'History & Saved' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Insights & Report' })).toBeInTheDocument()
  })

  it('switches to What-If Simulator and displays strict simulation-mode banner', async () => {
    const user = userEvent.setup()
    renderReadiness()
    await screen.findByText('75%')

    await user.click(screen.getByRole('tab', { name: 'What-If Simulator' }))
    expect(await screen.findByText(/Simulation Mode — Your actual profile and Career Twin remain completely unchanged/i)).toBeInTheDocument()
    expect(screen.getByLabelText('Simulate Python proficiency')).toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'Career Paths' }))
    expect(await screen.findByText('Career Transition Analyzer')).toBeInTheDocument()
  })
})
