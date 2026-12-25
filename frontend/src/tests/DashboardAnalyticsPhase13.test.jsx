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
    readiness: { readiness_band: 'progressing', disclaimer: 'Heuristic indicator.' },
    readiness_delta: { absolute_change: 4.2 },
    readiness_history: [],
    kpis: {
      readiness_score: 62.5,
      preparation_progress: 45,
      confidence_score: 68,
      demonstrated_skills: 5,
      total_skills: 12,
      avg_demonstrated_proficiency: 64,
      roadmap_effort_pct: 30,
      assessment_avg_score: 76.7,
      interview_avg_score: 70,
      current_streak: 4,
      active_days_90d: 18,
      completed_learning_hours: 6.5,
    },
    today_schedule: { has_roadmap: true, remaining_minutes: 45, tasks: [{ id: 't1', title: 'Study SQL Joins', activity_type: 'learn', estimated_minutes: 45, status: 'pending', is_overdue: false }] },
    focus_actions: [{ action_key: 'a1', title: 'Verify Docker', reason: 'Unverified skill', priority_band: 'high', source_module: 'career_twin', destination_route: '/practice-tests/create', cta_label: 'Assess Skill' }],
    recent_activity: [{ id: 'ev1', title: 'Completed assessment (77%)', route: '/practice-tests', timestamp: '2026-12-24T12:00:00Z' }],
    upcoming_milestones: [],
    active_goals: [{ id: 'g1', title: 'Complete 5 tests', progress_pct: 40 }],
  }),
  getAnalyticsOptions: vi.fn().mockResolvedValue({
    roles: [{ id: 'r1', title: 'Backend Developer' }],
    ranges: ['7d', '30d', 'all'],
    default_role_id: 'r1',
  }),
  getAnalyticsOverview: vi.fn().mockResolvedValue({
    role_title: 'Backend Developer',
    kpis: { readiness_score: 62.5, demonstrated_skills: 5, total_skills: 12, assessment_avg_score: 76.7, interview_avg_score: 70, roadmap_effort_pct: 30 },
    skills: { skills: [{ skill_id: 's1', skill_name: 'Python', category: 'Backend', self_reported: 80, demonstrated: 72, estimated: 74, confidence: 70, freshness_status: 'fresh' }], radar: [], evidence_matrix: [] },
    learning: { roadmaps_count: 1, total_tasks: 10, completed_tasks: 3, overdue_tasks: 0, completed_effort_minutes: 180, effort_weighted_progress_pct: 30, weekly_workload: [] },
    assessments: { completed_tests: 2, average_score: 76.7, weighted_question_accuracy_pct: 76.67, unweighted_average_test_accuracy_pct: 77.5, score_trend: [] },
    interviews: { completed_interviews: 2, evaluated_interviews: 2, average_score: 70, evaluation_coverage_pct: 100, score_trend: [] },
    readiness_history: [],
    projection: { available: false, points: [] },
  }),
  getAnalyticsHeatmap: vi.fn().mockResolvedValue({
    days: 180,
    current_streak: 4,
    longest_streak: 7,
    active_days: 18,
    heatmap: [{ date: '2026-12-24', level: 2, count: 2, tasks: 1, assessments: 1, interviews: 0, readiness: 0, resumes: 0 }],
  }),
  getAnalyticsTimeline: vi.fn().mockResolvedValue({ timeline: [] }),
  getCrossModuleIntelligence: vi.fn().mockResolvedValue({ findings: [] }),
  listGoals: vi.fn().mockResolvedValue({ goals: [{ id: 'g1', title: 'Complete 5 tests', goal_type: 'assessments_completed', status: 'on_track', current_value: 2, target_value: 5, progress_pct: 40 }] }),
  getAnalyticsInsights: vi.fn().mockResolvedValue({ weekly_summary: 'Steady progress.', insights: [{ title: 'Keep momentum', explanation: '4-day streak.', priority: 'low', recommended_action: 'Continue roadmap.' }] }),
  generateAnalyticsInsights: vi.fn().mockResolvedValue({ weekly_summary: 'Refreshed.', insights: [] }),
  createGoal: vi.fn().mockResolvedValue({}),
  deleteGoal: vi.fn().mockResolvedValue({}),
  updateActionState: vi.fn().mockResolvedValue({}),
  downloadAnalyticsReport: vi.fn().mockResolvedValue(),
  downloadCustomAnalyticsReport: vi.fn().mockResolvedValue(),
  getDashboardPreferences: vi.fn().mockResolvedValue({ density: 'comfortable', widgets: [] }),
  saveDashboardPreferences: vi.fn().mockResolvedValue({ density: 'comfortable', widgets: [] }),
  getAnalyticsProjections: vi.fn().mockResolvedValue({ projection: { available: false, points: [] } }),
  compareAnalyticsPeriods: vi.fn().mockResolvedValue({ assessments: { delta: {}, sample_a: 0, sample_b: 0 }, interviews: { delta: {}, sample_a: 0, sample_b: 0 } }),
}))

describe('Phase 13 Dashboard & Analytics Workspace', () => {
  it('renders redesigned Bento Dashboard with readiness hero, KPIs, today schedule, and actions', async () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <Dashboard />
        </MemoryRouter>
      </ThemeProvider>
    )
    await waitFor(() => expect(screen.getByText('63%')).toBeInTheDocument())
    expect(screen.getByText('Study SQL Joins')).toBeInTheDocument()
    expect(screen.getAllByText('Verify Docker').length).toBeGreaterThanOrEqual(1)
  })

  it('renders 12-tab Analytics workspace with Heatmap, Goals, and Report Builder', async () => {
    render(
      <ThemeProvider>
        <MemoryRouter>
          <Analytics />
        </MemoryRouter>
      </ThemeProvider>
    )
    await waitFor(() => expect(screen.getByText('Advanced Analytics')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('tab', { name: /activity & consistency/i }))
    await waitFor(() => expect(screen.getByText(/learning activity heatmap/i)).toBeInTheDocument())
    fireEvent.click(screen.getByRole('tab', { name: /goals & milestones/i }))
    await waitFor(() => expect(screen.getByText('Complete 5 tests')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('tab', { name: /report builder/i }))
    await waitFor(() => expect(screen.getByRole('button', { name: /download multi-page pdf/i })).toBeInTheDocument())
  })
})
