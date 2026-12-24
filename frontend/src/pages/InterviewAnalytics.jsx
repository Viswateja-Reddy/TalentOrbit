import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ArrowLeft,
  BarChart3,
  ExternalLink,
  RotateCcw,
  Sparkles,
  Target,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  generateImprovementPlan,
  getFullInterviewAnalytics,
} from '../services/interviewService.js'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'skills', label: 'Skill Intelligence' },
  { id: 'questions', label: 'Question Analysis' },
  { id: 'trends', label: 'Progress Trends' },
  { id: 'compare', label: 'Compare' },
  { id: 'recommendations', label: 'AI Recommendations' },
]

function ScoreGauge({ scoreOutOf10 }) {
  const pct = scoreOutOf10 != null ? Math.max(0, Math.min(100, Math.round(scoreOutOf10 * 10))) : null
  const r = 44
  const c = 2 * Math.PI * r
  const offset = pct != null ? c * (1 - pct / 100) : c
  const stroke = pct == null ? '#94a3b8' : pct >= 85 ? '#10b981' : pct >= 70 ? '#14b8a6' : pct >= 50 ? '#f59e0b' : '#ef4444'
  return (
    <div className="flex flex-col items-center justify-center" aria-label={pct != null ? `Overall score ${pct} percent` : 'No evaluated score yet'}>
      <svg viewBox="0 0 110 110" className="h-28 w-28">
        <circle cx="55" cy="55" r={r} fill="none" stroke="var(--to-border)" strokeWidth="10" />
        <circle
          cx="55"
          cy="55"
          r={r}
          fill="none"
          stroke={stroke}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          transform="rotate(-90 55 55)"
        />
        <text x="55" y="53" textAnchor="middle" className="fill-[var(--to-text)] text-xl font-bold">
          {pct != null ? `${pct}%` : '—'}
        </text>
        <text x="55" y="70" textAnchor="middle" className="fill-[var(--to-text-muted)] text-[10px]">
          {scoreOutOf10 != null ? `${scoreOutOf10}/10` : 'No score'}
        </text>
      </svg>
    </div>
  )
}

