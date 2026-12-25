import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import Analytics from '../pages/Analytics.jsx'
import Dashboard from '../pages/Dashboard.jsx'

vi.mock('../hooks/useAuth.js', () => ({
  useAuth: () => ({
    user: { id: 'u1', full_name: 'Deeksha Test', email: 'deeksha@example.com' },
    skills: [],
    logout: vi.fn(),
  }),
}))

vi.mock('../services/analyticsService.js', () => ({
  getDashboardOverview: vi.fn().mockResolvedValue({
    role_title: 'Backend Developer',
    user: { id: 'u1', full_name: 'Deeksha Test' },
    readiness: { readiness_band: 'progressing', components: [{ component: 'skills', score: 70, effective_weight: 0.45 }] },
    readiness_delta: { absolute_change: 4.2 },
    readiness_history: [],
    kpis: { readiness_score: 62.5, preparation_progress: 45, confidence_score: 68, demonstrated_skills: 5, total_skills: 12, avg_demonstrated_proficiency: 64, roadmap_effort_pct: 30, assessment_avg_score: 76.7, interview_avg_score: 70, current_streak: 4, active_days_90d: 18, completed_learning_hours: 6.5 },
    today_schedule: { has_roadmap: true, remaining_minutes: 45, tasks: [] },
    focus_actions: [{ action_key: 'a1', title: 'Verify Docker', reason: 'Unverified skill', priority_band: 'high', source_module: 'career_twin', destination_route: '/practice-tests/create', cta_label: 'Assess Skill', estimated_minutes: 15 }],
    recent_activity: [],
    upcoming_milestones: [],
    active_goals: [],
  }),
  getDashboardPreferences: vi.fn().mockResolvedValue({
    density: 'comfortable',
    widgets: [
      { id: 'next_best_move', label: 'Your Next Best Move', visible: true },
      { id: 'kpi_grid', label: 'KPI Metrics Grid', visible: true },
    ],
  }),
  saveDashboardPreferences: vi.fn().mockResolvedValue({ density: 'compact', widgets: [] }),
  getAnalyticsOptions: vi.fn().mockResolvedValue({ roles: [{ id: 'r1', title: 'Backend Developer' }], ranges: ['7d', '30d', 'all'], default_role_id: 'r1' }),
  getAnalyticsOverview: vi.fn().mockResolvedValue({
    role_title: 'Backend Developer',
    kpis: { readiness_score: 62.5, demonstrated_skills: 5, total_skills: 12, assessment_avg_score: 76.7, interview_avg_score: 70, roadmap_effort_pct: 30 },
    skills: { skills: [], radar: [], evidence_matrix: [] },
    learning: { roadmaps_count: 1, total_tasks: 10, completed_tasks: 3, overdue_tasks: 0, completed_effort_minutes: 180, effort_weighted_progress_pct: 30, weekly_workload: [] },
    assessments: { completed_tests: 2, average_score: 76.7, weighted_question_accuracy_pct: 76.67, unweighted_average_test_accuracy_pct: 77.5, score_trend: [] },
    interviews: { completed_interviews: 2, evaluated_interviews: 2, average_score: 70, evaluation_coverage_pct: 100, score_trend: [] },
    readiness_history: [],
    projection: { available: false, points: [] },
  }),
  getAnalyticsHeatmap: vi.fn().mockResolvedValue({ days: 180, current_streak: 4, longest_streak: 7, active_days: 18, heatmap: [] }),
  getAnalyticsTimeline: vi.fn().mockResolvedValue({ timeline: [] }),
  getCrossModuleIntelligence: vi.fn().mockResolvedValue({ findings: [] }),
  listGoals: vi.fn().mockResolvedValue({ goals: [] }),
  getAnalyticsInsights: vi.fn().mockResolvedValue({ weekly_summary: 'Summary.', insights: [] }),
  generateAnalyticsInsights: vi.fn().mockResolvedValue({ weekly_summary: 'Summary.', insights: [] }),
  getAnalyticsProjections: vi.fn().mockResolvedValue({ projection: { available: true, points: [{ week: 1, conservative: 64, expected: 66, optimistic: 68 }] } }),
  compareAnalyticsPeriods: vi.fn().mockResolvedValue({ assessments: { delta: { absolute_change: 5 }, sample_a: 2, sample_b: 4 }, interviews: { delta: { absolute_change: 3 }, sample_a: 1, sample_b: 2 } }),
  downloadCustomAnalyticsReport: vi.fn().mockResolvedValue(),
  downloadAnalyticsReport: vi.fn().mockResolvedValue(),
  createGoal: vi.fn().mockResolvedValue({}),
  deleteGoal: vi.fn().mockResolvedValue({}),
  updateActionState: vi.fn().mockResolvedValue({}),
}))

describe('Phase 13.1 Refinements', () => {
  it('shows Your Next Best Move and toggles Dashboard Customize panel', async () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <Dashboard />
        </MemoryRouter>
      </ThemeProvider>
    )
    await waitFor(() => expect(screen.getByText('Your Next Best Move')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /customize/i }))
    expect(screen.getByText('Personalize Dashboard Layout')).toBeInTheDocument()
  })

  it('supports Predictions, Compare Periods, Additional Goal mode, and Custom Report Builder', async () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <Analytics />
        </MemoryRouter>
      </ThemeProvider>
    )
    await waitFor(() => expect(screen.getByText('Advanced Analytics')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('tab', { name: /predictions & outlook/i }))
    expect(screen.getByRole('button', { name: /run forecast/i })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('tab', { name: /compare periods/i }))
    fireEvent.click(screen.getByRole('button', { name: /^compare$/i }))
    await waitFor(() => expect(screen.getByText(/assessments \(2 vs 4\)/i)).toBeInTheDocument())

    fireEvent.click(screen.getByRole('tab', { name: /goals & milestones/i }))
    expect(screen.getByLabelText(/goal target mode/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('tab', { name: /report builder/i }))
    expect(screen.getByText('Custom Analytics Report Builder')).toBeInTheDocument()
  })
})
