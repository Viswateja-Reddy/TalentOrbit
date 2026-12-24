import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance.js'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import LearningRoadmap from '../pages/LearningRoadmap.jsx'
import * as roadmapService from '../services/roadmapService.js'

vi.mock('../services/roadmapService.js', () => ({
  getRoadmapOptions: vi.fn(),
  getActiveRoadmap: vi.fn(),
  listRoadmaps: vi.fn(),
  previewRoadmap: vi.fn(),
  generateRoadmap: vi.fn(),
  getRoadmapDetail: vi.fn(),
  updateRoadmapTask: vi.fn(),
  previewRoadmapAdaptation: vi.fn(),
  applyRoadmapAdaptation: vi.fn(),
  pauseRoadmap: vi.fn(),
  resumeRoadmap: vi.fn(),
  archiveRoadmap: vi.fn(),
  retryRoadmapEnrichment: vi.fn(),
  deleteRoadmap: vi.fn(),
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
        <MemoryRouter initialEntries={['/roadmap']}>
          <LearningRoadmap />
        </MemoryRouter>
      </AuthContext.Provider>
    </ThemeProvider>,
  )
}

describe('LearningRoadmap page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    roadmapService.listRoadmaps.mockResolvedValue([])
  })

  it('shows empty state CTA to Analyze my skills when no analysis exists', async () => {
    roadmapService.getRoadmapOptions.mockResolvedValue({
      analyses: [],
      pace_options: ['relaxed', 'balanced', 'intensive'],
      preference_options: ['balanced'],
      resource_options: ['free'],
      ai_enrichment_available: true,
    })
    roadmapService.getActiveRoadmap.mockResolvedValue(null)

    renderPage()
    expect(await screen.findByRole('button', { name: /Analyze my skills/i })).toBeInTheDocument()
  })

  it('renders active roadmap dashboard and toggles task completion', async () => {
    const user = userEvent.setup()
    const baseRoadmap = {
      roadmap_id: 'rm1',
      title: 'Backend Developer Roadmap',
      status: 'active',
      target_role: 'Backend Developer',
      start_date: '2027-01-04',
      target_end_date: '2027-02-28',
      duration_weeks: 8,
      current_week: 1,
      daily_minutes: 120,
      study_days: ['monday', 'tuesday'],
      current_version: 1,
      progress: {
        total_required_tasks: 2,
        completed_required_tasks: 0,
        skipped_tasks: 0,
        overdue_tasks: 0,
        total_topics: 2,
        completed_topics: 0,
        total_milestones: 1,
        completed_milestones: 0,
        total_planned_minutes: 120,
        completed_planned_minutes: 0,
        actual_logged_minutes: 0,
        progress_percentage: 0,
        task_count_percentage: 0,
      },
      weeks: [
        {
          week_number: 1,
          title: 'Week 1: Python',
          start_date: '2027-01-04',
          end_date: '2027-01-10',
          objective: 'Build fluency',
          target_skills: ['Python'],
          planned_minutes: 60,
          completed_minutes: 0,
          progress_percentage: 0,
          status: 'current',
          tasks: [
            {
              id: 't1',
              title: 'Python — Core Concepts & Foundations',
              scheduled_date: '2027-01-04',
              duration_minutes: 60,
              task_type: 'learn',
              status: 'pending',
              is_overdue: false,
              resources: [],
            },
          ],
        },
      ],
      milestones: [
        {
          id: 'm1',
          title: 'Foundation Checkpoint',
          week_number: 1,
          target_date: '2027-01-10',
          status: 'pending',
        },
      ],
    }

    roadmapService.getRoadmapOptions.mockResolvedValue({ analyses: [{ analysis_id: 'a1' }] })
    roadmapService.getActiveRoadmap.mockResolvedValue(baseRoadmap)
    roadmapService.updateRoadmapTask.mockResolvedValue({
      ...baseRoadmap,
      progress: { ...baseRoadmap.progress, completed_required_tasks: 1, progress_percentage: 50 },
    })

    renderPage()
    expect(await screen.findByText('Backend Developer Roadmap')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /Mark Python — Core Concepts & Foundations complete/i }))
    expect(roadmapService.updateRoadmapTask).toHaveBeenCalledWith('rm1', 't1', { status: 'completed' })
  })
})
