import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance.js'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import ResumeAnalyzer from '../pages/ResumeAnalyzer.jsx'
import * as resumeService from '../services/resumeService.js'

vi.mock('../services/resumeService.js', () => ({
  getResumeStatus: vi.fn(),
  listResumes: vi.fn(),
  uploadResumeFile: vi.fn(),
  getResumeDetail: vi.fn(),
  getResumeText: vi.fn(),
  analyzeResume: vi.fn(),
  getResumeSyncPreview: vi.fn(),
  applyResumeSync: vi.fn(),
  deleteResume: vi.fn(),
}))

function renderResumePage() {
  const authValue = {
    user: { id: 'u1', full_name: 'Riya Learner', email: 'riya@example.com', is_active: true },
    skills: [],
    isAuthenticated: true,
    isInitializing: false,
    logout: vi.fn(),
    refreshProfileAndSkills: vi.fn(),
  }

  return render(
    <ThemeProvider>
      <AuthContext.Provider value={authValue}>
        <MemoryRouter initialEntries={['/resume']}>
          <ResumeAnalyzer />
        </MemoryRouter>
      </AuthContext.Provider>
    </ThemeProvider>,
  )
}

describe('ResumeAnalyzer page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    resumeService.getResumeStatus.mockResolvedValue({
      upload_available: true,
      analysis_configured: false,
      supported_formats: ['pdf', 'docx'],
      max_file_size_mb: 5,
    })
    resumeService.listResumes.mockResolvedValue({ items: [], total: 0 })
  })

  it('renders upload area and safe AI-pending status badge', async () => {
    renderResumePage()
    expect(await screen.findByText(/Drop your resume here/i)).toBeInTheDocument()
    expect(screen.getByText(/AI key pending/i)).toBeInTheDocument()
  })

  it('validates unsupported file type on selection', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderResumePage()
    const input = await screen.findByLabelText(/Choose resume file/i)
    const badFile = new File(['hello'], 'notes.txt', { type: 'text/plain' })
    await user.upload(input, badFile)
    expect(await screen.findByText(/Unsupported file format/i)).toBeInTheDocument()
  })

  it('uploads PDF, gates analysis behind explicit consent, and renders results', async () => {
    const user = userEvent.setup()
    resumeService.uploadResumeFile.mockResolvedValueOnce({
      id: 'res-1',
      original_filename: 'student.pdf',
      file_type: 'pdf',
      file_size: 1024,
      processing_status: 'text_extracted',
    })
    resumeService.getResumeDetail.mockResolvedValueOnce({
      id: 'res-1',
      original_filename: 'student.pdf',
      file_type: 'pdf',
      file_size: 1024,
      processing_status: 'text_extracted',
      analysis_result: null,
    })
    resumeService.getResumeText.mockResolvedValueOnce({
      id: 'res-1',
      original_filename: 'student.pdf',
      extracted_text: 'Python FastAPI',
      redacted_text: 'Python FastAPI [REDACTED_EMAIL]',
      redaction_notes: ['Redacted 1 email address(es).'],
      character_count: 14,
    })
    resumeService.analyzeResume.mockResolvedValueOnce({
      id: 'res-1',
      original_filename: 'student.pdf',
      file_type: 'pdf',
      file_size: 1024,
      processing_status: 'analyzed',
      sync_status: 'not_synced',
      analysis_result: {
        professional_summary: 'Strong Python developer.',
        technical_skills: [
          {
            name: 'Python',
            normalized_name: 'python',
            category: 'Programming Languages',
            evidence_verified: true,
          },
        ],
        soft_skills: [],
        education: [],
        experience: [],
        projects: [],
        certifications: [],
        achievements: [],
        improvement_suggestions: [],
        extraction_warnings: [],
      },
    })

    renderResumePage()
    const input = await screen.findByLabelText(/Choose resume file/i)
    await user.upload(input, new File(['%PDF-1.4 fake'], 'student.pdf', { type: 'application/pdf' }))
    await user.click(screen.getByRole('button', { name: /Upload resume/i }))

    const analyzeBtn = await screen.findByRole('button', { name: /Analyze resume/i })
    expect(analyzeBtn).toBeDisabled()

    await user.click(screen.getByRole('checkbox'))
    expect(analyzeBtn).toBeEnabled()
    await user.click(analyzeBtn)

    await waitFor(() => {
      expect(screen.getByText(/Strong Python developer/i)).toBeInTheDocument()
    })
    expect(screen.getByText('Python')).toBeInTheDocument()
  })

  it('shows visible error and Retry analysis button when analyze returns 503', async () => {
    const user = userEvent.setup()
    resumeService.uploadResumeFile.mockResolvedValueOnce({
      id: 'res-2',
      original_filename: 'retry.pdf',
      file_type: 'pdf',
      file_size: 1024,
      processing_status: 'text_extracted',
    })
    resumeService.getResumeDetail.mockResolvedValueOnce({
      id: 'res-2',
      original_filename: 'retry.pdf',
      file_type: 'pdf',
      file_size: 1024,
      processing_status: 'text_extracted',
      analysis_result: null,
    })
    resumeService.getResumeText.mockResolvedValueOnce({
      id: 'res-2',
      original_filename: 'retry.pdf',
      extracted_text: 'Python SQL',
      redacted_text: 'Python SQL',
      redaction_notes: [],
      character_count: 10,
    })
    const err503 = new Error('AI analysis service is temporarily unavailable.')
    err503.status = 503
    resumeService.analyzeResume.mockRejectedValueOnce(err503)

    renderResumePage()
    const input = await screen.findByLabelText(/Choose resume file/i)
    await user.upload(input, new File(['%PDF-1.4 fake'], 'retry.pdf', { type: 'application/pdf' }))
    await user.click(screen.getByRole('button', { name: /Upload resume/i }))
    await user.click(await screen.findByRole('checkbox'))
    await user.click(screen.getByRole('button', { name: /Analyze resume/i }))

    expect(await screen.findByRole('button', { name: /Retry analysis/i })).toBeInTheDocument()
    expect(screen.getAllByText(/temporarily unavailable/i).length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText('Python SQL')).toBeInTheDocument()
  })
})
