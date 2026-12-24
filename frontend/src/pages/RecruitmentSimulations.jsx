import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, CheckCircle2, Layers, Play, Plus, XCircle } from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  abandonSimulation,
  createSimulation,
  getInterviewOptions,
  getSimulationTemplates,
  listSimulations,
  startSimulationRound,
} from '../services/interviewService.js'

export default function RecruitmentSimulations() {
  const navigate = useNavigate()
  const [simulations, setSimulations] = useState([])
  const [templates, setTemplates] = useState([])
  const [options, setOptions] = useState({ roles: [], companies: [] })
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')

  const [roleId, setRoleId] = useState('')
  const [companyId, setCompanyId] = useState('')
  const [difficulty, setDifficulty] = useState('mixed')
  const [feedbackMode, setFeedbackMode] = useState('simulation')
  const [aiEnabled, setAiEnabled] = useState(false)
  const [aiConsent, setAiConsent] = useState(false)
  const [selectedRounds, setSelectedRounds] = useState([
    'technical_fundamentals',
    'project_resume',
    'hr_behavioral',
  ])

  const loadAll = useCallback(async () => {
    setLoading(true)
    try {
      const [simRes, tplRes, optRes] = await Promise.all([
        listSimulations(),
        getSimulationTemplates(),
        getInterviewOptions(),
      ])
      setSimulations(simRes.simulations || [])
      setTemplates(tplRes.templates || [])
      setOptions({ roles: optRes.roles || [], companies: optRes.companies || [] })
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load simulations.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  function toggleRound(rtype) {
    setSelectedRounds((prev) =>
      prev.includes(rtype) ? prev.filter((x) => x !== rtype) : [...prev, rtype]
    )
  }

  async function handleCreate(e) {
    e.preventDefault()
    if (selectedRounds.length === 0) {
      setError('Select at least one interview round.')
      return
    }
    setCreating(true)
    setError('')
    try {
      await createSimulation({
        role_id: roleId || null,
        company_id: companyId || null,
        difficulty,
        feedback_mode: feedbackMode,
        ai_enabled: aiEnabled,
        ai_consent: aiConsent,
        rounds: selectedRounds.map((rt) => {
          const t = templates.find((x) => x.round_type === rt)
          return {
            round_type: rt,
            title: t?.title || rt,
            duration_minutes: t?.duration_minutes || 15,
            question_count: t?.question_count || 4,
          }
        }),
      })
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not create simulation.')
    } finally {
      setCreating(false)
    }
  }

  async function handleStartRound(simId, roundId) {
    try {
      const res = await startSimulationRound(simId, roundId)
      navigate(ROUTES.MOCK_INTERVIEWS_SESSION.replace(':id', res.interview_id))
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not start simulation round.')
    }
  }

  async function handleAbandon(simId) {
    try {
      await abandonSimulation(simId)
      loadAll()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not abandon simulation.')
    }
  }

  return (
    <AppLayout title="Full Recruitment Simulation">
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <Link to={ROUTES.MOCK_INTERVIEWS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Mock Interviews
          </Link>
          <h1 className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">Full Recruitment Simulation</h1>
          <p className="text-sm text-[var(--to-text-muted)]">
            Practice a realistic multi-round hiring journey with independent timers, rubrics, and an aggregate mock readiness summary.
          </p>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        {/* Builder */}
        <form onSubmit={handleCreate} className="space-y-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-[var(--to-text)]">
            <Plus className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
            Configure New Simulation
          </h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <select value={roleId} onChange={(e) => setRoleId(e.target.value)} aria-label="Target role" className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2 text-xs text-[var(--to-text)]">
              <option value="">Any career role</option>
              {options.roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
            <select value={companyId} onChange={(e) => setCompanyId(e.target.value)} aria-label="Target company" className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2 text-xs text-[var(--to-text)]">
              <option value="">General (no company)</option>
              {options.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} aria-label="Difficulty" className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2 text-xs text-[var(--to-text)]">
              <option value="mixed">Mixed difficulty</option>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
            <select value={feedbackMode} onChange={(e) => setFeedbackMode(e.target.value)} aria-label="Feedback mode" className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-2 text-xs text-[var(--to-text)]">
              <option value="simulation">Simulation (strict, no hints)</option>
              <option value="practice">Practice (inline feedback)</option>
            </select>
          </div>

          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {templates.map((t) => {
              const active = selectedRounds.includes(t.round_type)
              return (
                <button
                  key={t.round_type}
                  type="button"
                  onClick={() => toggleRound(t.round_type)}
                  className={`rounded-xl border px-3 py-2.5 text-left text-xs transition ${
                    active
                      ? 'border-[var(--to-primary)] bg-[var(--to-primary)]/10 text-[var(--to-text)]'
                      : 'border-[var(--to-border)] bg-[var(--to-bg)] text-[var(--to-text-muted)]'
                  }`}
                >
                  <p className="font-semibold">{t.title}</p>
                  <p className="mt-0.5 text-[11px] opacity-80">{t.question_count} questions · {t.duration_minutes} min</p>
                </button>
              )
            })}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--to-border)] pt-3">
            <div className="flex flex-wrap items-center gap-4 text-xs text-[var(--to-text)]">
              <label className="inline-flex items-center gap-1.5">
                <input type="checkbox" checked={aiEnabled} onChange={(e) => { setAiEnabled(e.target.checked); if (!e.target.checked) setAiConsent(false) }} />
                Enable AI Evaluation
              </label>
              {aiEnabled && (
                <label className="inline-flex items-center gap-1.5 text-amber-700 dark:text-amber-300">
                  <input type="checkbox" checked={aiConsent} onChange={(e) => setAiConsent(e.target.checked)} />
                  I consent to sending my answers to Groq for evaluation
                </label>
              )}
            </div>
            <button
              type="submit"
              disabled={creating || selectedRounds.length === 0 || (aiEnabled && !aiConsent)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50"
            >
              <Layers className="h-3.5 w-3.5" aria-hidden="true" />
              {creating ? 'Creating...' : `Create Simulation (${selectedRounds.length} rounds)`}
            </button>
          </div>
        </form>

        {/* List */}
        {!loading && simulations.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[var(--to-border)] bg-[var(--to-surface)] p-10 text-center text-sm text-[var(--to-text-muted)]">
            No multi-round simulations yet. Configure one above to start your recruitment journey.
          </div>
        ) : (
          <div className="space-y-4">
            {simulations.map((sim) => (
              <div key={sim.id} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-semibold text-[var(--to-text)]">{sim.title}</h3>
                    <p className="text-xs text-[var(--to-text-muted)] capitalize">
                      {sim.status} · {sim.completed_rounds}/{sim.total_rounds} rounds completed · {sim.feedback_mode}
                      {sim.overall_score != null && ` · Overall: ${sim.overall_score}/10 (${sim.readiness_band})`}
                    </p>
                  </div>
                  {sim.status !== 'abandoned' && sim.status !== 'completed' && (
                    <button
                      type="button"
                      onClick={() => handleAbandon(sim.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-red-300 px-2.5 py-1 text-xs text-red-600 hover:bg-red-50 dark:border-red-500/40 dark:text-red-300"
                    >
                      <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                      Abandon
                    </button>
                  )}
                </div>
                <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">{sim.readiness_note}</p>
                <div className="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                  {sim.rounds.map((r) => (
                    <div key={r.id} className="flex flex-col justify-between rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                      <div>
                        <p className="text-[11px] font-medium text-[var(--to-text-muted)]">Round {r.round_order}</p>
                        <p className="text-xs font-semibold text-[var(--to-text)]">{r.title}</p>
                        <p className="mt-0.5 text-[11px] capitalize text-[var(--to-text-muted)]">
                          {r.status} · {r.question_count} Qs · {r.duration_minutes}m
                          {r.round_score != null && ` · ${r.round_score}/10`}
                        </p>
                      </div>
                      <div className="mt-3">
                        {r.status === 'completed' && r.interview_id ? (
                          <Link
                            to={ROUTES.MOCK_INTERVIEWS_REPORT.replace(':id', r.interview_id)}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-600 dark:text-emerald-400"
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                            View report
                          </Link>
                        ) : sim.status !== 'abandoned' ? (
                          <button
                            type="button"
                            onClick={() => handleStartRound(sim.id, r.id)}
                            className="inline-flex items-center gap-1 rounded-lg bg-[var(--to-primary)] px-2.5 py-1 text-xs font-semibold text-white hover:opacity-90"
                          >
                            <Play className="h-3 w-3" aria-hidden="true" />
                            {r.interview_id ? 'Resume round' : 'Start round'}
                          </button>
                        ) : null}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  )
}
