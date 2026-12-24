import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import {
  ArrowLeft,
  CheckCircle2,
  ClipboardCheck,
  FileText,
  Sparkles,
  Upload,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  generateInterview,
  getInterviewAvailability,
  getInterviewContextAssessments,
  getInterviewContextResumes,
  getInterviewOptions,
  previewInterview,
  startInterview,
} from '../services/interviewService.js'

export default function CreateInterview() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [options, setOptions] = useState({ roles: [], companies: [], skills: [], modes: [] })
  const [interviewType, setInterviewType] = useState(searchParams.get('mode') || 'technical')
  const [roleId, setRoleId] = useState('')
  const [companyId, setCompanyId] = useState('')
  const [resumeId, setResumeId] = useState(searchParams.get('resume_id') || '')
  const [selectedProjectId, setSelectedProjectId] = useState(searchParams.get('project_id') || '')
  const [assessmentId, setAssessmentId] = useState(searchParams.get('assessment_id') || '')
  const [selectedWeakSkills, setSelectedWeakSkills] = useState([])
  const [resumes, setResumes] = useState([])
  const [assessments, setAssessments] = useState([])
  const [difficulty, setDifficulty] = useState('mixed')
  const [experienceLevel, setExperienceLevel] = useState('fresher')
  const [interactionMode, setInteractionMode] = useState('hybrid')
  const [feedbackMode, setFeedbackMode] = useState('practice')
  const [questionCount, setQuestionCount] = useState(5)
  const [isTimed, setIsTimed] = useState(false)
  const [durationMinutes, setDurationMinutes] = useState(20)
  const [projectDescription, setProjectDescription] = useState('')
  const [aiEnabled, setAiEnabled] = useState(false)
  const [aiConsent, setAiConsent] = useState(false)
  const [availability, setAvailability] = useState(null)
  const [preview, setPreview] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    getInterviewOptions()
      .then((d) => setOptions(d))
      .catch(() => setError('Could not load interview options.'))
    getInterviewContextResumes()
      .then((d) => setResumes(d.resumes || []))
      .catch(() => {})
    getInterviewContextAssessments()
      .then((d) => setAssessments(d.assessments || []))
      .catch(() => {})
  }, [])

  const selectedResume = resumes.find((r) => r.id === resumeId) || null
  const selectedAssessment = assessments.find((a) => a.id === assessmentId) || null

  useEffect(() => {
    let active = true
    const timer = setTimeout(() => {
      getInterviewAvailability({
        interview_type: interviewType,
        role_id: roleId || null,
        company_id: companyId || null,
        skills: selectedWeakSkills,
        difficulty,
        question_count: Number(questionCount),
      })
        .then((res) => { if (active) setAvailability(res) })
        .catch(() => { if (active) setAvailability(null) })
    }, 200)
    return () => { active = false; clearTimeout(timer) }
  }, [interviewType, roleId, companyId, selectedWeakSkills, difficulty, questionCount])

  const buildPayload = () => {
    let projDesc = projectDescription.trim() || null
    if (selectedResume && selectedProjectId) {
      const pr = (selectedResume.projects || []).find((p) => p.id === selectedProjectId)
      if (pr) {
        projDesc = `${pr.name}: ${pr.description} (Tech: ${(pr.technologies || []).join(', ')})`
      }
    }
    return {
      interview_type: interviewType,
      role_id: roleId || null,
      company_id: companyId || null,
      resume_id: resumeId || null,
      skill_gap_analysis_id: searchParams.get('analysis_id') || null,
      roadmap_id: searchParams.get('roadmap_id') || null,
      source_assessment_id: assessmentId || null,
      skills: selectedWeakSkills,
      project_description: projDesc,
      difficulty,
      experience_level: experienceLevel,
      interaction_mode: interactionMode,
      feedback_mode: feedbackMode,
      question_count: Number(questionCount),
      is_timed: isTimed,
      duration_minutes: isTimed ? Number(durationMinutes) : null,
      ai_enabled: aiEnabled,
      ai_consent: aiConsent,
      allow_partial_count: true,
    }
  }

  async function handlePreview() {
    setError('')
    setLoading(true)
    try {
      const res = await previewInterview(buildPayload())
      setPreview(res)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Preview failed.')
    } finally {
      setLoading(false)
    }
  }

  async function handleStart() {
    setError('')
    setLoading(true)
    try {
      const created = await generateInterview(buildPayload())
      await startInterview(created.id)
      navigate(`/mock-interviews/${created.id}`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not start interview.')
    } finally {
      setLoading(false)
    }
  }

  function toggleWeakSkill(name) {
    setSelectedWeakSkills((prev) =>
      prev.includes(name) ? prev.filter((s) => s !== name) : [...prev, name]
    )
  }

  return (
    <AppLayout title="Create Mock Interview">
      <div className="mx-auto max-w-4xl space-y-6">
        <div>
          <button
            type="button"
            onClick={() => navigate(ROUTES.MOCK_INTERVIEWS)}
            className="inline-flex items-center gap-1.5 text-sm text-[var(--to-text-muted)] hover:text-[var(--to-text)]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Mock Interviews
          </button>
          <h1 className="mt-2 font-display text-2xl font-bold text-[var(--to-text)]">Configure Mock Interview</h1>
          <p className="mt-1 text-sm text-[var(--to-text-muted)]">
            Personalize with your resume, projects, or previous assessments, and optionally enable AI rubric evaluation.
          </p>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        <div className="space-y-5 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="iv-type" className="block text-sm font-semibold text-[var(--to-text)]">Interview mode</label>
              <select
                id="iv-type"
                value={interviewType}
                onChange={(e) => { setInterviewType(e.target.value); setPreview(null) }}
                className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
              >
                {(options.modes.length ? options.modes : [
                  { id: 'technical', label: 'Technical Interview' },
                  { id: 'behavioral', label: 'HR & Behavioral' },
                  { id: 'resume', label: 'Resume-Based' },
                  { id: 'project', label: 'Project Discussion' },
                  { id: 'assessment', label: 'Assessment Follow-up' },
                  { id: 'role', label: 'Role-Specific' },
                  { id: 'company', label: 'Company Preparation' },
                  { id: 'skill_gap', label: 'Skill Gap Focused' },
                  { id: 'roadmap', label: 'Roadmap Practice' },
                  { id: 'mixed', label: 'Mixed Interview' },
                ]).map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="iv-role" className="block text-sm font-semibold text-[var(--to-text)]">Target role (optional)</label>
              <select
                id="iv-role"
                value={roleId}
                onChange={(e) => setRoleId(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
              >
                <option value="">Any role</option>
                {options.roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
              </select>
            </div>
          </div>

          {/* Resume-Based & Project Resume Selector */}
          {(interviewType === 'resume' || interviewType === 'project') && (
            <section className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)]/60 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="inline-flex items-center gap-2 text-sm font-semibold text-[var(--to-text)]">
                  <FileText className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                  Select an existing resume
                </h2>
                <Link
                  to={ROUTES.RESUME}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--to-primary)]/40 px-2.5 py-1 text-xs font-semibold text-[var(--to-primary)] hover:bg-[var(--to-primary)]/10"
                >
                  <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                  Upload / analyze new resume
                </Link>
              </div>
              {resumes.length === 0 ? (
                <p className="text-xs text-[var(--to-text-muted)]">
                  No uploaded resumes found. Click &ldquo;Upload / analyze new resume&rdquo; to add one first.
                </p>
              ) : (
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {resumes.map((r) => {
                    const active = r.id === resumeId
                    return (
                      <button
                        key={r.id}
                        type="button"
                        onClick={() => { setResumeId(r.id); setSelectedProjectId('') }}
                        className={`rounded-xl border p-3 text-left text-xs transition ${
                          active
                            ? 'border-[var(--to-primary)] bg-[var(--to-primary)]/10'
                            : 'border-[var(--to-border)] bg-[var(--to-surface)] hover:border-[var(--to-primary)]/40'
                        }`}
                      >
                        <p className="truncate font-semibold text-[var(--to-text)]">{r.file_name}</p>
                        <p className="mt-0.5 text-[var(--to-text-muted)] capitalize">
                          {r.status} · {r.skill_count} skills · {r.project_count} projects
                        </p>
                      </button>
                    )
                  })}
                </div>
              )}

              {selectedResume && selectedResume.projects?.length > 0 && (
                <div className="pt-2 space-y-1.5">
                  <p className="text-xs font-semibold text-[var(--to-text)]">Optional: focus on a specific project</p>
                  <div className="flex flex-wrap gap-2">
                    {selectedResume.projects.map((p) => (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => setSelectedProjectId((cur) => (cur === p.id ? '' : p.id))}
                        className={`rounded-full border px-3 py-1 text-xs font-medium ${
                          selectedProjectId === p.id
                            ? 'border-[var(--to-primary)] bg-[var(--to-primary)] text-white'
                            : 'border-[var(--to-border)] text-[var(--to-text-muted)]'
                        }`}
                      >
                        {p.name}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {selectedResume && (
                <p className="text-[11px] text-[var(--to-text-muted)]">
                  Privacy: Contact details (email, phone, address) are automatically excluded from interview context.
                </p>
              )}
            </section>
          )}

          {/* Assessment-Based Selector */}
          {interviewType === 'assessment' && (
            <section className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)]/60 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="inline-flex items-center gap-2 text-sm font-semibold text-[var(--to-text)]">
                  <ClipboardCheck className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                  Select a completed practice assessment
                </h2>
                <Link to={ROUTES.PRACTICE_TESTS_CREATE} className="text-xs font-semibold text-[var(--to-primary)] hover:underline">
                  Start practice test
                </Link>
              </div>
              {assessments.length === 0 ? (
                <p className="text-xs text-[var(--to-text-muted)]">
                  You have not completed a practice assessment yet. Complete one to target your weak concepts.
                </p>
              ) : (
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {assessments.map((a) => {
                    const active = a.id === assessmentId
                    return (
                      <button
                        key={a.id}
                        type="button"
                        onClick={() => {
                          setAssessmentId(a.id)
                          setSelectedWeakSkills((a.weak_skills || []).map((w) => w.skill_name))
                        }}
                        className={`rounded-xl border p-3 text-left text-xs transition ${
                          active
                            ? 'border-[var(--to-primary)] bg-[var(--to-primary)]/10'
                            : 'border-[var(--to-border)] bg-[var(--to-surface)] hover:border-[var(--to-primary)]/40'
                        }`}
                      >
                        <p className="truncate font-semibold text-[var(--to-text)]">{a.title}</p>
                        <p className="mt-0.5 text-[var(--to-text-muted)]">
                          Score: <strong>{a.score ?? 0}%</strong> · {a.correct_answers}/{a.total_questions} correct ·{' '}
                          <span className="capitalize">{a.difficulty}</span>
                        </p>
                      </button>
                    )
                  })}
                </div>
              )}
              {selectedAssessment && (selectedAssessment.weak_skills || []).length > 0 && (
                <div className="space-y-1.5 pt-1">
                  <p className="text-xs font-semibold text-[var(--to-text)]">Weak skills to focus on:</p>
                  <div className="flex flex-wrap gap-2">
                    {selectedAssessment.weak_skills.map((w) => (
                      <button
                        key={w.skill_name}
                        type="button"
                        onClick={() => toggleWeakSkill(w.skill_name)}
                        className={`rounded-full border px-3 py-1 text-xs font-medium ${
                          selectedWeakSkills.includes(w.skill_name)
                            ? 'border-[var(--to-primary)] bg-[var(--to-primary)] text-white'
                            : 'border-[var(--to-border)] text-[var(--to-text-muted)]'
                        }`}
                      >
                        {w.skill_name} ({w.score_percentage}%)
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </section>
          )}

          {interviewType === 'company' && (
            <div>
              <label htmlFor="iv-company" className="block text-sm font-semibold text-[var(--to-text)]">Target company</label>
              <select
                id="iv-company"
                value={companyId}
                onChange={(e) => setCompanyId(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
              >
                <option value="">Select company</option>
                {options.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
          )}

          {interviewType === 'project' && !selectedProjectId && (
            <div>
              <label htmlFor="iv-proj" className="block text-sm font-semibold text-[var(--to-text)]">Or describe a project manually</label>
              <textarea
                id="iv-proj"
                rows={3}
                value={projectDescription}
                onChange={(e) => setProjectDescription(e.target.value)}
                placeholder="Briefly describe your project architecture, stack, and goals..."
                className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-sm text-[var(--to-text)]"
              />
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="iv-count" className="block text-sm font-semibold text-[var(--to-text)]">Questions</label>
              <select id="iv-count" value={questionCount} onChange={(e) => setQuestionCount(Number(e.target.value))} className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]">
                {[3, 5, 7, 10, 15, 20].map((n) => <option key={n} value={n}>{n} questions</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="iv-diff" className="block text-sm font-semibold text-[var(--to-text)]">Difficulty</label>
              <select id="iv-diff" value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]">
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
                <option value="mixed">Mixed</option>
                <option value="adaptive">Adaptive</option>
              </select>
            </div>
            <div>
              <label htmlFor="iv-exp" className="block text-sm font-semibold text-[var(--to-text)]">Experience</label>
              <select id="iv-exp" value={experienceLevel} onChange={(e) => setExperienceLevel(e.target.value)} className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]">
                <option value="student">Student</option>
                <option value="fresher">Fresher</option>
                <option value="junior">Junior</option>
                <option value="intermediate">Intermediate</option>
              </select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="iv-mode" className="block text-sm font-semibold text-[var(--to-text)]">Interaction mode</label>
              <select id="iv-mode" value={interactionMode} onChange={(e) => setInteractionMode(e.target.value)} className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]">
                <option value="text">Text only</option>
                <option value="hybrid">Text + Voice (recommended)</option>
                <option value="voice">Voice-first (with text fallback)</option>
              </select>
            </div>
            <div>
              <label htmlFor="iv-fb" className="block text-sm font-semibold text-[var(--to-text)]">Feedback mode</label>
              <select id="iv-fb" value={feedbackMode} onChange={(e) => setFeedbackMode(e.target.value)} className="mt-1.5 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]">
                <option value="practice">Practice mode (feedback after each turn)</option>
                <option value="simulation">Realistic simulation (feedback at end)</option>
              </select>
            </div>
          </div>

          <label className="flex items-start gap-3 rounded-xl border border-[var(--to-border)] p-3.5 text-sm">
            <input type="checkbox" checked={isTimed} onChange={(e) => setIsTimed(e.target.checked)} className="mt-0.5" />
            <span>
              <span className="font-semibold text-[var(--to-text)]">Timed interview</span>
              <span className="block text-xs text-[var(--to-text-muted)]">Server-authoritative countdown surviving page refresh.</span>
            </span>
          </label>
          {isTimed && (
            <select value={durationMinutes} onChange={(e) => setDurationMinutes(Number(e.target.value))} aria-label="Duration minutes" className="w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]">
              {[5, 10, 15, 20, 30, 45, 60].map((m) => <option key={m} value={m}>{m} minutes</option>)}
            </select>
          )}

          {availability && (
            <div className={`rounded-xl border p-3.5 text-xs ${availability.insufficient_inventory ? 'border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-300' : 'border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-500/10 dark:text-emerald-300'}`}>
              <strong>{availability.max_supported_count} matching open-ended question(s) available</strong>{' '}
              (Easy: {availability.available_easy} · Medium: {availability.available_medium} · Hard: {availability.available_hard} · Unseen: {availability.available_unseen})
            </div>
          )}

          {/* Prominent AI Interview Intelligence section */}
          <div className="rounded-xl border border-[var(--to-primary)]/35 bg-[var(--to-primary)]/5 p-4 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--to-text)]">
                <Sparkles className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                AI Interview Intelligence
              </span>
              <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${aiEnabled && aiConsent ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300' : 'bg-gray-200 text-gray-700 dark:bg-white/10 dark:text-gray-300'}`}>
                {aiEnabled && aiConsent ? 'AI Evaluation Enabled' : 'Self-Review Mode'}
              </span>
            </div>
            <label className="flex items-start gap-3 text-sm">
              <input type="checkbox" checked={aiEnabled} onChange={(e) => { setAiEnabled(e.target.checked); if (!e.target.checked) setAiConsent(false) }} className="mt-0.5" />
              <span>
                <span className="font-semibold text-[var(--to-text)]">Optional AI rubric evaluation & dynamic follow-ups</span>
                <span className="block text-xs text-[var(--to-text-muted)]">
                  {aiEnabled
                    ? 'Evaluates technical correctness, concept coverage, reasoning, relevance, and clarity with Groq.'
                    : 'Your responses will be saved for self-review. AI performance scores will not be generated.'}
                </span>
              </span>
            </label>
            {aiEnabled && (
              <label className="flex items-start gap-2.5 pl-6 text-xs text-[var(--to-text)]">
                <input type="checkbox" checked={aiConsent} onChange={(e) => setAiConsent(e.target.checked)} className="mt-0.5" />
                <span>I consent to sending my submitted interview answers (no raw audio or contact info) for AI rubric evaluation.</span>
              </label>
            )}
          </div>

          <div className="flex flex-wrap gap-3">
            <button type="button" onClick={handlePreview} disabled={loading} className="rounded-xl border border-[var(--to-border)] px-4 py-2.5 text-sm font-semibold text-[var(--to-text)]">
              Preview setup
            </button>
            <button type="button" onClick={handleStart} disabled={loading || (aiEnabled && !aiConsent)} className="rounded-xl bg-[var(--to-primary)] px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-60">
              {loading ? 'Preparing...' : 'Start interview'}
            </button>
          </div>
        </div>

        {preview && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-[var(--to-text)]">{preview.title}</h2>
              <span className="rounded-full bg-[var(--to-primary)]/10 px-2.5 py-0.5 text-xs font-semibold text-[var(--to-primary)]">
                {preview.planned_question_count} / {preview.requested_question_count} available
              </span>
            </div>
            <ul className="space-y-1 text-xs text-[var(--to-text-muted)]">
              {preview.instructions.map((ins, i) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--to-primary)]" aria-hidden="true" />
                  <span>{ins}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </AppLayout>
  )
}
