import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, CheckCircle2, Sparkles } from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  generateAssessment,
  getAssessmentAvailability,
  getAssessmentOptions,
  previewAssessment,
  startAssessment,
} from '../services/assessmentService.js'

const COUNTS = [5, 10, 15, 20, 25, 30, 50]
const DIFFICULTIES = [
  { id: 'easy', label: 'Easy' },
  { id: 'medium', label: 'Medium' },
  { id: 'hard', label: 'Hard' },
  { id: 'mixed', label: 'Mixed' },
  { id: 'adaptive', label: 'Adaptive' },
]
const TIMES = [5, 10, 15, 20, 30, 45, 60, 90]

export default function CreateAssessment() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [options, setOptions] = useState({ skills: [], topics: [], roles: [], companies: [], modes: [] })
  const [mode, setMode] = useState(searchParams.get('mode') || 'skill')
  const [selectedSkills, setSelectedSkills] = useState(() => {
    const sk = searchParams.get('skill')
    return sk ? [sk] : []
  })
  const [roleId, setRoleId] = useState('')
  const [companyId, setCompanyId] = useState('')
  const [questionCount, setQuestionCount] = useState(10)
  const [difficulty, setDifficulty] = useState('mixed')
  const [isTimed, setIsTimed] = useState(false)
  const [timeMinutes, setTimeMinutes] = useState(15)
  const [negativeMarking, setNegativeMarking] = useState(false)
  const [aiEnabled, setAiEnabled] = useState(false)
  const [aiConsent, setAiConsent] = useState(false)
  const [allowPartial, setAllowPartial] = useState(false)

  const [availability, setAvailability] = useState(null)
  const [preview, setPreview] = useState(null)
  const [loading, setLoading] = useState(false)
  const [starting, setStarting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    getAssessmentOptions()
      .then((data) => setOptions(data))
      .catch(() => setError('Failed to load assessment options.'))
  }, [])

  useEffect(() => {
    let active = true
    const hasFilter =
      selectedSkills.length > 0 ||
      Boolean(roleId) ||
      mode === 'skill_gap' ||
      mode === 'roadmap'
    if (!hasFilter) {
      setAvailability(null)
      return undefined
    }
    const timer = setTimeout(() => {
      getAssessmentAvailability({
        assessment_mode: mode,
        role_id: roleId || null,
        company_id: companyId || null,
        skill_gap_analysis_id: searchParams.get('analysis_id') || null,
        roadmap_id: searchParams.get('roadmap_id') || null,
        roadmap_topic_id: searchParams.get('topic_id') || null,
        skills: selectedSkills,
        question_count: Number(questionCount),
        difficulty,
      })
        .then((res) => { if (active) setAvailability(res) })
        .catch(() => { if (active) setAvailability(null) })
    }, 200)
    return () => { active = false; clearTimeout(timer) }
  }, [mode, roleId, companyId, selectedSkills, questionCount, difficulty, searchParams])

  const buildPayload = (partialOverride = allowPartial) => ({
    assessment_mode: mode,
    role_id: roleId || null,
    company_id: companyId || null,
    skill_gap_analysis_id: searchParams.get('analysis_id') || null,
    roadmap_id: searchParams.get('roadmap_id') || null,
    roadmap_topic_id: searchParams.get('topic_id') || null,
    skills: selectedSkills,
    question_count: Number(questionCount),
    difficulty,
    is_timed: isTimed,
    time_limit_minutes: isTimed ? Number(timeMinutes) : null,
    negative_marking_enabled: negativeMarking,
    negative_mark_penalty: negativeMarking ? 0.25 : 0,
    ai_generation_enabled: aiEnabled,
    ai_consent: aiConsent,
    allow_partial_count: partialOverride,
  })

  async function handlePreview() {
    setError('')
    setLoading(true)
    try {
      const data = await previewAssessment(buildPayload())
      setPreview(data)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not preview assessment.')
    } finally {
      setLoading(false)
    }
  }

  async function handleStart(partialOverride = allowPartial) {
    setError('')
    setStarting(true)
    try {
      const created = await generateAssessment(buildPayload(partialOverride))
      await startAssessment(created.id)
      navigate(`/practice-tests/${created.id}`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not create assessment.')
    } finally {
      setStarting(false)
    }
  }

  function toggleSkill(sk) {
    setSelectedSkills((prev) =>
      prev.includes(sk) ? prev.filter((item) => item !== sk) : [...prev, sk]
    )
    setPreview(null)
  }

  return (
    <AppLayout title="Create Practice Test">
      <div className="mx-auto max-w-4xl space-y-6">
        <div>
          <button
            type="button"
            onClick={() => navigate(ROUTES.PRACTICE_TESTS)}
            className="inline-flex items-center gap-1.5 text-sm text-[var(--to-text-muted)] hover:text-[var(--to-text)]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Practice Tests
          </button>
          <h1 className="mt-2 font-display text-2xl font-bold text-[var(--to-text)]">Configure Practice Test</h1>
          <p className="mt-1 text-sm text-[var(--to-text-muted)]">
            Choose your focus area, difficulty, and timing. Curated assessments work fully without AI.
          </p>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        <div className="space-y-6 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          {/* Mode */}
          <div>
            <label htmlFor="assessment-mode" className="block text-sm font-semibold text-[var(--to-text)]">
              1. Assessment mode
            </label>
            <select
              id="assessment-mode"
              value={mode}
              onChange={(e) => { setMode(e.target.value); setPreview(null) }}
              className="mt-2 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
            >
              {(options.modes.length ? options.modes : [
                { id: 'skill', label: 'Skill Practice' },
                { id: 'role', label: 'Role-Based Assessment' },
                { id: 'skill_gap', label: 'Personalized Skill Gap' },
                { id: 'company', label: 'Company Preparation' },
                { id: 'mixed', label: 'Mixed Practice' },
              ]).map((m) => (
                <option key={m.id} value={m.id}>{m.label}</option>
              ))}
            </select>
          </div>

          {/* Role / Company */}
          {(mode === 'role' || mode === 'company') && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="role-select" className="block text-sm font-semibold text-[var(--to-text)]">Target career role</label>
                <select
                  id="role-select"
                  value={roleId}
                  onChange={(e) => { setRoleId(e.target.value); setPreview(null) }}
                  className="mt-2 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
                >
                  <option value="">Select a role</option>
                  {options.roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
                </select>
              </div>
              {mode === 'company' && (
                <div>
                  <label htmlFor="company-select" className="block text-sm font-semibold text-[var(--to-text)]">Target company</label>
                  <select
                    id="company-select"
                    value={companyId}
                    onChange={(e) => { setCompanyId(e.target.value); setPreview(null) }}
                    className="mt-2 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
                  >
                    <option value="">Select a company</option>
                    {options.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
              )}
            </div>
          )}

          {/* Skills selector */}
          {(mode === 'skill' || mode === 'mixed' || mode === 'topic') && (
            <div>
              <p className="text-sm font-semibold text-[var(--to-text)]">
                2. Select skills {selectedSkills.length > 0 && `(${selectedSkills.length} selected)`}
              </p>
              <div className="mt-2 flex max-h-48 flex-wrap gap-2 overflow-y-auto rounded-xl border border-[var(--to-border)] p-3">
                {options.skills.map((sk) => {
                  const active = selectedSkills.includes(sk)
                  return (
                    <button
                      key={sk}
                      type="button"
                      onClick={() => toggleSkill(sk)}
                      className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                        active
                          ? 'border-[var(--to-primary)] bg-[var(--to-primary)] text-white'
                          : 'border-[var(--to-border)] bg-[var(--to-bg)] text-[var(--to-text-muted)] hover:text-[var(--to-text)]'
                      }`}
                    >
                      {sk}
                    </button>
                  )
                })}
              </div>
            </div>
          )}

          {/* Count & Difficulty */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="question-count" className="block text-sm font-semibold text-[var(--to-text)]">Question count</label>
              <select
                id="question-count"
                value={questionCount}
                onChange={(e) => { setQuestionCount(Number(e.target.value)); setPreview(null) }}
                className="mt-2 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
              >
                {COUNTS.map((c) => <option key={c} value={c}>{c} questions</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="difficulty-mode" className="block text-sm font-semibold text-[var(--to-text)]">Difficulty</label>
              <select
                id="difficulty-mode"
                value={difficulty}
                onChange={(e) => { setDifficulty(e.target.value); setPreview(null) }}
                className="mt-2 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
              >
                {DIFFICULTIES.map((d) => <option key={d.id} value={d.id}>{d.label}</option>)}
              </select>
            </div>
          </div>

          {/* Timing & Negative Marking */}
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="flex items-start gap-3 rounded-xl border border-[var(--to-border)] p-3.5 text-sm">
              <input type="checkbox" checked={isTimed} onChange={(e) => setIsTimed(e.target.checked)} className="mt-0.5" />
              <span>
                <span className="font-semibold text-[var(--to-text)]">Timed examination</span>
                <span className="block text-xs text-[var(--to-text-muted)]">Server-authoritative countdown with auto-submit.</span>
              </span>
            </label>
            <label className="flex items-start gap-3 rounded-xl border border-[var(--to-border)] p-3.5 text-sm">
              <input type="checkbox" checked={negativeMarking} onChange={(e) => setNegativeMarking(e.target.checked)} className="mt-0.5" />
              <span>
                <span className="font-semibold text-[var(--to-text)]">Enable negative marking (-0.25)</span>
                <span className="block text-xs text-[var(--to-text-muted)]">Disabled by default. Applies only to incorrect answers.</span>
              </span>
            </label>
          </div>

          {isTimed && (
            <div>
              <label htmlFor="time-limit" className="block text-sm font-semibold text-[var(--to-text)]">Time limit (minutes)</label>
              <select
                id="time-limit"
                value={timeMinutes}
                onChange={(e) => setTimeMinutes(Number(e.target.value))}
                className="mt-2 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2.5 text-sm text-[var(--to-text)]"
              >
                {TIMES.map((m) => <option key={m} value={m}>{m} minutes</option>)}
              </select>
            </div>
          )}

          {/* Live Availability Indicator */}
          {availability && (
            <div className={`rounded-xl border p-3.5 text-xs ${availability.insufficient_inventory ? 'border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-300' : 'border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-500/10 dark:text-emerald-300'}`}>
              <strong>{availability.max_supported_count} matching question(s) available</strong>{' '}
              (Easy: {availability.available_easy} · Medium: {availability.available_medium} · Hard: {availability.available_hard} · Unseen: {availability.available_unseen})
              {availability.insufficient_inventory && (
                <span className="mt-1 block">
                  Requested {questionCount} exceeds available matching questions. Reduce count, switch to Mixed difficulty, or select additional skills.
                </span>
              )}
            </div>
          )}

          {/* Optional AI consent */}
          <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface-elevated)]/50 p-4">
            <label className="flex items-start gap-3 text-sm">
              <input type="checkbox" checked={aiEnabled} onChange={(e) => { setAiEnabled(e.target.checked); if (!e.target.checked) setAiConsent(false) }} className="mt-0.5" />
              <span>
                <span className="inline-flex items-center gap-1.5 font-semibold text-[var(--to-text)]">
                  <Sparkles className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                  Optional AI-generated questions (disabled by default)
                </span>
                <span className="block text-xs text-[var(--to-text-muted)]">
                  Falls back cleanly to curated questions if AI is unavailable.
                </span>
              </span>
            </label>
            {aiEnabled && (
              <label className="mt-3 flex items-start gap-2.5 pl-6 text-xs text-[var(--to-text)]">
                <input type="checkbox" checked={aiConsent} onChange={(e) => setAiConsent(e.target.checked)} className="mt-0.5" />
                <span>I consent to sending only the selected skills/topics (no PII or resume) to the AI provider to supplement questions.</span>
              </label>
            )}
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={handlePreview}
              disabled={loading}
              className="rounded-xl border border-[var(--to-border)] px-4 py-2.5 text-sm font-semibold text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)] disabled:opacity-60"
            >
              {loading ? 'Checking inventory...' : 'Preview assessment'}
            </button>
            <button
              type="button"
              onClick={() => handleStart(allowPartial)}
              disabled={starting || (aiEnabled && !aiConsent)}
              className="rounded-xl bg-[var(--to-primary)] px-5 py-2.5 text-sm font-semibold text-white hover:opacity-95 disabled:opacity-60"
            >
              {starting ? 'Starting...' : 'Start assessment'}
            </button>
          </div>
        </div>

        {/* Preview card */}
        {preview && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-[var(--to-text)]">{preview.title}</h2>
              <span className="rounded-full bg-[var(--to-primary)]/10 px-3 py-1 text-xs font-semibold text-[var(--to-primary)]">
                {preview.planned_question_count} / {preview.requested_question_count} questions available
              </span>
            </div>

            {preview.insufficient_inventory && (
              <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-300">
                <p className="flex items-center gap-2 font-semibold">
                  <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                  Insufficient matching inventory
                </p>
                <p className="mt-1 text-xs">
                  Only {preview.available_question_count} distinct question(s) match this filter.
                </p>
                {preview.available_question_count > 0 && (
                  <button
                    type="button"
                    onClick={() => { setAllowPartial(true); handleStart(true) }}
                    className="mt-3 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700"
                  >
                    Start with {preview.available_question_count} available question(s)
                  </button>
                )}
              </div>
            )}

            <ul className="space-y-1.5 text-xs text-[var(--to-text-muted)]">
              {preview.instructions.map((ins, idx) => (
                <li key={idx} className="flex items-start gap-2">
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
