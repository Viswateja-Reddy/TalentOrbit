import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import HistoryAndScenariosPanel from '../components/readiness/history/HistoryAndScenariosPanel.jsx'
import InsightsAndReportPanel from '../components/readiness/insights/InsightsAndReportPanel.jsx'
import TransitionAnalyzer from '../components/readiness/transition/TransitionAnalyzer.jsx'

vi.mock('../services/readinessService.js', () => ({
  analyzeCareerTransition: vi.fn().mockResolvedValue({
    current_role: { id: 'r1', title: 'Full Stack Developer' },
    target_role: { id: 'r2', title: 'Backend Developer' },
    weighted_overlap_pct: 60.5,
    shared_count: 2,
    additional_count: 1,
    transferable_unique_count: 1,
    shared_skills: [
      { skill_id: 's1', skill_name: 'Python', group: 'shared', category: 'Backend', target_proficiency: 80, user_demonstrated: 70, user_self_reported: 75, proficiency_gap: 10, status: 'below_target', estimated_hours: 4.5, missing_prerequisites: [] },
      { skill_id: 's2', skill_name: 'SQL', group: 'shared', category: 'Database', target_proficiency: 75, user_demonstrated: null, user_self_reported: null, proficiency_gap: 75, status: 'missing', estimated_hours: 33.8, missing_prerequisites: [] },
    ],
    new_required_skills: [
      { skill_id: 's3', skill_name: 'Docker', group: 'new_required', category: 'DevOps', target_proficiency: 60, user_demonstrated: null, user_self_reported: null, proficiency_gap: 60, status: 'missing', estimated_hours: 27.0, missing_prerequisites: [] },
    ],
    transferable_unique_skills: [
      { skill_id: 's4', skill_name: 'React.js', group: 'transferable_unique', category: 'Frontend', target_proficiency: 80, user_demonstrated: 65, user_self_reported: 70, proficiency_gap: 15, status: 'below_target', estimated_hours: 6.8, missing_prerequisites: [] },
    ],
    complexity: { score: 42.5, band: 'moderate', factors: { unmet_target_weight_pts: 20 }, explanation: 'Moderate transition.' },
    effort: { total_estimated_hours: 65.3, weekly_hours: 10, estimated_weeks: 6.5, schedule_options: [{ weekly_hours: 10, estimated_weeks: 6.5 }] },
    learning_sequence: [{ stage_number: 1, title: 'Stage 1: Foundations', description: 'Build core gaps', skills: [], estimated_hours: 10 }],
    category_flow: [{ category: 'Backend', shared: 1, new_required: 0, transferable_unique: 0 }],
    summary_metrics: { meeting_target: 0, below_target: 1, unverified: 0, missing: 2, total_target_skills: 3 },
  }),
  getTransitionAdvisor: vi.fn().mockResolvedValue({
    source: 'deterministic_engine',
    headline: 'Transition Advice',
    summary: 'Focus on Docker first.',
    recommendations: ['Prioritize Docker.'],
    disclaimer: 'Deterministic analysis.',
  }),
  getScenarioDetail: vi.fn().mockResolvedValue({
    id: 'sc1',
    scenario_name: '90 day impact',
    role_title: 'Backend Developer',
    strategy_id: 'balanced',
    baseline_readiness: 20,
    predicted_readiness: 55,
    improvement_pts: 35,
    estimated_duration_weeks: 12,
    study_days_per_week: 5,
    daily_minutes: 90,
    version_count: 1,
    version_history: [{ version: 1, action: 'created', timestamp: '2026-12-24T17:00:00Z', baseline_readiness: 20, predicted_readiness: 55 }],
  }),
  getReadinessInsights: vi.fn().mockResolvedValue({
    role_title: 'Backend Developer',
    scorecard: { readiness_score: 64, preparation_progress: 40, confidence_score: 70, missing_skills_count: 2 },
    executive_summary: { source: 'deterministic_engine', headline: 'Backend Developer Readiness Brief', summary: 'Strong Python foundation.', key_takeaways: ['Takeaway 1'] },
    strengths: [{ skill_id: 's1', skill_name: 'Python', current_proficiency: 80 }],
    weaknesses: [{ skill_id: 's3', skill_name: 'Docker', gap: 45, root_cause: 'Missing evidence.', recommended_action: 'Take Docker quiz.' }],
    priority_matrix: { quick_wins: [], critical_investments: [], maintain: [], later_low_impact: [] },
    action_plans: { days_7: ['Plan 7'], days_14: ['Plan 14'], days_30: ['Plan 30'] },
    performance_intelligence: { assessments: { completed_count: 2, average_score: 70 }, interviews: { completed_count: 1, average_score: 68 }, roadmap: { roadmaps_count: 1, tasks_completed: 3, tasks_total: 10 } },
    recommended_projects: [],
    alternative_paths: [],
    history_points: [],
    disclaimer: 'Heuristic preparation indicators.',
  }),
  downloadReadinessReport: vi.fn().mockResolvedValue(),
  duplicateScenario: vi.fn().mockResolvedValue(),
  deleteScenario: vi.fn().mockResolvedValue(),
  updateScenario: vi.fn().mockResolvedValue(),
  rebaseScenarioPreview: vi.fn().mockResolvedValue(),
  rebaseScenarioConfirm: vi.fn().mockResolvedValue(),
  compareSavedScenarios: vi.fn().mockResolvedValue({ scenarios: [] }),
  getProjectionVsActual: vi.fn().mockResolvedValue(),
  getReadinessHistoryDetail: vi.fn().mockResolvedValue(),
  downloadScenarioExport: vi.fn().mockResolvedValue(),
  generateReadinessInsights: vi.fn().mockResolvedValue(),
}))