function PriorityBadge({ priority }) {
  const map = {
    critical: 'bg-red-100 text-red-700 dark:bg-red-500/20 dark:text-red-300',
    high: 'bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300',
    medium: 'bg-sky-100 text-sky-700 dark:bg-sky-500/20 dark:text-sky-300',
    low: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300',
    insufficient_evidence: 'bg-gray-100 text-gray-600 dark:bg-white/10 dark:text-gray-300',
  }
  return (
    <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize ${map[priority] || map.insufficient_evidence}`}>
      {String(priority || 'insufficient_evidence').replaceAll('_', ' ')}
    </span>
  )
}

export default function InterviewAnalytics() {
  const [tab, setTab] = useState('overview')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filters, setFilters] = useState({
    days: '',
    interview_type: '',
    difficulty: '',
    feedback_mode: '',
    role_id: '',
    company_id: '',
  })
  const [selectedSkill, setSelectedSkill] = useState(null)
  const [compareA, setCompareA] = useState('')
  const [compareB, setCompareB] = useState('')
  const [plan, setPlan] = useState(null)
  const [planDays, setPlanDays] = useState(7)
  const [creatingPlan, setCreatingPlan] = useState(false)

  const loadAnalytics = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const params = {}
      Object.entries(filters).forEach(([k, v]) => {
        if (v) params[k] = v
      })
      const d = await getFullInterviewAnalytics(params)
      setData(d)
      if (d?.trend?.length >= 2) {
        setCompareA((prev) => prev || d.trend[d.trend.length - 2].id)
        setCompareB((prev) => prev || d.trend[d.trend.length - 1].id)
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load interview analytics.')
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    loadAnalytics()
  }, [loadAnalytics])

  function resetFilters() {
    setFilters({
      days: '',
      interview_type: '',
      difficulty: '',
      feedback_mode: '',
      role_id: '',
      company_id: '',
    })
  }

  async function handleGeneratePlan() {
    setCreatingPlan(true)
    try {
      const res = await generateImprovementPlan({ duration_days: planDays, daily_minutes: 60 })
      setPlan(res)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not generate improvement plan.')
    } finally {
      setCreatingPlan(false)
    }
  }

  const ov = data?.overview || {}
  const radarData = Object.entries(data?.dimension_averages || {}).map(([name, val]) => ({
    dimension: name.replaceAll('_', ' '),
    score: Number(val),
  }))

  const itemA = data?.trend?.find((t) => t.id === compareA)
  const itemB = data?.trend?.find((t) => t.id === compareB)
  const compareRadar =
    itemA && itemB
      ? Array.from(
          new Set([
            ...Object.keys(itemA.dimension_scores || {}),
            ...Object.keys(itemB.dimension_scores || {}),
          ])
        ).map((dim) => ({
          dimension: dim.replaceAll('_', ' '),
          first: Number((itemA.dimension_scores || {})[dim] ?? 0),
          second: Number((itemB.dimension_scores || {})[dim] ?? 0),
        }))
      : []

  return (
    <AppLayout title="Interview Analytics">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <Link to={ROUTES.MOCK_INTERVIEWS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Mock Interviews
            </Link>
            <h1 className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">Interview Analytics</h1>
            <p className="text-sm text-[var(--to-text-muted)]">
              Evidence-based performance intelligence across your completed mock interviews.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to={ROUTES.MOCK_INTERVIEWS_SAVED} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]">
              Saved Questions
            </Link>
            <Link to={ROUTES.MOCK_INTERVIEWS_CREATE} className="rounded-xl bg-[var(--to-primary)] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90">
              Start Mock Interview
            </Link>
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3">
          <select aria-label="Time range" value={filters.days} onChange={(e) => setFilters((f) => ({ ...f, days: e.target.value }))} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]">
            <option value="">All time</option>
            <option value="7">Last 7 days</option>
            <option value="30">Last 30 days</option>
            <option value="90">Last 90 days</option>
          </select>
          <select aria-label="Interview type" value={filters.interview_type} onChange={(e) => setFilters((f) => ({ ...f, interview_type: e.target.value }))} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]">
            <option value="">All types</option>
            <option value="technical">Technical</option>
            <option value="behavioral">Behavioral</option>
            <option value="project">Project</option>
            <option value="resume">Resume</option>
            <option value="company">Company</option>
            <option value="role">Role</option>
            <option value="assessment">Assessment</option>
            <option value="mixed">Mixed</option>
          </select>
          <select aria-label="Difficulty" value={filters.difficulty} onChange={(e) => setFilters((f) => ({ ...f, difficulty: e.target.value }))} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]">
            <option value="">All difficulties</option>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
            <option value="mixed">Mixed</option>
          </select>
          <select aria-label="Feedback mode" value={filters.feedback_mode} onChange={(e) => setFilters((f) => ({ ...f, feedback_mode: e.target.value }))} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]">
            <option value="">All modes</option>
            <option value="practice">Practice</option>
            <option value="simulation">Simulation</option>
          </select>
          <button type="button" onClick={resetFilters} className="ml-auto inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-2.5 py-1.5 text-xs font-medium text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            <RotateCcw className="h-3 w-3" aria-hidden="true" />
            Reset Filters
          </button>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        {!loading && !data?.has_data ? (
          <div className="rounded-2xl border border-dashed border-[var(--to-border)] bg-[var(--to-surface)] p-12 text-center">
            <BarChart3 className="mx-auto h-10 w-10 text-[var(--to-text-muted)]" aria-hidden="true" />
            <h2 className="mt-3 font-semibold text-[var(--to-text)]">No interview analytics yet</h2>
            <p className="mt-1 text-sm text-[var(--to-text-muted)]">
              Complete a mock interview to unlock performance trends, skill intelligence, and personalized recommendations.
            </p>
            <Link to={ROUTES.MOCK_INTERVIEWS_CREATE} className="mt-4 inline-flex rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white">
              Start mock interview
            </Link>
          </div>
        ) : data && (
          <>
            {/* 6 Tabs */}
            <div role="tablist" aria-label="Interview analytics sections" className="flex flex-wrap gap-1.5 border-b border-[var(--to-border)] pb-2">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  role="tab"
                  type="button"
                  aria-selected={tab === t.id}
                  onClick={() => setTab(t.id)}
                  className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                    tab === t.id
                      ? 'bg-[var(--to-primary)] text-white'
                      : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {/* TAB 1: OVERVIEW */}
            {tab === 'overview' && (
              <div className="space-y-6">
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="flex items-center justify-center rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 sm:row-span-2">
                    <ScoreGauge scoreOutOf10={ov.average_score} />
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                    <p className="text-xs text-[var(--to-text-muted)]">Completed / Total</p>
                    <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{ov.completed_count ?? 0} / {ov.total_interviews ?? 0}</p>
                    <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">{ov.practice_count ?? 0} practice · {ov.simulation_count ?? 0} simulation</p>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                    <p className="text-xs text-[var(--to-text-muted)]">Best / Latest Score</p>
                    <p className="mt-1 font-display text-2xl font-bold text-[var(--to-primary)]">
                      {ov.best_score != null ? `${ov.best_score}/10` : '—'}
                    </p>
                    <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">
                      Latest: {ov.latest_score != null ? `${ov.latest_score}/10` : '—'}
                      {ov.improvement_percentage_points != null && ` (${ov.improvement_percentage_points >= 0 ? '+' : ''}${ov.improvement_percentage_points} pts)`}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                    <p className="text-xs text-[var(--to-text-muted)]">Evaluation Coverage</p>
                    <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{ov.evaluation_coverage_pct ?? 0}%</p>
                    <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">{ov.total_evaluated_questions ?? 0} / {ov.total_questions_answered ?? 0} answered</p>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                    <p className="text-xs text-[var(--to-text-muted)]">Practice Streak</p>
                    <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{ov.current_streak_days ?? 0}d</p>
                    <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">Longest: {ov.longest_streak_days ?? 0}d · {Math.round((ov.total_practice_seconds ?? 0) / 60)}m total</p>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                    <p className="text-xs text-[var(--to-text-muted)]">Strongest Skill</p>
                    <p className="mt-1 text-sm font-semibold text-emerald-600 dark:text-emerald-400">
                      {ov.strongest_skill ? `${ov.strongest_skill.skill_name} (${ov.strongest_skill.score}/10)` : '—'}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                    <p className="text-xs text-[var(--to-text-muted)]">Weakest Skill</p>
                    <p className="mt-1 text-sm font-semibold text-amber-600 dark:text-amber-400">
                      {ov.weakest_skill ? `${ov.weakest_skill.skill_name} (${ov.weakest_skill.score}/10)` : '—'}
                    </p>
                  </div>
                </div>

                <div className="grid gap-5 lg:grid-cols-2">
                  {radarData.length > 0 && (
                    <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                      <h2 className="text-sm font-semibold text-[var(--to-text)]">Multidimensional Rubric Profile (/10)</h2>
                      <div className="mt-2 h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <RadarChart data={radarData}>
                            <PolarGrid stroke="var(--to-border)" />
                            <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 10 }} />
                            <Tooltip />
                            <Radar dataKey="score" stroke="#14b8a6" fill="#14b8a6" fillOpacity={0.3} />
                          </RadarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}

                  {data.performance_distribution?.some((x) => x.count > 0) && (
                    <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                      <h2 className="text-sm font-semibold text-[var(--to-text)]">Answer Performance Distribution</h2>
                      <div className="mt-2 h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <PieChart>
                            <Pie data={data.performance_distribution.filter((x) => x.count > 0)} dataKey="count" nameKey="band" innerRadius={48} outerRadius={80} paddingAngle={2}>
                              {data.performance_distribution.filter((x) => x.count > 0).map((entry) => (
                                <Cell key={entry.band} fill={entry.color} />
                              ))}
                            </Pie>
                            <Tooltip />
                            <Legend wrapperStyle={{ fontSize: 11 }} />
                          </PieChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}
                </div>

                {data.status_breakdown?.length > 0 && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                    <h2 className="text-sm font-semibold text-[var(--to-text)]">Evaluated, Skipped & Pending Breakdown</h2>
                    <div className="mt-2 h-60">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={data.status_breakdown}>
                          <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                          <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                          <YAxis allowDecimals={false} />
                          <Tooltip />
                          <Legend wrapperStyle={{ fontSize: 11 }} />
                          <Bar dataKey="evaluated" stackId="a" fill="#10b981" />
                          <Bar dataKey="skipped" stackId="a" fill="#f59e0b" />
                          <Bar dataKey="pending" stackId="a" fill="#6366f1" />
                          <Bar dataKey="unavailable" stackId="a" fill="#94a3b8" />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* TAB 2: SKILL INTELLIGENCE */}
            {tab === 'skills' && (
              <div className="space-y-6">
                {data.skill_breakdown?.length > 0 && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                    <h2 className="text-sm font-semibold text-[var(--to-text)]">Skill-wise Evaluated Scores (/10)</h2>
                    <div className="mt-3" style={{ height: Math.max(220, data.skill_breakdown.length * 36) }}>
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={data.skill_breakdown} layout="vertical" margin={{ left: 20, right: 20 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                          <XAxis type="number" domain={[0, 10]} />
                          <YAxis type="category" dataKey="skill_name" width={130} tick={{ fontSize: 11 }} />
                          <Tooltip />
                          <Bar dataKey="score" radius={[0, 6, 6, 0]}>
                            {data.skill_breakdown.map((entry) => (
                              <Cell key={entry.skill_name} fill={entry.score >= 7.5 ? '#10b981' : entry.score >= 5 ? '#14b8a6' : '#f59e0b'} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}

                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {(data.weaknesses?.weaknesses || []).map((w) => (
                    <button
                      key={w.skill_name}
                      type="button"
                      onClick={() => setSelectedSkill(w)}
                      className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 text-left hover:border-[var(--to-primary)]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-[var(--to-text)]">{w.skill_name}</span>
                        <PriorityBadge priority={w.priority} />
                      </div>
                      <p className="mt-1 text-xs text-[var(--to-text-muted)]">
                        {w.average_score}/10 · {w.evaluated_count} evaluated Q(s) · {w.trend_direction}
                      </p>
                      <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">{w.recommended_action}</p>
                    </button>
                  ))}
                </div>

                {selectedSkill && (
                  <div className="rounded-2xl border border-[var(--to-primary)]/40 bg-[var(--to-surface)] p-5">
                    <div className="flex items-center justify-between">
                      <h3 className="font-semibold text-[var(--to-text)]">Skill Drill-Down: {selectedSkill.skill_name}</h3>
                      <button type="button" onClick={() => setSelectedSkill(null)} className="text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">Close</button>
                    </div>
                    <p className="mt-1 text-xs text-[var(--to-text-muted)]">
                      Recurring missing concepts: {selectedSkill.recurring_missing_concepts?.join(', ') || 'None recorded yet.'}
                    </p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Link to={`${ROUTES.MOCK_INTERVIEWS_CREATE}?mode=technical`} className="rounded-lg bg-[var(--to-primary)] px-3 py-1.5 text-xs font-semibold text-white">
                        Practice Targeted Interview
                      </Link>
                      <Link to={ROUTES.PRACTICE_TESTS_CREATE} className="rounded-lg border border-[var(--to-border)] px-3 py-1.5 text-xs font-semibold text-[var(--to-text)]">
                        Take Practice Test
                      </Link>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* TAB 3: QUESTION ANALYSIS */}
            {tab === 'questions' && (
              <div className="space-y-6">
                <div className="grid gap-5 lg:grid-cols-2">
                  {data.difficulty_performance?.length > 0 && (
                    <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                      <h2 className="text-sm font-semibold text-[var(--to-text)]">Difficulty-wise Average Score (/10)</h2>
                      <div className="mt-2 h-56">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={data.difficulty_performance}>
                            <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                            <XAxis dataKey="difficulty" />
                            <YAxis domain={[0, 10]} />
                            <Tooltip />
                            <Bar dataKey="average_score" fill="#6366f1" radius={[6, 6, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}

                  {data.duration_vs_score?.length > 0 && (
                    <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                      <h2 className="text-sm font-semibold text-[var(--to-text)]">Answer Duration vs Score</h2>
                      <div className="mt-2 h-56">
                        <ResponsiveContainer width="100%" height="100%">
                          <ScatterChart>
                            <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                            <XAxis type="number" dataKey="duration_seconds" name="Seconds" unit="s" />
                            <YAxis type="number" dataKey="score" name="Score" domain={[0, 10]} />
                            <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                            <Scatter name="Answers" data={data.duration_vs_score} fill="#14b8a6" />
                          </ScatterChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}
                </div>

                {data.question_analysis?.lowest_scoring?.length > 0 && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                    <h2 className="text-sm font-semibold text-[var(--to-text)]">Lowest-Scoring Questions (Priority Review)</h2>
                    <ul className="mt-3 divide-y divide-[var(--to-border)]">
                      {data.question_analysis.lowest_scoring.map((q) => (
                        <li key={q.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs">
                          <div className="min-w-0 flex-1">
                            <p className="font-medium text-[var(--to-text)]">{q.question_text}</p>
                            <p className="text-[var(--to-text-muted)]">{q.interview_title} · {q.difficulty}</p>
                          </div>
                          <div className="flex items-center gap-3">
                            <span className="font-semibold text-amber-600">{q.score}/10</span>
                            <Link to={ROUTES.MOCK_INTERVIEWS_REPORT.replace(':id', q.interview_id)} className="inline-flex items-center gap-1 text-[var(--to-primary)]">
                              Report <ExternalLink className="h-3 w-3" aria-hidden="true" />
                            </Link>
                          </div>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {/* TAB 4: PROGRESS TRENDS */}
            {tab === 'trends' && (
              <div className="space-y-6">
                {data.trend?.length > 0 && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                    <h2 className="text-sm font-semibold text-[var(--to-text)]">Historical Interview Score Trend</h2>
                    <div className="mt-3 h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={data.trend.filter((t) => t.score != null)}>
                          <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                          <XAxis dataKey="title" hide />
                          <YAxis domain={[0, 10]} />
                          <Tooltip />
                          <Line type="monotone" dataKey="score" stroke="#14b8a6" strokeWidth={2.5} dot={{ r: 4 }} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}

                {data.communication_trend?.length > 0 && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                    <h2 className="text-sm font-semibold text-[var(--to-text)]">Technical vs Communication Trend</h2>
                    <div className="mt-3 h-60">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={data.communication_trend}>
                          <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                          <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                          <YAxis domain={[0, 10]} />
                          <Tooltip />
                          <Legend wrapperStyle={{ fontSize: 11 }} />
                          <Line type="monotone" dataKey="technical" stroke="#6366f1" strokeWidth={2} connectNulls={false} />
                          <Line type="monotone" dataKey="communication" stroke="#10b981" strokeWidth={2} connectNulls={false} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}

                {data.activity_heatmap?.length > 0 && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                    <h2 className="text-sm font-semibold text-[var(--to-text)]">Practice Activity Log</h2>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {data.activity_heatmap.map((d) => (
                        <div
                          key={d.date}
                          title={`${d.date}: ${d.count} interview(s)`}
                          className={`h-7 w-7 rounded-md text-[10px] font-semibold flex items-center justify-center ${
                            d.count >= 3 ? 'bg-teal-600 text-white' : d.count === 2 ? 'bg-teal-400 text-white' : 'bg-teal-500/20 text-teal-800 dark:text-teal-200'
                          }`}
                        >
                          {d.count}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* TAB 5: COMPARE */}
            {tab === 'compare' && (
              <div className="space-y-6">
                {data.trend?.length < 2 ? (
                  <div className="rounded-2xl border border-dashed border-[var(--to-border)] bg-[var(--to-surface)] p-10 text-center text-sm text-[var(--to-text-muted)]">
                    Complete at least two mock interviews to compare them side by side.
                  </div>
                ) : (
                  <>
                    <div className="grid gap-3 sm:grid-cols-2">
                      <select aria-label="First interview" value={compareA} onChange={(e) => setCompareA(e.target.value)} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs text-[var(--to-text)]">
                        {data.trend.map((t) => <option key={t.id} value={t.id}>{t.title} ({t.score != null ? `${t.score}/10` : 'N/A'})</option>)}
                      </select>
                      <select aria-label="Second interview" value={compareB} onChange={(e) => setCompareB(e.target.value)} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs text-[var(--to-text)]">
                        {data.trend.map((t) => <option key={t.id} value={t.id}>{t.title} ({t.score != null ? `${t.score}/10` : 'N/A'})</option>)}
                      </select>
                    </div>
                    {itemA && itemB && (
                      <div className="grid gap-5 lg:grid-cols-2">
                        <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-2 text-xs">
                          <h3 className="text-sm font-semibold text-[var(--to-text)]">Comparison Summary</h3>
                          <p className="text-[var(--to-text-muted)]">
                            Rubric versions: {itemA.rubric_version} vs {itemB.rubric_version}
                            {itemA.rubric_version !== itemB.rubric_version && ' (Note: weights differ across versions)'}
                          </p>
                          <p><strong>{itemA.title}:</strong> {itemA.score != null ? `${itemA.score}/10` : 'Not evaluated'} · {itemA.difficulty} · {itemA.interview_type}</p>
                          <p><strong>{itemB.title}:</strong> {itemB.score != null ? `${itemB.score}/10` : 'Not evaluated'} · {itemB.difficulty} · {itemB.interview_type}</p>
                          {itemA.score != null && itemB.score != null && (
                            <p className="font-semibold text-[var(--to-primary)]">
                              Delta: {(itemB.score - itemA.score >= 0 ? '+' : '')}{(itemB.score - itemA.score).toFixed(2)} / 10
                            </p>
                          )}
                        </div>
                        {compareRadar.length > 0 && (
                          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                            <h3 className="text-sm font-semibold text-[var(--to-text)]">Dimension Overlay Radar</h3>
                            <div className="mt-2 h-64">
                              <ResponsiveContainer width="100%" height="100%">
                                <RadarChart data={compareRadar}>
                                  <PolarGrid stroke="var(--to-border)" />
                                  <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 10 }} />
                                  <Tooltip />
                                  <Legend wrapperStyle={{ fontSize: 11 }} />
                                  <Radar name="First" dataKey="first" stroke="#6366f1" fill="#6366f1" fillOpacity={0.2} />
                                  <Radar name="Second" dataKey="second" stroke="#14b8a6" fill="#14b8a6" fillOpacity={0.25} />
                                </RadarChart>
                              </ResponsiveContainer>
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </>
                )}
              </div>
            )}

            {/* TAB 6: AI RECOMMENDATIONS */}
            {tab === 'recommendations' && (
              <div className="space-y-6">
                <div className="rounded-2xl border border-teal-500/30 bg-teal-500/5 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <h2 className="flex items-center gap-2 text-sm font-semibold text-[var(--to-text)]">
                        <Sparkles className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                        Personalized Improvement Plan Generator
                      </h2>
                      <p className="mt-0.5 text-xs text-[var(--to-text-muted)]">
                        Deterministic daily schedule built from your evaluated weaknesses and TalentOrbit learning resources.
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <select aria-label="Plan duration" value={planDays} onChange={(e) => setPlanDays(Number(e.target.value))} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] px-2.5 py-1.5 text-xs text-[var(--to-text)]">
                        <option value={3}>3 days</option>
                        <option value={7}>7 days</option>
                        <option value={14}>14 days</option>
                        <option value={30}>30 days</option>
                      </select>
                      <button
                        type="button"
                        disabled={creatingPlan}
                        onClick={handleGeneratePlan}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50"
                      >
                        <Target className="h-3.5 w-3.5" aria-hidden="true" />
                        {creatingPlan ? 'Generating...' : 'Generate Plan'}
                      </button>
                    </div>
                  </div>
                </div>

                {plan && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3">
                    <h3 className="font-semibold text-[var(--to-text)]">{plan.title}</h3>
                    <p className="text-xs text-[var(--to-text-muted)]">{plan.summary}</p>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {plan.activities.map((a) => (
                        <div key={a.id} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-xs">
                          <p className="font-semibold text-[var(--to-text)]">Day {a.day_number}: {a.title}</p>
                          <p className="mt-0.5 text-[var(--to-text-muted)]">{a.description} ({a.estimated_minutes}m)</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {data.weaknesses?.frequently_missed_concepts?.length > 0 && (
                  <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                    <h3 className="text-sm font-semibold text-[var(--to-text)]">Frequently Missed Concepts</h3>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {data.weaknesses.frequently_missed_concepts.map((c) => (
                        <span key={c.concept} className="rounded-full bg-amber-500/10 px-3 py-1 text-xs font-medium text-amber-800 dark:text-amber-300">
                          {c.concept} ({c.count}×)
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </AppLayout>
  )
}
