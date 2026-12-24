import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance.js'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import SkillGapAnalysis from '../pages/SkillGapAnalysis.jsx'
import * as skillGapService from '../services/skillGapService.js'

vi.mock('../services/skillGapService.js', () => ({
  getSkillGapOptions: vi.fn(),
  getSkillGapProfileSummary: vi.fn(),
  getLatestSkillGapAnalysis: vi.fn(),
  getSkillGapHistory: vi.fn(),
  runSkillGapAnalysis: vi.fn(),
  getSkillGapDetail: vi.fn(),
  retrySkillGapRecommendations: vi.fn(),
  deleteSkillGapAnalysis: vi.fn(),
}))

function renderPage() {
  const authValue = {
    user: { id: 'u1', full_name: 'Asha Dev', email: 'asha@example.com', is_active: true },
    skills: [],
    isAuthenticated: true,
    isInitializing: false,
    logout: vi.fn(),
    refreshProfileAndSkills: vi.fn(),
  }
  return render(
    <ThemeProvider>
      <AuthContext.Provider value={authValue}>
        <MemoryRouter initialEntries={['/skill-gap']}>
          <SkillGapAnalysis />
        </MemoryRouter>
      </AuthContext.Provider>
    </ThemeProvider>,
  )
}

describe('SkillGapAnalysis page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    skillGapService.getSkillGapOptions.mockResolvedValue({
      roles: [{ id: 'r1', title: 'Backend Developer', category: 'Web' }],
      companies: [{ id: 'c1', name: 'Google', industry: 'Internet' }],
      company_role_links: [{ company_id: 'c1', role_id: 'r1', minimum_cgpa: null }],
      web_agent_enabled: true,
      ai_recommendations_enabled: true,
    })
    skillGapService.getSkillGapProfileSummary.mockResolvedValue({
      skills: [{ name: 'Python', proficiency_level: 0.8 }],
      completeness_percent: 66.7,
    })
    skillGapService.getLatestSkillGapAnalysis.mockResolvedValue(null)
    skillGapService.getSkillGapHistory.mockResolvedValue([])
  })

  it('renders setup selectors and runs a role-only analysis', async () => {
    const user = userEvent.setup()
    skillGapService.runSkillGapAnalysis.mockResolvedValue({
      analysis_id: 'a1',
      status: 'completed',
      created_at: new Date().toISOString(),
      target_role_id: 'r1',
      target_role: 'Backend Developer',
      target_company: null,
      skill_alignment: 59.17,
      evidence_coverage: 75,
      summary: {
        sufficient_skills: 1,
        underdeveloped_skills: 2,
        missing_skills: 1,
        recorded_zero_skills: 0,
      },
      skills: [
        {
          name: 'Python',
          requirement_type: 'required',
          user_proficiency: 0.8,
          target_proficiency: 0.9,
          absolute_gap: 0.1,
          priority_score: 0.33,
          priority_group: 'Low Priority',
          status: 'needs_improvement',
          reason: 'Close to target.',
        },
      ],
      priority_skills: [],
      category_radar: [],
      eligibility: { status: 'NOT_APPLICABLE', criteria: [], disclaimer: 'No guarantee.' },
      recommendation_status: 'rule_based_fallback',
      recommendation_summary: 'Focus on Docker next.',
      recommendations: [],
      sources: [],
      warnings: [],
      is_outdated: false,
    })

    renderPage()
    const roleSelect = await screen.findByLabelText(/Target career role/i)
    await user.selectOptions(roleSelect, 'r1')
    await user.click(screen.getByRole('button', { name: /Analyze my skills/i }))

    expect(await screen.findByText('59%')).toBeInTheDocument()
    expect(screen.getByText(/Focus on Docker next\./i)).toBeInTheDocument()
  })
})
