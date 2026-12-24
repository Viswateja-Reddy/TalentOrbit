import { useEffect, useMemo, useState } from 'react'
import {
  AlertCircle,
  Compass,
  ExternalLink,
  History,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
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
  deleteSkillGapAnalysis,
  getLatestSkillGapAnalysis,
  getSkillGapDetail,
  getSkillGapHistory,
  getSkillGapOptions,
  getSkillGapProfileSummary,
  retrySkillGapRecommendations,
  runSkillGapAnalysis,
} from '../services/skillGapService.js'

const STATUS_META = {
  sufficient: { label: 'Sufficient', variant: 'success' },
  needs_improvement: { label: 'Needs improvement', variant: 'warning' },
  missing: { label: 'Missing', variant: 'error' },
  recorded_zero: { label: 'Rated 0%', variant: 'error' },
  unrated: { label: 'Unrated', variant: 'neutral' },
  needs_review: { label: 'Needs review', variant: 'warning' },
  additional: { label: 'Additional', variant: 'primary' },
}

const ELIGIBILITY_META = {
  MEETS_PUBLISHED_CRITERIA: { label: 'Meets published criteria', variant: 'success' },
  DOES_NOT_MEET_PUBLISHED_CRITERIA: { label: 'Does not meet criteria', variant: 'error' },
  INSUFFICIENT_INFORMATION: { label: 'Insufficient information', variant: 'neutral' },
  NEEDS_REVIEW: { label: 'Needs review', variant: 'warning' },
  NOT_APPLICABLE: { label: 'Not applicable', variant: 'neutral' },
}

const CRITERION_META = {
  MET: { label: 'Met', variant: 'success' },
  NOT_MET: { label: 'Not met', variant: 'error' },
  UNKNOWN: { label: 'Unavailable', variant: 'neutral' },
  NEEDS_REVIEW: { label: 'Needs review', variant: 'warning' },
  NOT_APPLICABLE: { label: 'N/A', variant: 'neutral' },
}

function pct(val) {
  if (val === null || val === undefined) return '—'
  return `${Math.round(Number(val) * 100)}%`
}

function AlignmentRing({ value }) {
  const numeric = value === null || value === undefined ? 0 : Math.max(0, Math.min(100, Number(value)))
  const radius = 40
  const circ = 2 * Math.PI * radius
  const offset = circ - (numeric / 100) * circ

  return (
    <div className="relative flex h-24 w-24 shrink-0 items-center justify-center">
      <svg className="h-full w-full -rotate-90" viewBox="0 0 96 96" aria-hidden="true">
        <circle cx="48" cy="48" r={radius} fill="none" stroke="var(--to-surface-elevated)" strokeWidth="9" />
        <circle
          cx="48"
          cy="48"
          r={radius}
          fill="none"
          stroke="var(--to-primary)"
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={value === null || value === undefined ? circ : offset}
        />
      </svg>
      <span className="absolute font-heading text-xl font-bold text-[var(--to-text)]">
        {value === null || value === undefined ? 'N/A' : `${Math.round(numeric)}%`}
      </span>
    </div>
  )
}

