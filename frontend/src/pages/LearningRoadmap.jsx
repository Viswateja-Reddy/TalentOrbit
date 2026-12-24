import { useEffect, useMemo, useState } from 'react'
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Calendar as CalendarIcon,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  ExternalLink,
  Flag,
  History,
  List,
  Pause,
  Play,
  RefreshCw,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import Badge from '../components/common/Badge.jsx'
import Button from '../components/common/Button.jsx'
import Spinner from '../components/common/Spinner.jsx'
import Toast from '../components/common/Toast.jsx'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  applyRoadmapAdaptation,
  deleteRoadmap,
  generateRoadmap,
  getActiveRoadmap,
  getRoadmapDetail,
  getRoadmapOptions,
  listRoadmaps,
  pauseRoadmap,
  previewRoadmap,
  previewRoadmapAdaptation,
  resumeRoadmap,
  retryRoadmapEnrichment,
  updateRoadmapTask,
} from '../services/roadmapService.js'

const WEEKDAYS = [
  { id: 'monday', label: 'Mon' },
  { id: 'tuesday', label: 'Tue' },
  { id: 'wednesday', label: 'Wed' },
  { id: 'thursday', label: 'Thu' },
  { id: 'friday', label: 'Fri' },
  { id: 'saturday', label: 'Sat' },
  { id: 'sunday', label: 'Sun' },
]

const DURATION_PRESETS = [2, 4, 6, 8, 12, 16, 24]
const DAILY_PRESETS = [30, 60, 90, 120, 180, 240]

function localTodayISO() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