describe('Phase 12.1 Career Readiness Refinements', () => {
  it('renders full individual skill names and interactive Venn diagram in TransitionAnalyzer', async () => {
    render(
      <MemoryRouter>
        <TransitionAnalyzer
          roles={[{ id: 'r1', title: 'Full Stack Developer' }, { id: 'r2', title: 'Backend Developer' }]}
          transitionFrom="r1"
          setTransitionFrom={() => {}}
          transitionTo="r2"
          setTransitionTo={() => {}}
        />
      </MemoryRouter>
    )
    fireEvent.click(screen.getByRole('button', { name: /analyze transition/i }))
    await waitFor(() => expect(screen.getByText('Docker')).toBeInTheDocument())
    expect(screen.getByText('Python')).toBeInTheDocument()
    expect(screen.getByText('React.js')).toBeInTheDocument()
    expect(screen.getByRole('img', { name: /skill overlap venn diagram/i })).toBeInTheDocument()
  })

  it('opens a saved scenario on click in HistoryAndScenariosPanel', async () => {
    render(
      <HistoryAndScenariosPanel
        history={[]}
        historyRoleScope="all"
        setHistoryRoleScope={() => {}}
        historyCompanyScope="all"
        setHistoryCompanyScope={() => {}}
        savedScenarios={[{ id: 'sc1', scenario_name: '90 day impact', role_title: 'Backend Developer', estimated_duration_weeks: 12, baseline_readiness: 20, predicted_readiness: 55, improvement_pts: 35 }]}
        strategies={[{ id: 'balanced', name: 'Balanced Preparation' }]}
        onReloadScenarios={async () => {}}
      />
    )
    fireEvent.click(screen.getByRole('tab', { name: /saved scenarios/i }))
    fireEvent.click(screen.getByText('90 day impact'))
    await waitFor(() => expect(screen.getByText(/revision history/i)).toBeInTheDocument())
  })

  it('renders personalized Executive Summary and multi-page PDF download button in InsightsAndReportPanel', async () => {
    render(
      <MemoryRouter>
        <InsightsAndReportPanel roleId="r2" companyId="" />
      </MemoryRouter>
    )
    await waitFor(() => expect(screen.getByText('Backend Developer Readiness Brief')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('tab', { name: /report center/i }))
    expect(screen.getByRole('button', { name: /download multi-page pdf/i })).toBeInTheDocument()
  })
})
