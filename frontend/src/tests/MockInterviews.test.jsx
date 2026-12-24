import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance.js'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import MockInterviews from '../pages/MockInterviews.jsx'
import CreateInterview from '../pages/CreateInterview.jsx'
import InterviewAnalytics from '../pages/InterviewAnalytics.jsx'
import InterviewReport from '../pages/InterviewReport.jsx'
import SavedQuestions from '../pages/SavedQuestions.jsx'
import RecruitmentSimulations from '../pages/RecruitmentSimulations.jsx'

vi.mock('../services/interviewService.js', () => ({
  getInterviewOverview: vi.fn().mockResolvedValue({
    completed_count: 0,
    average_score: null,
    best_score: null,
    total_practice_seconds: 0,
    active: [],
    recent: [],
  }),
  getInterviewOptions: vi.fn().mockResolvedValue({
    roles: [{ id: 'r1', title: 'Backend Developer' }],
    companies: [],
    skills: ['Python'],
    modes: [
      { id: 'technical', label: 'Technical Interview' },
      { id: 'resume', label: 'Resume-Based Interview' },
      { id: 'assessment', label: 'Assessment-Based Interview' },
    ],
  }),
  getInterviewAnalytics: vi.fn().mockResolvedValue({ has_data: false }),
  getFullInterviewAnalytics: vi.fn().mockResolvedValue({ has_data: false }),
  listBookmarks: vi.fn().mockResolvedValue({ bookmarks: [] }),
  listCollections: vi.fn().mockResolvedValue({ collections: [] }),
  listSimulations: vi.fn().mockResolvedValue({ simulations: [] }),
  getSimulationTemplates: vi.fn().mockResolvedValue({
    templates: [
      { round_type: 'technical_fundamentals', title: 'Technical Fundamentals', duration_minutes: 15, question_count: 4 },
      { round_type: 'hr_behavioral', title: 'HR & Behavioral Interview', duration_minutes: 15, question_count: 4 },
    ],
  }),
  getInterviewAvailability: vi.fn().mockResolvedValue({
    total_matching: 60,
    available_easy: 20,
    available_medium: 20,
    available_hard: 20,
    available_unseen: 60,
    max_supported_count: 60,
    insufficient_inventory: false,
  }),
  getInterviewContextResumes: vi.fn().mockResolvedValue({
    resumes: [
      {
        id: 'res-1',
        file_name: 'backend_resume.pdf',
        file_type: 'pdf',
        uploaded_at: '2026-12-01T10:00:00Z',
        status: 'analyzed',
        is_analyzed: true,
        skill_count: 2,
        project_count: 1,
        experience_count: 1,
        skills: ['Python', 'FastAPI'],
        projects: [{ id: 'proj-0', name: 'TalentOrbit API', description: 'Async API', technologies: ['FastAPI'] }],
        experiences: [],
      },
    ],
  }),
  getInterviewContextAssessments: vi.fn().mockResolvedValue({
    assessments: [
      {
        id: 'pt-1',
        title: 'Python Assessment',
        assessment_mode: 'skill',
        difficulty: 'medium',
        selected_skills: ['Python'],
        total_questions: 10,
        correct_answers: 6,
        incorrect_answers: 4,
        unanswered_questions: 0,
        score: 60,
        submitted_at: '2026-12-02T10:00:00Z',
        weak_skills: [{ skill_name: 'Python', score_percentage: 60 }],
        weak_topics: [{ topic: 'Asyncio', skill_name: 'Python', score_percentage: 50 }],
      },
    ],
  }),
  getInterviewReport: vi.fn().mockResolvedValue({
    id: 'iv-1',
    title: 'Backend Technical Mock',
    interview_type: 'technical',
    difficulty: 'medium',
    interaction_mode: 'text',
    rubric_version: 'v1',
    status: 'completed',
    overall_score: 7.5,
    evaluated_count: 1,
    unevaluated_count: 1,
    evaluation_coverage_pct: 50,
    dimension_scores: { technical_correctness: 8, concept_coverage: 7 },
    skill_scores: [{ skill_name: 'Python', score: 7.5, evaluated_turns: 1 }],
    feedback: { summary: 'Evaluated 1 of 2.', strengths: ['Clear explanation'], improvements: ['Cover edge cases'] },
    turns: [
      {
        id: 't-1',
        question_number: 1,
        question_category: 'technical',
        rubric_type: 'technical',
        skill_names: ['Python'],
        difficulty: 'medium',
        question_text: 'Explain GIL in Python.',
        user_answer: 'A mutex preventing parallel bytecode execution.',
        is_skipped: false,
        evaluation_status: 'evaluated',
        answer_score: 7.5,
        evaluation: {
          overall_score: 7.5,
          dimension_scores: { technical_correctness: 8 },
          strengths: ['Clear explanation'],
          improvements: ['Mention I/O release'],
        },
      },
      {
        id: 't-2',
        question_number: 2,
        question_category: 'technical',
        rubric_type: 'technical',
        skill_names: ['Python'],
        difficulty: 'medium',
        question_text: 'Explain decorators.',
        user_answer: 'Functions wrapping functions.',
        is_skipped: false,
        evaluation_status: 'unavailable',
        answer_score: null,
        evaluation: null,
      },
    ],
    ai_enabled: true,
    ai_consent: true,
  }),
  retryInterviewEvaluation: vi.fn().mockResolvedValue({ retried: 1, updated: 1, overall_score: 8.0 }),
  previewInterview: vi.fn(),
  generateInterview: vi.fn(),
  startInterview: vi.fn(),
}))