export default function SkillGapAnalysis() {
  const [options, setOptions] = useState(null)
  const [profileSummary, setProfileSummary] = useState(null)
  const [roleId, setRoleId] = useState('')
  const [companyId, setCompanyId] = useState('')
  const [includeLive, setIncludeLive] = useState(false)
  const [includeAI, setIncludeAI] = useState(false)

  const [analysis, setAnalysis] = useState(null)
  const [history, setHistory] = useState([])
  const [showHistory, setShowHistory] = useState(false)

  const [loadingInit, setLoadingInit] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [retryingRecs, setRetryingRecs] = useState(false)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')

  const [skillFilter, setSkillFilter] = useState('all')
  const [skillSearch, setSkillSearch] = useState('')
  const [sortBy, setSortBy] = useState('priority')
  const [showAllBars, setShowAllBars] = useState(false)
  const [confirmDeleteId, setConfirmDeleteId] = useState(null)

  useEffect(() => {
    document.title = 'Skill Gap Analysis — TalentOrbit'
    let active = true
    Promise.all([
      getSkillGapOptions(),
      getSkillGapProfileSummary(),
      getLatestSkillGapAnalysis().catch(() => null),
      getSkillGapHistory().catch(() => []),
    ])
      .then(([opts, prof, latest, hist]) => {
        if (!active) return
        setOptions(opts)
        setProfileSummary(prof)
        if (latest) {
          setAnalysis(latest)
          setRoleId(latest.target_role_id || '')
          setCompanyId(latest.target_company_id || '')
        } else if (prof?.target_role_id) {
          setRoleId(prof.target_role_id)
        }
        setHistory(Array.isArray(hist) ? hist : [])
      })
      .catch(() => {
        if (active) setError('Unable to load skill gap options right now.')
      })
      .finally(() => {
        if (active) setLoadingInit(false)
      })
    return () => {
      active = false
    }
  }, [])

  const hasCompanyRoleLink = useMemo(() => {
    if (!companyId || !roleId || !options) return true
    return options.company_role_links.some(
      (l) => l.company_id === companyId && l.role_id === roleId,
    )
  }, [companyId, roleId, options])

  async function handleAnalyze(e) {
    if (e) e.preventDefault()
    if (!roleId) {
      setError('Please select a target career role before analyzing.')
      return
    }
    if (submitting) return

    setSubmitting(true)
    setError('')
    try {
      const result = await runSkillGapAnalysis({
        role_id: roleId,
        company_id: companyId || null,
        include_live_requirements: includeLive,
        include_ai_recommendations: includeAI,
      })
      setAnalysis(result)
      setShowHistory(false)
      setToast('Skill gap analysis completed.')
      getSkillGapHistory().then(setHistory).catch(() => {})
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not complete skill gap analysis. Please retry.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRetryRecommendations() {
    if (!analysis || retryingRecs) return
    setRetryingRecs(true)
    setError('')
    try {
      const updated = await retrySkillGapRecommendations(analysis.analysis_id)
      setAnalysis(updated)
      setToast('Recommendations updated.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not refresh AI recommendations.')
    } finally {
      setRetryingRecs(false)
    }
  }

  async function handleOpenHistoryItem(id) {
    setError('')
    try {
      const detail = await getSkillGapDetail(id)
      setAnalysis(detail)
      setRoleId(detail.target_role_id)
      setCompanyId(detail.target_company_id || '')
      setShowHistory(false)
    } catch {
      setError('Could not load that historical analysis.')
    }
  }

  async function handleDelete(id) {
    try {
      await deleteSkillGapAnalysis(id)
      setHistory((prev) => prev.filter((item) => item.analysis_id !== id))
      if (analysis?.analysis_id === id) setAnalysis(null)
      setConfirmDeleteId(null)
      setToast('Analysis deleted.')
    } catch {
      setError('Could not delete that analysis.')
    }
  }

  const barChartData = useMemo(() => {
    if (!analysis) return []
    const scorable = analysis.skills.filter(
      (s) => s.requirement_type === 'required' || s.requirement_type === 'recommended',
    )
    const slice = showAllBars ? scorable : scorable.slice(0, 8)
    return slice.map((s) => ({
      name: s.name.length > 20 ? `${s.name.slice(0, 18)}…` : s.name,
      current: s.user_proficiency !== null && s.user_proficiency !== undefined
        ? Math.round(s.user_proficiency * 100)
        : 0,
      target: s.target_proficiency ? Math.round(s.target_proficiency * 100) : 0,
      unrated: s.user_proficiency === null || s.user_proficiency === undefined,
    }))
  }, [analysis, showAllBars])

  const filteredSkills = useMemo(() => {
    if (!analysis) return []
    let list = [...analysis.skills]
    if (skillFilter !== 'all') {
      list = list.filter((s) => s.status === skillFilter)
    }
    if (skillSearch.trim()) {
      const q = skillSearch.trim().toLowerCase()
      list = list.filter((s) => s.name.toLowerCase().includes(q))
    }
    if (sortBy === 'priority') {
      list.sort((a, b) => (b.priority_score || 0) - (a.priority_score || 0))
    } else if (sortBy === 'gap') {
      list.sort((a, b) => (b.absolute_gap || 0) - (a.absolute_gap || 0))
    } else {
      list.sort((a, b) => a.name.localeCompare(b.name))
    }
    return list
  }, [analysis, skillFilter, skillSearch, sortBy])

  const eligMeta = analysis?.eligibility
    ? ELIGIBILITY_META[analysis.eligibility.status] || ELIGIBILITY_META.INSUFFICIENT_INFORMATION
    : null

  return (
    <AppLayout>
      <div className="mx-auto max-w-6xl space-y-6">
        <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[var(--to-primary)]">
              Multi-Agent Career Intelligence
            </p>
            <h1 className="mt-1 font-heading text-2xl font-bold tracking-tight text-[var(--to-text)] sm:text-3xl">
              Skill Gap Analysis
            </h1>
            <p className="mt-1.5 max-w-2xl text-sm text-[var(--to-text-muted)]">
              Understand your current strengths, discover missing skills and identify what to learn next.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {analysis && (
              <>
                <Link to={`${ROUTES.PRACTICE_TESTS_CREATE}?mode=skill_gap&analysis_id=${encodeURIComponent(analysis.analysis_id)}`}>
                  <Button type="button" variant="outline">
                    Practice weak skills
                  </Button>
                </Link>
                <Link to={`${ROUTES.MOCK_INTERVIEWS_CREATE}?mode=skill_gap&analysis_id=${encodeURIComponent(analysis.analysis_id)}`}>
                  <Button type="button" variant="outline">
                    Interview weak skills
                  </Button>
                </Link>
                <Link to={`${ROUTES.ROADMAP}?analysisId=${encodeURIComponent(analysis.analysis_id)}`}>
                  <Button type="button">
                    <Sparkles className="h-4 w-4" aria-hidden="true" />
                    Generate learning roadmap
                  </Button>
                </Link>
              </>
            )}
            <Button
              type="button"
              variant="outline"
              onClick={() => setShowHistory((v) => !v)}
            >
              <History className="h-4 w-4" aria-hidden="true" />
              {showHistory ? 'Back to analysis' : `History (${history.length})`}
            </Button>
          </div>
        </header>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-2xl border border-[var(--to-error)]/30 bg-red-50/70 p-4 text-sm text-[var(--to-error)] dark:bg-red-500/10"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {loadingInit ? (
          <div className="flex items-center justify-center rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] py-16">
            <Spinner className="h-6 w-6 text-[var(--to-primary)]" />
          </div>
        ) : showHistory ? (
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
            <h2 className="font-heading text-base font-semibold text-[var(--to-text)]">
              Analysis History
            </h2>
            {history.length === 0 ? (
              <p className="mt-3 text-sm text-[var(--to-text-muted)]">
                No previous analyses yet. Select a target role and run your first analysis.
              </p>
            ) : (
              <ul className="mt-4 divide-y divide-[var(--to-border)]">
                {history.map((item) => (
                  <li key={item.analysis_id} className="flex flex-col gap-3 py-3.5 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <p className="text-sm font-semibold text-[var(--to-text)]">
                        {item.target_role}
                        {item.target_company ? ` · ${item.target_company}` : ''}
                      </p>
                      <p className="text-xs text-[var(--to-text-muted)]">
                        {new Date(item.created_at).toLocaleString()} · Skill Match:{' '}
                        {item.skill_alignment === null || item.skill_alignment === undefined
                          ? 'N/A'
                          : `${Math.round(item.skill_alignment)}%`}{' '}
                        · Missing: {item.missing_skills_count}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button type="button" variant="outline" onClick={() => handleOpenHistoryItem(item.analysis_id)}>
                        View
                      </Button>
                      {confirmDeleteId === item.analysis_id ? (
                        <div className="flex items-center gap-1.5">
                          <Button type="button" variant="danger" onClick={() => handleDelete(item.analysis_id)}>
                            Confirm
                          </Button>
                          <Button type="button" variant="ghost" onClick={() => setConfirmDeleteId(null)}>
                            Cancel
                          </Button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          aria-label={`Delete analysis for ${item.target_role}`}
                          onClick={() => setConfirmDeleteId(item.analysis_id)}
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
        ) : (
          <>
            {/* Setup Form */}
            <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
              <form onSubmit={handleAnalyze} className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label htmlFor="sg-role" className="mb-1.5 block text-xs font-medium text-[var(--to-text-secondary)]">
                      Target career role <span className="text-[var(--to-error)]">*</span>
                    </label>
                    <select
                      id="sg-role"
                      value={roleId}
                      onChange={(e) => setRoleId(e.target.value)}
                      className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)] focus:border-[var(--to-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--to-primary)]/20"
                    >
                      <option value="">Select a career role...</option>
                      {(options?.roles || []).map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.title}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label htmlFor="sg-company" className="mb-1.5 block text-xs font-medium text-[var(--to-text-secondary)]">
                      Target company (optional)
                    </label>
                    <select
                      id="sg-company"
                      value={companyId}
                      onChange={(e) => setCompanyId(e.target.value)}
                      className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 text-sm text-[var(--to-text)] focus:border-[var(--to-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--to-primary)]/20"
                    >
                      <option value="">None (general role analysis)</option>
                      {(options?.companies || []).map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {companyId && roleId && !hasCompanyRoleLink && (
                  <p className="text-xs text-amber-700 dark:text-amber-300">
                    No verified company-role mapping exists yet for this pair; analysis will continue with role-based catalog guidance.
                  </p>
                )}

                <div className="flex flex-wrap items-center justify-between gap-4 border-t border-[var(--to-border)] pt-4">
                  <div className="flex flex-wrap items-center gap-4 text-xs text-[var(--to-text-muted)]">
                    <span>
                      Recorded skills: <strong className="text-[var(--to-text)]">{profileSummary?.skills?.length || 0}</strong>
                    </span>
                    <span>
                      Profile completeness: <strong className="text-[var(--to-text)]">{Math.round(profileSummary?.completeness_percent || 0)}%</strong>
                    </span>
                    <label className="inline-flex cursor-pointer items-center gap-1.5 text-[var(--to-text-secondary)]">
                      <input type="checkbox" checked={includeLive} onChange={(e) => setIncludeLive(e.target.checked)} />
                      Live official check
                    </label>
                    <label className="inline-flex cursor-pointer items-center gap-1.5 text-[var(--to-text-secondary)]">
                      <input type="checkbox" checked={includeAI} onChange={(e) => setIncludeAI(e.target.checked)} />
                      AI recommendations (sends skills only)
                    </label>
                  </div>

                  <Button type="submit" disabled={submitting || !roleId} className="min-h-11">
                    {submitting ? (
                      <>
                        <Spinner className="h-4 w-4" />
                        Analyzing...
                      </>
                    ) : (
                      <>
                        <Compass className="h-4 w-4" aria-hidden="true" />
                        Analyze my skills
                      </>
                    )}
                  </Button>
                </div>

                {(profileSummary?.skills?.length || 0) === 0 && (
                  <p className="text-xs text-[var(--to-text-muted)]">
                    Your skill list is currently empty. You can still run an analysis, or{' '}
                    <Link to={ROUTES.PROFILE} className="font-medium text-[var(--to-primary)] hover:underline">
                      manage skills
                    </Link>{' '}
                    /{' '}
                    <Link to={ROUTES.RESUME} className="font-medium text-[var(--to-primary)] hover:underline">
                      analyze a resume
                    </Link>{' '}
                    first.
                  </p>
                )}
              </form>
            </section>

            {/* Results Dashboard */}
            {analysis && (
              <div className="space-y-6">
                {analysis.is_outdated && (
                  <div className="rounded-xl border border-amber-300/60 bg-amber-50/70 px-4 py-3 text-xs text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200">
                    Your profile skills changed since this snapshot was saved. Click <strong>Analyze my skills</strong> for an updated report.
                  </div>
                )}

                {/* Summary Metric Row */}
                <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="flex items-center gap-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:col-span-2 lg:col-span-1">
                    <AlignmentRing value={analysis.skill_alignment} />
                    <div>
                      <p className="text-xs font-medium text-[var(--to-text-muted)]">Skill Alignment</p>
                      <p className="mt-1 text-xs text-[var(--to-text-secondary)]">
                        Evidence coverage: {analysis.evidence_coverage === null || analysis.evidence_coverage === undefined ? 'N/A' : `${Math.round(analysis.evidence_coverage)}%`}
                      </p>
                    </div>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm">
                    <p className="text-xs font-medium text-[var(--to-text-muted)]">Sufficient skills</p>
                    <p className="mt-2 font-heading text-3xl font-bold text-emerald-600 dark:text-emerald-400">
                      {analysis.summary.sufficient_skills}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm">
                    <p className="text-xs font-medium text-[var(--to-text-muted)]">Needs improvement</p>
                    <p className="mt-2 font-heading text-3xl font-bold text-amber-600 dark:text-amber-400">
                      {analysis.summary.underdeveloped_skills}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm">
                    <p className="text-xs font-medium text-[var(--to-text-muted)]">Missing skills</p>
                    <p className="mt-2 font-heading text-3xl font-bold text-red-600 dark:text-red-400">
                      {analysis.summary.missing_skills + analysis.summary.recorded_zero_skills}
                    </p>
                  </div>
                </section>

                {/* Charts */}
                <section className="grid gap-6 lg:grid-cols-2">
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm">
                    <div className="mb-3 flex items-center justify-between">
                      <h2 className="font-heading text-base font-semibold text-[var(--to-text)]">
                        Current vs Target Proficiency
                      </h2>
                      {analysis.skills.length > 8 && (
                        <button
                          type="button"
                          onClick={() => setShowAllBars((v) => !v)}
                          className="text-xs font-medium text-[var(--to-primary)] hover:underline"
                        >
                          {showAllBars ? 'Show top 8' : 'Show all'}
                        </button>
                      )}
                    </div>
                    <div className="h-72 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={barChartData} layout="vertical" margin={{ left: 10, right: 20 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                          <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                          <YAxis type="category" dataKey="name" width={115} tick={{ fontSize: 11 }} />
                          <Tooltip />
                          <Legend />
                          <Bar dataKey="current" name="Current (%)" fill="#4F46E5" radius={[0, 4, 4, 0]} />
                          <Bar dataKey="target" name="Target (%)" fill="#0D9488" radius={[0, 4, 4, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm">
                    <h2 className="mb-3 font-heading text-base font-semibold text-[var(--to-text)]">
                      Category Profile
                    </h2>
                    {analysis.category_radar?.length >= 3 ? (
                      <div className="h-72 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <RadarChart data={analysis.category_radar}>
                            <PolarGrid stroke="var(--to-border)" />
                            <PolarAngleAxis dataKey="category" tick={{ fontSize: 10 }} />
                            <Radar name="Current (%)" dataKey="current" stroke="#4F46E5" fill="#4F46E5" fillOpacity={0.35} />
                            <Radar name="Target (%)" dataKey="target" stroke="#0D9488" fill="#0D9488" fillOpacity={0.18} />
                            <Legend />
                            <Tooltip />
                          </RadarChart>
                        </ResponsiveContainer>
                      </div>
                    ) : (
                      <p className="py-12 text-center text-sm text-[var(--to-text-muted)]">
                        Not enough distinct skill categories for a radar comparison on this role.
                      </p>
                    )}
                  </div>
                </section>

                {/* Company Eligibility Panel */}
                {analysis.target_company && (
                  <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <ShieldCheck className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                        <h2 className="font-heading text-base font-semibold text-[var(--to-text)]">
                          Company Requirement Check — {analysis.target_company}
                        </h2>
                      </div>
                      {eligMeta && <Badge variant={eligMeta.variant}>{eligMeta.label}</Badge>}
                    </div>
                    <p className="mt-1 text-xs text-[var(--to-text-muted)]">
                      {analysis.eligibility.disclaimer}
                    </p>
                    <ul className="mt-4 space-y-2.5">
                      {analysis.eligibility.criteria.map((c) => {
                        const cm = CRITERION_META[c.status] || CRITERION_META.UNKNOWN
                        return (
                          <li key={c.criterion_name} className="flex flex-col gap-1 rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5 sm:flex-row sm:items-center sm:justify-between">
                            <div>
                              <p className="text-sm font-medium text-[var(--to-text)]">{c.criterion_name}</p>
                              <p className="text-xs text-[var(--to-text-muted)]">
                                You: {c.user_value || '—'} · Published: {c.published_requirement || '—'} — {c.explanation}
                              </p>
                            </div>
                            <Badge variant={cm.variant}>{cm.label}</Badge>
                          </li>
                        )
                      })}
                    </ul>
                  </section>
                )}

                {/* Top Improvement Priorities */}
                {analysis.priority_skills?.length > 0 && (
                  <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
                    <h2 className="font-heading text-base font-semibold text-[var(--to-text)]">
                      Top Improvement Priorities
                    </h2>
                    <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                      {analysis.priority_skills.slice(0, 5).map((p) => (
                        <div key={p.name} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-sm font-semibold text-[var(--to-text)]">{p.name}</span>
                            <Badge variant={p.priority_group === 'High Priority' ? 'error' : 'warning'}>
                              {p.priority_group}
                            </Badge>
                          </div>
                          <p className="mt-2 text-xs text-[var(--to-text-muted)]">{p.reason}</p>
                          <p className="mt-2 text-xs font-medium text-[var(--to-text-secondary)]">
                            Current {pct(p.user_proficiency)} → Target {pct(p.target_proficiency)}
                          </p>
                        </div>
                      ))}
                    </div>
                  </section>
                )}

                {/* Detailed Breakdown */}
                <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <h2 className="font-heading text-base font-semibold text-[var(--to-text)]">
                      Detailed Skill Breakdown
                    </h2>
                    <div className="flex flex-wrap gap-2">
                      <input
                        type="search"
                        value={skillSearch}
                        onChange={(e) => setSkillSearch(e.target.value)}
                        placeholder="Search skill..."
                        className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-1.5 text-xs text-[var(--to-text)]"
                      />
                      <select
                        value={skillFilter}
                        onChange={(e) => setSkillFilter(e.target.value)}
                        className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]"
                      >
                        <option value="all">All skills</option>
                        <option value="sufficient">Strengths</option>
                        <option value="needs_improvement">Needs improvement</option>
                        <option value="missing">Missing</option>
                        <option value="unrated">Unrated</option>
                        <option value="needs_review">Needs review</option>
                        <option value="additional">Additional</option>
                      </select>
                      <select
                        value={sortBy}
                        onChange={(e) => setSortBy(e.target.value)}
                        className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]"
                      >
                        <option value="priority">Sort: Priority</option>
                        <option value="gap">Sort: Gap</option>
                        <option value="name">Sort: Name</option>
                      </select>
                    </div>
                  </div>
                  <div className="mt-4 overflow-x-auto">
                    <table className="w-full min-w-[600px] text-left text-xs">
                      <thead>
                        <tr className="border-b border-[var(--to-border)] text-[var(--to-text-muted)]">
                          <th className="py-2 pr-3 font-medium">Skill</th>
                          <th className="py-2 px-3 font-medium">Current</th>
                          <th className="py-2 px-3 font-medium">Target</th>
                          <th className="py-2 px-3 font-medium">Gap</th>
                          <th className="py-2 px-3 font-medium">Priority</th>
                          <th className="py-2 pl-3 font-medium">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--to-border)]/60">
                        {filteredSkills.map((s) => {
                          const sm = STATUS_META[s.status] || STATUS_META.needs_review
                          return (
                            <tr key={`${s.requirement_type}-${s.name}`}>
                              <td className="py-2.5 pr-3 font-medium text-[var(--to-text)]">{s.name}</td>
                              <td className="py-2.5 px-3 text-[var(--to-text-secondary)]">{pct(s.user_proficiency)}</td>
                              <td className="py-2.5 px-3 text-[var(--to-text-secondary)]">{pct(s.target_proficiency)}</td>
                              <td className="py-2.5 px-3 text-[var(--to-text-secondary)]">{s.absolute_gap !== null && s.absolute_gap !== undefined ? `${Math.round(s.absolute_gap * 100)} pts` : '—'}</td>
                              <td className="py-2.5 px-3 text-[var(--to-text-secondary)]">{s.priority_group}</td>
                              <td className="py-2.5 pl-3">
                                <Badge variant={sm.variant}>{sm.label}</Badge>
                              </td>
                            </tr>
                          )
                        })}
                      </tbody>
                    </table>
                  </div>
                </section>

                {/* Recommendations */}
                <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Sparkles className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                      <h2 className="font-heading text-base font-semibold text-[var(--to-text)]">
                        Recommendations
                      </h2>
                      <Badge variant={analysis.recommendation_status === 'completed' ? 'success' : 'neutral'}>
                        {analysis.recommendation_status === 'completed' ? 'AI grounded' : 'Rule-based guidance'}
                      </Badge>
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={retryingRecs}
                      onClick={handleRetryRecommendations}
                    >
                      <RotateCcw className="h-4 w-4" aria-hidden="true" />
                      {retryingRecs ? 'Refreshing...' : 'Retry AI recommendations'}
                    </Button>
                  </div>
                  {analysis.recommendation_summary && (
                    <p className="mt-3 text-sm text-[var(--to-text)]">{analysis.recommendation_summary}</p>
                  )}
                  <ul className="mt-4 space-y-2.5">
                    {analysis.recommendations.map((rec, idx) => (
                      <li key={`${rec.skill_name}-${idx}`} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                        <p className="text-sm font-semibold text-[var(--to-text)]">{rec.skill_name}</p>
                        <p className="mt-1 text-xs text-[var(--to-text-muted)]">{rec.explanation}</p>
                        <p className="mt-1 text-xs font-medium text-[var(--to-primary)]">{rec.suggested_action}</p>
                      </li>
                    ))}
                  </ul>
                  {analysis.sources?.length > 0 && (
                    <div className="mt-4 border-t border-[var(--to-border)] pt-3">
                      <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
                        Supporting Resources
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {analysis.sources.map((src) => (
                          <a
                            key={src.source_ref}
                            href={src.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-2.5 py-1 text-xs text-[var(--to-text)] hover:border-[var(--to-primary)]/40 hover:text-[var(--to-primary)]"
                          >
                            {src.title}
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        ))}
                      </div>
                    </div>
                  )}
                </section>
              </div>
            )}
          </>
        )}
      </div>

      <Toast message={toast} type="success" onClose={() => setToast('')} />
    </AppLayout>
  )
}
