import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance.js'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import CareerTwin from '../pages/CareerTwin.jsx'

vi.mock('../services/careerTwinService.js', () => ({
  getTwinOverview: vi.fn().mockResolvedValue({
    twin_id: 'twin-1',
    twin_version: 2,
    scoring_version: 'twin_scoring_v1',
    learner: { full_name: 'Alice Learner', target_role: 'Backend Developer' },
    metrics: {
      total_skills: 1,
      demonstrated_skills: 1,
      self_reported_only_skills: 0,
      avg_demonstrated_score: 65.33,
      avg_estimated_score: 67.78,
      avg_confidence_score: 62.5,
      evidence_coverage_pct: 100.0,
      skills_improving: 1,
      skills_needing_revision: 0,
    },
    activity: { completed_assessments: 1, completed_interviews: 1 },
    last_synced_at: '2026-12-24T10:00:00Z',
    top_priorities: [],
  }),
  getTwinSkills: vi.fn().mockResolvedValue({
    skills: [
      {
        id: 'ts-1',
        skill_id: 'sk-1',
        canonical_name: 'Python',
        category: 'Programming Languages',
        self_reported_score: 80,
        demonstrated_score: 65.33,
        estimated_score: 67.78,
        confidence_score: 62.5,
        confidence_band: 'moderate',
        freshness_status: 'recently_practiced',
        priority_band: 'medium',
        priority_score: 42,
        recommended_action: 'Practice medium/hard questions.',
      },
    ],
    total: 1,
  }),
  getTwinEvidence: vi.fn().mockResolvedValue({
    evidence: [
      {
        id: 'ev-1',
        skill_name: 'Python',
        evidence_type: 'assessment',
        score_pct: 70,
        evidence_weight: 0.8,
        evidence_confidence: 'moderate',
        affects_proficiency: true,
      },
    ],
    total: 1,
  }),
  getTwinAnalytics: vi.fn().mockResolvedValue({
    category_stats: [],
    comparison_bars: [],
    evidence_distribution: [],
    freshness_distribution: [],
    growth_trend: [],
    scatter_points: [],
  }),
  getTwinTimeline: vi.fn().mockResolvedValue({ events: [] }),
  getTwinSnapshots: vi.fn().mockResolvedValue({ snapshots: [] }),
  getTwinInsights: vi.fn().mockResolvedValue({
    source: 'deterministic',
    is_stale: false,
    insight: {
      professional_summary: 'Deterministic Career Twin summary for Alice.',
      seven_day_action_plan: ['Day 1: Practice Python.'],
    },
  }),
  refreshCareerTwin: vi.fn().mockResolvedValue({ skills_processed: 1 }),
  createTwinSnapshot: vi.fn().mockResolvedValue({}),
  compareTwinSnapshots: vi.fn().mockResolvedValue({ skill_diffs: [] }),
  generateTwinInsights: vi.fn().mockResolvedValue({ source: 'deterministic', insight: { professional_summary: 'Updated.' } }),
  getTwinSkillDetail: vi.fn().mockResolvedValue({
    skill: {
      canonical_name: 'Python',
      self_reported_score: 80,
      demonstrated_score: 65.33,
      estimated_score: 67.78,
      recommended_action: 'Keep practicing.',
      explanation: { triple: { contributions: {} } },
    },
    evidence: [],
  }),
  exportTwinCsv: vi.fn().mockResolvedValue('Skill\nPython'),
  exportTwinJson: vi.fn().mockResolvedValue({}),
}))

function renderTwin() {
  const authValue = {
    user: { id: 'u1', full_name: 'Alice Learner', email: 'alice@example.com', is_active: true },
    skills: [],
    isAuthenticated: true,
    isInitializing: false,
    logout: vi.fn(),
    refreshProfileAndSkills: vi.fn(),
  }
  return render(
    <ThemeProvider>
      <AuthContext.Provider value={authValue}>
        <MemoryRouter initialEntries={['/career-twin']}>
          <CareerTwin />
        </MemoryRouter>
      </AuthContext.Provider>
    </ThemeProvider>
  )
}

describe('Career Twin Engine workspace (Phase 11)', () => {
  it('renders Career Twin Overview with real metrics and 7 tabs', async () => {
    renderTwin()
    await waitFor(() => {
      expect(screen.getByText('65.33%')).toBeInTheDocument()
      expect(screen.getByText('67.78%')).toBeInTheDocument()
    })
    expect(screen.getByRole('tab', { name: 'Overview' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Skill Map' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Skill Intelligence' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Evidence Center' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Growth & Analytics' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'History & Snapshots' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'AI Insights' })).toBeInTheDocument()
  })

  it('switches to Skill Intelligence, Evidence Center, and AI Insights tabs', async () => {
    const user = userEvent.setup()
    renderTwin()
    await screen.findByText('65.33%')

    await user.click(screen.getByRole('tab', { name: 'Skill Intelligence' }))
    expect(await screen.findByText('Python')).toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'Evidence Center' }))
    expect(await screen.findByText('70%')).toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'AI Insights' }))
    expect(await screen.findByText('Deterministic Career Twin summary for Alice.')).toBeInTheDocument()
  })
})