function renderWithProviders(ui, initialEntry = '/mock-interviews') {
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

describe('Mock Interviews frontend workspace (Phase 10)', () => {
  it('renders Mock Interviews empty state honestly', async () => {
    renderWithProviders(<MockInterviews />, '/mock-interviews')
    await waitFor(() => {
      expect(screen.getByText('No completed mock interviews yet')).toBeInTheDocument()
    })
    expect(screen.getByText('Start mock interview')).toBeInTheDocument()
    expect(screen.getByText('HR & Behavioral')).toBeInTheDocument()
  })

  it('gates Start interview behind explicit AI consent when AI evaluation is enabled', async () => {
    const user = userEvent.setup()
    renderWithProviders(<CreateInterview />, '/mock-interviews/create')
    const toggle = await screen.findByLabelText(/Optional AI rubric evaluation/i)
    await user.click(toggle)
    expect(screen.getByRole('button', { name: /Start interview/i })).toBeDisabled()
  })

  it('shows live matching interview inventory on CreateInterview', async () => {
    renderWithProviders(<CreateInterview />, '/mock-interviews/create')
    await waitFor(() => {
      expect(screen.getByText(/60 matching open-ended question\(s\) available/i)).toBeInTheDocument()
    })
  })

  it('renders Interview Analytics empty state cleanly', async () => {
    renderWithProviders(<InterviewAnalytics />, '/mock-interviews/analytics')
    await waitFor(() => {
      expect(screen.getByText('No interview analytics yet')).toBeInTheDocument()
    })
  })

  it('loads selectable analyzed resumes in CreateInterview resume mode (Phase 10.2)', async () => {
    renderWithProviders(<CreateInterview />, '/mock-interviews/create?mode=resume')
    await waitFor(() => {
      expect(screen.getByText(/backend_resume\.pdf/i)).toBeInTheDocument()
    })
  })

  it('loads selectable completed assessments in CreateInterview assessment mode (Phase 10.2)', async () => {
    renderWithProviders(<CreateInterview />, '/mock-interviews/create?mode=assessment')
    await waitFor(() => {
      expect(screen.getByText(/Python Assessment/i)).toBeInTheDocument()
    })
  })

  it('renders retry button on InterviewReport when evaluations are unavailable (Phase 10.2)', async () => {
    renderWithProviders(
      <Routes>
        <Route path="/mock-interviews/:id/report" element={<InterviewReport />} />
      </Routes>,
      '/mock-interviews/iv-1/report'
    )
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Retry failed evaluations/i })).toBeInTheDocument()
    })
  })

  it('renders Saved Questions empty state cleanly (Phase 10.3)', async () => {
    renderWithProviders(<SavedQuestions />, '/mock-interviews/saved')
    await waitFor(() => {
      expect(screen.getByText('No saved questions yet')).toBeInTheDocument()
    })
  })

  it('renders Full Recruitment Simulation builder with round templates (Phase 10.3)', async () => {
    renderWithProviders(<RecruitmentSimulations />, '/mock-interviews/simulations')
    await waitFor(() => {
      expect(screen.getByText('Technical Fundamentals')).toBeInTheDocument()
      expect(screen.getByText('HR & Behavioral Interview')).toBeInTheDocument()
    })
  })
})