export default function LearningRoadmap() {
  const [searchParams] = useSearchParams()
  const paramAnalysisId = searchParams.get('analysisId') || ''

  const [options, setOptions] = useState(null)
  const [roadmap, setRoadmap] = useState(null)
  const [history, setHistory] = useState([])
  const [mode, setMode] = useState('dashboard') // 'dashboard' | 'wizard' | 'history'
  const [viewTab, setViewTab] = useState('timeline') // 'timeline' | 'calendar'

  const [wizardStep, setWizardStep] = useState(1)
  const [analysisId, setAnalysisId] = useState(paramAnalysisId)
  const [startDate, setStartDate] = useState(localTodayISO())
  const [durationWeeks, setDurationWeeks] = useState(8)
  const [dailyMinutes, setDailyMinutes] = useState(120)
  const [studyDays, setStudyDays] = useState([
    'monday',
    'tuesday',
    'wednesday',
    'thursday',
    'friday',
  ])
  const [learningPace, setLearningPace] = useState('balanced')
  const [learningPreference, setLearningPreference] = useState('balanced')
  const [resourcePreference, setResourcePreference] = useState('free')
  const [includeAI, setIncludeAI] = useState(false)
  const [previewData, setPreviewData] = useState(null)

  const [expandedWeeks, setExpandedWeeks] = useState({})
  const [busyTaskId, setBusyTaskId] = useState(null)
  const [showAdaptModal, setShowAdaptModal] = useState(false)
  const [adaptDaily, setAdaptDaily] = useState(90)
  const [adaptWeeks, setAdaptWeeks] = useState(8)
  const [adaptReason, setAdaptReason] = useState('schedule_change')
  const [adaptPreview, setAdaptPreview] = useState(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState(null)

  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')

  useEffect(() => {
    document.title = 'Learning Roadmap — TalentOrbit'
    let active = true
    Promise.all([
      getRoadmapOptions(),
      getActiveRoadmap().catch(() => null),
      listRoadmaps().catch(() => []),
    ])
      .then(([opts, act, hist]) => {
        if (!active) return
        setOptions(opts)
        setHistory(Array.isArray(hist) ? hist : [])
        if (paramAnalysisId) {
          setAnalysisId(paramAnalysisId)
          setMode('wizard')
        } else if (act) {
          setRoadmap(act)
          setExpandedWeeks({ [act.current_week || 1]: true })
          setAdaptDaily(act.daily_minutes || 90)
          setAdaptWeeks(act.duration_weeks || 8)
        } else if (opts.analyses?.length) {
          setAnalysisId(opts.analyses[0].analysis_id)
        }
      })
      .catch(() => {
        if (active) setError('Unable to load learning roadmap data.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [paramAnalysisId])

  const liveCapacity = useMemo(() => {
    const days = studyDays.length * durationWeeks
    const totalMin = days * dailyMinutes
    return {
      days,
      hours: Math.round((totalMin / 60) * 10) / 10,
      weeklyHours: Math.round(((studyDays.length * dailyMinutes) / 60) * 10) / 10,
    }
  }, [studyDays, durationWeeks, dailyMinutes])

  function toggleWeekday(day) {
    setStudyDays((prev) =>
      prev.includes(day) ? prev.filter((d) => d !== day) : [...prev, day],
    )
  }

  async function handleOpenStep3() {
    if (!analysisId) {
      setError('Select a skill gap analysis first.')
      return
    }
    if (!studyDays.length) {
      setError('Select at least one study day.')
      return
    }
    setError('')
    setWizardStep(3)
    try {
      const pv = await previewRoadmap({
        analysis_id: analysisId,
        start_date: startDate,
        duration_weeks: durationWeeks,
        daily_minutes: dailyMinutes,
        study_days: studyDays,
        learning_pace: learningPace,
        learning_preference: learningPreference,
        resource_preference: resourcePreference,
        include_ai_enrichment: includeAI,
      })
      setPreviewData(pv)
    } catch {
      setPreviewData(null)
    }
  }

  async function handleGenerate() {
    if (!analysisId || !studyDays.length || submitting) return
    setSubmitting(true)
    setError('')
    try {
      const created = await generateRoadmap({
        analysis_id: analysisId,
        start_date: startDate,
        duration_weeks: durationWeeks,
        daily_minutes: dailyMinutes,
        study_days: studyDays,
        learning_pace: learningPace,
        learning_preference: learningPreference,
        resource_preference: resourcePreference,
        include_ai_enrichment: includeAI,
      })
      setRoadmap(created)
      setExpandedWeeks({ 1: true })
      setAdaptDaily(created.daily_minutes)
      setAdaptWeeks(created.duration_weeks)
      setMode('dashboard')
      setToast('Your personalized roadmap is ready.')
      listRoadmaps().then(setHistory).catch(() => {})
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not generate roadmap. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleToggleTask(task) {
    if (!roadmap || busyTaskId) return
    const nextStatus = task.status === 'completed' ? 'pending' : 'completed'
    setBusyTaskId(task.id)
    setError('')
    try {
      const updated = await updateRoadmapTask(roadmap.roadmap_id, task.id, {
        status: nextStatus,
      })
      setRoadmap(updated)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not update task status.')
    } finally {
      setBusyTaskId(null)
    }
  }

  async function handlePauseToggle() {
    if (!roadmap) return
    try {
      const updated =
        roadmap.status === 'paused'
          ? await resumeRoadmap(roadmap.roadmap_id)
          : await pauseRoadmap(roadmap.roadmap_id)
      setRoadmap(updated)
      setToast(updated.status === 'paused' ? 'Roadmap paused.' : 'Roadmap resumed.')
    } catch {
      setError('Could not update roadmap status.')
    }
  }

  async function handleAdaptPreview() {
    if (!roadmap) return
    try {
      const pv = await previewRoadmapAdaptation(roadmap.roadmap_id, {
        reason: adaptReason,
        daily_minutes: Number(adaptDaily),
        duration_weeks: Number(adaptWeeks),
      })
      setAdaptPreview(pv)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not preview adaptation.')
    }
  }

  async function handleApplyAdapt() {
    if (!roadmap) return
    setSubmitting(true)
    try {
      const updated = await applyRoadmapAdaptation(roadmap.roadmap_id, {
        reason: adaptReason,
        daily_minutes: Number(adaptDaily),
        duration_weeks: Number(adaptWeeks),
      })
      setRoadmap(updated)
      setShowAdaptModal(false)
      setAdaptPreview(null)
      setToast('Roadmap adapted. Completed tasks were preserved.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not apply adaptation.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRetryEnrich() {
    if (!roadmap || submitting) return
    setSubmitting(true)
    try {
      const updated = await retryRoadmapEnrichment(roadmap.roadmap_id)
      setRoadmap(updated)
      setToast('AI enrichment refreshed.')
    } catch {
      setError('Could not refresh AI enrichment.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleOpenRoadmap(id) {
    try {
      const detail = await getRoadmapDetail(id)
      setRoadmap(detail)
      setExpandedWeeks({ [detail.current_week || 1]: true })
      setMode('dashboard')
    } catch {
      setError('Could not load selected roadmap.')
    }
  }

  async function handleDeleteRoadmap(id) {
    try {
      await deleteRoadmap(id)
      setHistory((prev) => prev.filter((r) => r.roadmap_id !== id))
      if (roadmap?.roadmap_id === id) setRoadmap(null)
      setConfirmDeleteId(null)
      setToast('Roadmap deleted.')
    } catch {
      setError('Could not delete roadmap.')
    }
  }

  const weeklyChartData = useMemo(() => {
    if (!roadmap) return []
    return roadmap.weeks.map((w) => ({
      name: `W${w.week_number}`,
      planned: Math.round((w.planned_minutes / 60) * 10) / 10,
      completed: Math.round((w.completed_minutes / 60) * 10) / 10,
    }))
  }, [roadmap])

  const allTasks = useMemo(
    () => (roadmap ? roadmap.weeks.flatMap((w) => w.tasks) : []),
    [roadmap],
  )

  return (
    <AppLayout>
      <div className="mx-auto max-w-6xl space-y-6">
        <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[var(--to-primary)]">
              Adaptive Study Planner
            </p>
            <h1 className="mt-1 font-heading text-2xl font-bold tracking-tight text-[var(--to-text)] sm:text-3xl">
              Learning Roadmap
            </h1>
            <p className="mt-1.5 max-w-2xl text-sm text-[var(--to-text-muted)]">
              Turn your skill gaps into a personalized learning plan and make progress every day.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {options?.analyses?.length > 0 && mode !== 'wizard' && (
              <Button type="button" variant="outline" onClick={() => { setWizardStep(1); setMode('wizard') }}>
                <BookOpen className="h-4 w-4" aria-hidden="true" />
                New roadmap
              </Button>
            )}
            <Button
              type="button"
              variant="outline"
              onClick={() => setMode(mode === 'history' ? 'dashboard' : 'history')}
            >
              <History className="h-4 w-4" aria-hidden="true" />
              {mode === 'history' ? 'Back' : `History (${history.length})`}
            </Button>
          </div>
        </header>

        {error && (
          <div role="alert" className="flex items-start gap-2.5 rounded-2xl border border-[var(--to-error)]/30 bg-red-50/70 p-4 text-sm text-[var(--to-error)] dark:bg-red-500/10">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] py-16">
            <Spinner className="h-6 w-6 text-[var(--to-primary)]" />
          </div>
        ) : mode === 'history' ? (
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
            <h2 className="font-heading text-base font-semibold text-[var(--to-text)]">Roadmap History</h2>
            {history.length === 0 ? (
              <p className="mt-3 text-sm text-[var(--to-text-muted)]">No roadmaps saved yet.</p>
            ) : (
              <ul className="mt-4 divide-y divide-[var(--to-border)]">
                {history.map((item) => (
                  <li key={item.roadmap_id} className="flex flex-col gap-3 py-3.5 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="text-sm font-semibold text-[var(--to-text)]">{item.title}</p>
                        <Badge variant={item.status === 'active' ? 'success' : 'neutral'}>{item.status}</Badge>
                      </div>
                      <p className="text-xs text-[var(--to-text-muted)]">
                        {item.duration_weeks} weeks · Progress: {Math.round(item.progress_percentage)}%
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button type="button" variant="outline" onClick={() => handleOpenRoadmap(item.roadmap_id)}>View</Button>
                      {confirmDeleteId === item.roadmap_id ? (
                        <>
                          <Button type="button" variant="danger" onClick={() => handleDeleteRoadmap(item.roadmap_id)}>Confirm</Button>
                          <Button type="button" variant="ghost" onClick={() => setConfirmDeleteId(null)}>Cancel</Button>
                        </>
                      ) : (
                        <button
                          type="button"
                          aria-label={`Delete ${item.title}`}
                          onClick={() => setConfirmDeleteId(item.roadmap_id)}
                          className="rounded-lg p-2 text-[var(--to-text-muted)] hover:bg-red-50 hover:text-[var(--to-error)] dark:hover:bg-red-500/10"
                        >
                          <Trash2 className="h-4 w-4" aria-hidden="true" />
                        </button>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        ) : mode === 'wizard' ? (
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
            <div className="mb-5 flex items-center gap-2 text-xs font-medium text-[var(--to-text-muted)]">
              <Badge variant={wizardStep === 1 ? 'primary' : 'neutral'}>1. Career goal</Badge>
              <span>→</span>
              <Badge variant={wizardStep === 2 ? 'primary' : 'neutral'}>2. Availability</Badge>
              <span>→</span>
              <Badge variant={wizardStep === 3 ? 'primary' : 'neutral'}>3. Confirm</Badge>
            </div>

            {wizardStep === 1 && (
              <div className="space-y-4">
                <label htmlFor="rm-analysis" className="block text-sm font-medium text-[var(--to-text)]">
                  Select Skill Gap Analysis
                </label>
                <select
                  id="rm-analysis"
                  value={analysisId}
                  onChange={(e) => setAnalysisId(e.target.value)}
                  className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]"
                >
                  <option value="">Choose an analysis...</option>
                  {(options?.analyses || []).map((a) => (
                    <option key={a.analysis_id} value={a.analysis_id}>
                      {a.target_role}
                      {a.target_company ? ` · ${a.target_company}` : ''} — Match{' '}
                      {a.skill_alignment === null || a.skill_alignment === undefined ? 'N/A' : `${Math.round(a.skill_alignment)}%`}{' '}
                      ({a.missing_skills_count} missing)
                    </option>
                  ))}
                </select>
                <div className="flex justify-end gap-2">
                  {roadmap && (
                    <Button type="button" variant="ghost" onClick={() => setMode('dashboard')}>Cancel</Button>
                  )}
                  <Button type="button" disabled={!analysisId} onClick={() => setWizardStep(2)}>
                    Next <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            )}

            {wizardStep === 2 && (
              <div className="space-y-5">
                <div className="grid gap-4 sm:grid-cols-3">
                  <div>
                    <label htmlFor="rm-start" className="mb-1.5 block text-xs font-medium text-[var(--to-text-secondary)]">Start date</label>
                    <input id="rm-start" type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]" />
                  </div>
                  <div>
                    <label htmlFor="rm-weeks" className="mb-1.5 block text-xs font-medium text-[var(--to-text-secondary)]">Duration (weeks)</label>
                    <select id="rm-weeks" value={durationWeeks} onChange={(e) => setDurationWeeks(Number(e.target.value))} className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]">
                      {DURATION_PRESETS.map((w) => <option key={w} value={w}>{w} weeks</option>)}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="rm-daily" className="mb-1.5 block text-xs font-medium text-[var(--to-text-secondary)]">Daily study time</label>
                    <select id="rm-daily" value={dailyMinutes} onChange={(e) => setDailyMinutes(Number(e.target.value))} className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]">
                      {DAILY_PRESETS.map((m) => <option key={m} value={m}>{m} minutes ({m / 60} hrs)</option>)}
                    </select>
                  </div>
                </div>

                <div>
                  <p className="mb-2 text-xs font-medium text-[var(--to-text-secondary)]">Available study days</p>
                  <div className="flex flex-wrap gap-2">
                    {WEEKDAYS.map((d) => {
                      const active = studyDays.includes(d.id)
                      return (
                        <button
                          key={d.id}
                          type="button"
                          onClick={() => toggleWeekday(d.id)}
                          className={`min-h-10 rounded-xl px-3.5 text-xs font-medium transition-colors ${
                            active
                              ? 'bg-[var(--to-primary)] text-white'
                              : 'border border-[var(--to-border)] bg-[var(--to-bg)] text-[var(--to-text-muted)]'
                          }`}
                        >
                          {d.label}
                        </button>
                      )
                    })}
                  </div>
                </div>

                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 text-xs text-[var(--to-text-secondary)]">
                  Live capacity: <strong>{liveCapacity.days} study days</strong> ·{' '}
                  <strong>{liveCapacity.weeklyHours} hrs/week</strong> ·{' '}
                  <strong>{liveCapacity.hours} total hours</strong>
                </div>

                <div className="flex justify-between">
                  <Button type="button" variant="outline" onClick={() => setWizardStep(1)}>
                    <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
                  </Button>
                  <Button type="button" disabled={!studyDays.length} onClick={handleOpenStep3}>
                    Next <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            )}

            {wizardStep === 3 && (
              <div className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-3">
                  <div>
                    <label className="mb-1 block text-xs font-medium text-[var(--to-text-secondary)]">Learning pace</label>
                    <select value={learningPace} onChange={(e) => setLearningPace(e.target.value)} className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]">
                      <option value="relaxed">Relaxed (more buffer)</option>
                      <option value="balanced">Balanced</option>
                      <option value="intensive">Intensive</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-[var(--to-text-secondary)]">Learning style</label>
                    <select value={learningPreference} onChange={(e) => setLearningPreference(e.target.value)} className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]">
                      <option value="balanced">Balanced</option>
                      <option value="theory">Theory focused</option>
                      <option value="practical">Practical focused</option>
                      <option value="project">Project focused</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium text-[var(--to-text-secondary)]">Resource preference</label>
                    <select value={resourcePreference} onChange={(e) => setResourcePreference(e.target.value)} className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]">
                      <option value="free">Free resources only</option>
                      <option value="all">All accessible</option>
                      <option value="documentation">Documentation</option>
                      <option value="course">Courses</option>
                      <option value="video">Video-based</option>
                    </select>
                  </div>
                </div>

                <label className="flex cursor-pointer items-center gap-2 text-xs text-[var(--to-text-secondary)]">
                  <input type="checkbox" checked={includeAI} onChange={(e) => setIncludeAI(e.target.checked)} />
                  Include optional AI coaching summary (sends role and priority skill names only)
                </label>

                {previewData && (
                  <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 text-xs space-y-1">
                    <p className="font-semibold text-[var(--to-text)]">
                      Feasibility Preview: {previewData.available_study_days} days · {Math.round(previewData.total_available_minutes / 60)} hrs available · {Math.round(previewData.estimated_required_minutes / 60)} hrs estimated
                    </p>
                    {previewData.warnings?.map((w) => (
                      <p key={w} className="text-amber-700 dark:text-amber-300">{w}</p>
                    ))}
                  </div>
                )}

                <div className="flex justify-between">
                  <Button type="button" variant="outline" onClick={() => setWizardStep(2)}>
                    <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
                  </Button>
                  <Button type="button" disabled={submitting} onClick={handleGenerate}>
                    {submitting ? <><Spinner className="h-4 w-4" /> Generating...</> : 'Generate my roadmap'}
                  </Button>
                </div>
              </div>
            )}
          </section>
        ) : !roadmap ? (
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 shadow-sm sm:p-8">
            <div className="mx-auto max-w-2xl text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--to-primary)]/10 text-[var(--to-primary)]">
                <BookOpen className="h-6 w-6" aria-hidden="true" />
              </div>
              <h2 className="mt-4 font-heading text-xl font-bold text-[var(--to-text)]">
                Build your personalized study plan
              </h2>
              <p className="mt-2 text-sm text-[var(--to-text-muted)]">
                1. Choose your career goal. &nbsp; 2. Set your learning availability. &nbsp; 3. Follow your prerequisite-ordered plan.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-3">
                {options?.analyses?.length > 0 ? (
                  <Button type="button" onClick={() => { setWizardStep(1); setMode('wizard') }}>
                    Create my roadmap
                  </Button>
                ) : (
                  <Link to={ROUTES.SKILL_GAP}>
                    <Button type="button">Analyze my skills</Button>
                  </Link>
                )}
              </div>
            </div>
          </section>
        ) : (
          <div className="space-y-6">
            {/* Active Roadmap Header Card */}
            <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-heading text-xl font-bold text-[var(--to-text)]">{roadmap.title}</h2>
                    <Badge variant={roadmap.status === 'active' ? 'success' : 'warning'}>{roadmap.status}</Badge>
                    <Badge variant="neutral">v{roadmap.current_version}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-[var(--to-text-muted)]">
                    {roadmap.start_date} → {roadmap.target_end_date} · {roadmap.duration_weeks} weeks · {roadmap.daily_minutes} min/day
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to={`${ROUTES.PRACTICE_TESTS_CREATE}?mode=roadmap&roadmap_id=${encodeURIComponent(roadmap.id)}`}>
                    <Button type="button" variant="outline">
                      Take roadmap assessment
                    </Button>
                  </Link>
                  <Link to={`${ROUTES.MOCK_INTERVIEWS_CREATE}?mode=roadmap&roadmap_id=${encodeURIComponent(roadmap.id)}`}>
                    <Button type="button" variant="outline">
                      Take roadmap interview
                    </Button>
                  </Link>
                  <Button type="button" variant="outline" onClick={handlePauseToggle}>
                    {roadmap.status === 'paused' ? <><Play className="h-4 w-4" /> Resume</> : <><Pause className="h-4 w-4" /> Pause</>}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => { setAdaptPreview(null); setShowAdaptModal(true) }}>
                    <RefreshCw className="h-4 w-4" aria-hidden="true" /> Adapt roadmap
                  </Button>
                </div>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4">
                  <p className="text-xs text-[var(--to-text-muted)]">Effort progress</p>
                  <p className="mt-1 font-heading text-2xl font-bold text-[var(--to-primary)]">
                    {Math.round(roadmap.progress.progress_percentage)}%
                  </p>
                  <p className="text-[11px] text-[var(--to-text-muted)]">
                    Tasks: {roadmap.progress.completed_required_tasks}/{roadmap.progress.total_required_tasks}
                  </p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4">
                  <p className="text-xs text-[var(--to-text-muted)]">Completed topics</p>
                  <p className="mt-1 font-heading text-2xl font-bold text-[var(--to-text)]">
                    {roadmap.progress.completed_topics}/{roadmap.progress.total_topics}
                  </p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4">
                  <p className="text-xs text-[var(--to-text-muted)]">Remaining planned hours</p>
                  <p className="mt-1 font-heading text-2xl font-bold text-[var(--to-text)]">
                    {Math.round(((roadmap.progress.total_planned_minutes - roadmap.progress.completed_planned_minutes) / 60) * 10) / 10}h
                  </p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4">
                  <p className="text-xs text-[var(--to-text-muted)]">Milestones</p>
                  <p className="mt-1 font-heading text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                    {roadmap.progress.completed_milestones}/{roadmap.progress.total_milestones}
                  </p>
                </div>
              </div>
            </section>

            {/* AI Summary (Optional) */}
            {roadmap.ai_summary && (
              <section className="rounded-2xl border border-[var(--to-primary)]/25 bg-[var(--to-primary)]/5 p-5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-sm font-semibold text-[var(--to-text)]">
                    <Sparkles className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                    AI Study Guidance
                  </div>
                  <Button type="button" variant="ghost" onClick={handleRetryEnrich} disabled={submitting}>
                    Refresh
                  </Button>
                </div>
                <p className="mt-2 whitespace-pre-line text-sm text-[var(--to-text-secondary)]">{roadmap.ai_summary}</p>
              </section>
            )}

            {/* Chart + Milestones */}
            <div className="grid gap-6 lg:grid-cols-3">
              <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm lg:col-span-2">
                <h3 className="mb-3 font-heading text-sm font-semibold text-[var(--to-text)]">
                  Weekly Planned vs Completed Effort (hours)
                </h3>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={weeklyChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="planned" name="Planned (h)" fill="#4F46E5" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="completed" name="Completed (h)" fill="#0D9488" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm">
                <div className="mb-3 flex items-center gap-2">
                  <Flag className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                  <h3 className="font-heading text-sm font-semibold text-[var(--to-text)]">Milestones</h3>
                </div>
                <ul className="space-y-2.5">
                  {roadmap.milestones.map((m) => (
                    <li key={m.id} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[var(--to-text)]">{m.title}</span>
                        <Badge variant={m.status === 'completed' ? 'success' : 'neutral'}>{m.status}</Badge>
                      </div>
                      <p className="mt-1 text-[var(--to-text-muted)]">Week {m.week_number} · {m.target_date}</p>
                    </li>
                  ))}
                </ul>
              </section>
            </div>

            {/* View Switcher */}
            <div className="flex items-center gap-2">
              <Button type="button" variant={viewTab === 'timeline' ? 'primary' : 'outline'} onClick={() => setViewTab('timeline')}>
                <List className="h-4 w-4" aria-hidden="true" /> Timeline
              </Button>
              <Button type="button" variant={viewTab === 'calendar' ? 'primary' : 'outline'} onClick={() => setViewTab('calendar')}>
                <CalendarIcon className="h-4 w-4" aria-hidden="true" /> Calendar
              </Button>
            </div>

            {viewTab === 'timeline' ? (
              <div className="space-y-3">
                {roadmap.weeks.map((week) => {
                  const isOpen = Boolean(expandedWeeks[week.week_number])
                  return (
                    <section key={week.week_number} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] shadow-sm">
                      <button
                        type="button"
                        onClick={() => setExpandedWeeks((p) => ({ ...p, [week.week_number]: !p[week.week_number] }))}
                        className="flex w-full items-center justify-between gap-3 p-4 text-left sm:p-5"
                        aria-expanded={isOpen}
                      >
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-heading text-sm font-semibold text-[var(--to-text)]">{week.title}</span>
                            <Badge variant={week.status === 'completed' ? 'success' : 'neutral'}>{Math.round(week.progress_percentage)}%</Badge>
                          </div>
                          <p className="mt-0.5 text-xs text-[var(--to-text-muted)]">
                            {week.start_date} – {week.end_date} · {week.tasks.length} tasks · {Math.round((week.planned_minutes / 60) * 10) / 10} hrs
                          </p>
                        </div>
                        {isOpen ? <ChevronUp className="h-4 w-4 text-[var(--to-text-muted)]" /> : <ChevronDown className="h-4 w-4 text-[var(--to-text-muted)]" />}
                      </button>

                      {isOpen && (
                        <div className="space-y-2.5 border-t border-[var(--to-border)] p-4 sm:p-5">
                          {week.tasks.length === 0 ? (
                            <p className="text-xs text-[var(--to-text-muted)]">Buffer / revision week — no mandatory tasks scheduled.</p>
                          ) : (
                            week.tasks.map((task) => {
                              const done = task.status === 'completed'
                              return (
                                <div key={task.id} className="flex flex-col gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5 sm:flex-row sm:items-start sm:justify-between">
                                  <div className="flex items-start gap-3">
                                    <button
                                      type="button"
                                      disabled={busyTaskId === task.id}
                                      onClick={() => handleToggleTask(task)}
                                      aria-label={done ? `Undo completion for ${task.title}` : `Mark ${task.title} complete`}
                                      className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border transition-colors ${
                                        done
                                          ? 'border-emerald-600 bg-emerald-600 text-white'
                                          : 'border-[var(--to-border)] bg-[var(--to-surface)]'
                                      }`}
                                    >
                                      {done && <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />}
                                    </button>
                                    <div>
                                      <p className={`text-sm font-medium ${done ? 'line-through text-[var(--to-text-muted)]' : 'text-[var(--to-text)]'}`}>
                                        {task.title}
                                      </p>
                                      <p className="mt-0.5 text-xs text-[var(--to-text-muted)]">
                                        {task.scheduled_date} · <Clock className="inline h-3 w-3" /> {task.duration_minutes} min · {task.task_type}
                                      </p>
                                      {task.resources?.length > 0 && (
                                        <div className="mt-1.5 flex flex-wrap gap-2">
                                          {task.resources.map((res) => (
                                            <a
                                              key={res.url}
                                              href={res.url}
                                              target="_blank"
                                              rel="noopener noreferrer"
                                              className="inline-flex items-center gap-1 text-xs font-medium text-[var(--to-primary)] hover:underline"
                                            >
                                              {res.title}
                                              <ExternalLink className="h-3 w-3" aria-hidden="true" />
                                            </a>
                                          ))}
                                        </div>
                                      )}
                                    </div>
                                  </div>
                                  {task.is_overdue && <Badge variant="error">Overdue</Badge>}
                                </div>
                              )
                            })
                          )}
                        </div>
                      )}
                    </section>
                  )
                })}
              </div>
            ) : (
              <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm">
                <h3 className="mb-3 font-heading text-sm font-semibold text-[var(--to-text)]">Scheduled Learning Dates</h3>
                <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
                  {Object.entries(
                    allTasks.reduce((acc, t) => {
                      acc[t.scheduled_date] = acc[t.scheduled_date] || []
                      acc[t.scheduled_date].push(t)
                      return acc
                    }, {}),
                  ).map(([dt, dayTasks]) => (
                    <div key={dt} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-xs">
                      <p className="font-semibold text-[var(--to-text)]">{dt}</p>
                      <p className="mt-0.5 text-[var(--to-text-muted)]">
                        {dayTasks.length} task(s) · {dayTasks.reduce((s, t) => s + t.duration_minutes, 0)} min
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {/* Adapt Modal */}
        {showAdaptModal && roadmap && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" role="dialog" aria-modal="true" aria-label="Adapt roadmap">
            <div className="w-full max-w-lg space-y-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 shadow-xl">
              <h2 className="font-heading text-lg font-bold text-[var(--to-text)]">Adapt Roadmap</h2>
              <p className="text-xs text-[var(--to-text-muted)]">
                Completed tasks, notes, and timestamps are always preserved during rescheduling.
              </p>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-[var(--to-text-secondary)]">New daily minutes</label>
                  <input type="number" min={15} max={600} value={adaptDaily} onChange={(e) => setAdaptDaily(e.target.value)} className="min-h-10 w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[var(--to-text-secondary)]">New duration (weeks)</label>
                  <input type="number" min={1} max={52} value={adaptWeeks} onChange={(e) => setAdaptWeeks(e.target.value)} className="min-h-10 w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]" />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-[var(--to-text-secondary)]">Reason</label>
                <select value={adaptReason} onChange={(e) => setAdaptReason(e.target.value)} className="min-h-10 w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)]">
                  <option value="missed_sessions">I missed some learning sessions</option>
                  <option value="more_time">I have more time available</option>
                  <option value="less_time">I have less time available</option>
                  <option value="deadline_change">I want to change my deadline</option>
                  <option value="schedule_change">Schedule adjustment</option>
                </select>
              </div>
              {adaptPreview && (
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-xs space-y-1">
                  <p>Completed preserved: <strong>{adaptPreview.completed_tasks_preserved}</strong></p>
                  <p>Remaining rescheduled: <strong>{adaptPreview.remaining_tasks_rescheduled}</strong></p>
                  <p>Proposed end date: <strong>{adaptPreview.proposed_end_date}</strong></p>
                  {adaptPreview.warnings?.map((w) => <p key={w} className="text-amber-600">{w}</p>)}
                </div>
              )}
              <div className="flex justify-end gap-2">
                <Button type="button" variant="ghost" onClick={() => setShowAdaptModal(false)}>Cancel</Button>
                <Button type="button" variant="outline" onClick={handleAdaptPreview}>Preview changes</Button>
                <Button type="button" disabled={submitting} onClick={handleApplyAdapt}>Apply changes</Button>
              </div>
            </div>
          </div>
        )}
      </div>

      <Toast message={toast} type="success" onClose={() => setToast('')} />
    </AppLayout>
  )
}
