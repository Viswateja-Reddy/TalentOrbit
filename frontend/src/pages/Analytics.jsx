import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import {
  CheckCircle2,
  Download,
  Flame,
  Plus,
  Sparkles,
  Trash2,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  createGoal,
  deleteGoal,
  downloadAnalyticsReport,
  downloadCustomAnalyticsReport,
  generateAnalyticsInsights,
  getAnalyticsHeatmap,
  getAnalyticsInsights,
  getAnalyticsOptions,
  getAnalyticsOverview,
  getAnalyticsProjections,
  getAnalyticsTimeline,
  getCrossModuleIntelligence,
  compareAnalyticsPeriods,
  listGoals,
} from '../services/analyticsService.js'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'skills', label: 'Skills & Proficiency' },
  { id: 'learning', label: 'Learning & Roadmaps' },
  { id: 'assessments', label: 'Assessments' },
  { id: 'interviews', label: 'Mock Interviews' },
  { id: 'readiness', label: 'Career Readiness' },
  { id: 'predictions', label: 'Predictions & Outlook' },
  { id: 'compare', label: 'Compare Periods' },
  { id: 'activity', label: 'Activity & Consistency' },
  { id: 'goals', label: 'Goals & Milestones' },
  { id: 'insights', label: 'AI Insights' },
  { id: 'reports', label: 'Report Builder' },
]

const HEAT_COLORS = [
  'bg-[var(--to-surface-elevated)]',
  'bg-indigo-200 dark:bg-indigo-900/70',
  'bg-indigo-400 dark:bg-indigo-700',
  'bg-teal-500 dark:bg-teal-600',
  'bg-emerald-600 dark:bg-emerald-500',
]

export default function Analytics() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [tab, setTab] = useState(searchParams.get('tab') || 'overview')
  const [range, setRange] = useState(searchParams.get('range') || 'all')
  const [roleId, setRoleId] = useState(searchParams.get('role_id') || '')
  const [options, setOptions] = useState({ roles: [], ranges: ['7d', '30d', '90d', '180d', '365d', 'all'] })
  const [ov, setOv] = useState(null)
  const [heatmap, setHeatmap] = useState(null)
  const [timeline, setTimeline] = useState([])
  const [crossModule, setCrossModule] = useState(null)
  const [goals, setGoals] = useState([])
  const [insights, setInsights] = useState(null)
  const [aiConsent, setAiConsent] = useState(false)
  const [newGoalTitle, setNewGoalTitle] = useState('')
  const [newGoalType, setNewGoalType] = useState('assessments_completed')
  const [newGoalTarget, setNewGoalTarget] = useState(5)
  const [newGoalMode, setNewGoalMode] = useState('additional')
  const [horizonDays, setHorizonDays] = useState(60)
  const [projData, setProjData] = useState(null)
  const [compareA, setCompareA] = useState('30d')
  const [compareB, setCompareB] = useState('90d')
  const [compareRes, setCompareRes] = useState(null)
  const [reportTitle, setReportTitle] = useState('My TalentOrbit Analytics Report')
  const [reportSections, setReportSections] = useState(['readiness', 'skills', 'learning', 'assessments', 'interviews', 'insights', 'methodology'])
  const [heatmapDays, setHeatmapDays] = useState(180)
  const [selectedDay, setSelectedDay] = useState(null)
  const [skillQuery, setSkillQuery] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  const loadAll = useCallback(async (selRole, selRange) => {
    setError('')
    try {
      const params = { range: selRange }
      if (selRole) params.role_id = selRole
      const [o, hm, tl, cm, g, ins] = await Promise.all([
        getAnalyticsOverview(params),
        getAnalyticsHeatmap(180),
        getAnalyticsTimeline(30),
        getCrossModuleIntelligence(),
        listGoals(),
        getAnalyticsInsights(selRole ? { role_id: selRole } : {}),
      ])
      setOv(o)
      setHeatmap(hm)
      setTimeline(tl.timeline || [])
      setCrossModule(cm)
      setGoals(g.goals || [])
      setInsights(ins)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load analytics data.')
    }
  }, [])

  useEffect(() => {
    document.title = 'Analytics — TalentOrbit'
    getAnalyticsOptions()
      .then((opts) => {
        setOptions(opts)
        const defRole = roleId || opts.default_role_id || opts.roles?.[0]?.id || ''
        if (!roleId && defRole) setRoleId(defRole)
        return loadAll(defRole, range)
      })
      .catch((err) => setError(err?.response?.data?.detail || 'Could not load analytics options.'))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function changeTab(nextTab) {
    setTab(nextTab)
    const next = new URLSearchParams(searchParams)
    next.set('tab', nextTab)
    setSearchParams(next, { replace: true })
  }

  async function handleCreateGoal(e) {
    e.preventDefault()
    if (!newGoalTitle.trim()) return
    setBusy(true)
    try {
      await createGoal({
        title: newGoalTitle.trim(),
        goal_type: newGoalType,
        target_value: Number(newGoalTarget),
        target_mode: newGoalMode,
        role_id: roleId || null,
      })
      setNewGoalTitle('')
      const g = await listGoals()
      setGoals(g.goals || [])
      setNotice('Goal created and synced with your live metrics.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not create goal.')
    } finally {
      setBusy(false)
    }
  }

  async function handleDeleteGoal(id) {
    try {
      await deleteGoal(id)
      const g = await listGoals()
      setGoals(g.goals || [])
      setNotice('Goal deleted.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not delete goal.')
    }
  }

  async function handleRefreshInsights() {
    setBusy(true)
    try {
      const res = await generateAnalyticsInsights({
        role_id: roleId || null,
        ai_consent: aiConsent,
        force_refresh: true,
      })
      setInsights(res)
      setNotice(res.generation_mode === 'ai_groq' ? 'AI insights refreshed.' : 'Deterministic insights refreshed.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not generate insights.')
    } finally {
      setBusy(false)
    }
  }

  async function handleExport(fmt) {
    setBusy(true)
    try {
      await downloadAnalyticsReport(fmt, { role_id: roleId || null, range_key: range, ai_consent: aiConsent })
      setNotice(`Downloaded ${fmt.toUpperCase()} analytics report.`)
    } catch (err) {
      setError(err?.response?.data?.detail || `Could not export ${fmt.toUpperCase()}.`)
    } finally {
      setBusy(false)
    }
  }

  const kpis = ov?.kpis || {}
  const filteredSkills = (ov?.skills?.skills || []).filter((s) =>
    s.skill_name.toLowerCase().includes(skillQuery.trim().toLowerCase())
  )

  return (
    <AppLayout title="Analytics">
      <div className="mx-auto max-w-7xl space-y-5 text-xs">
        {/* Header + Global Filters */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="font-display text-2xl font-bold text-[var(--to-text)]">Advanced Analytics</h1>
            <p className="text-[var(--to-text-muted)]">Unified cross-module intelligence across skills, learning, assessments, interviews, and career readiness.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Analytics role filter"
              value={roleId}
              onChange={(e) => {
                setRoleId(e.target.value)
                loadAll(e.target.value, range)
              }}
              className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-1.5"
            >
              {options.roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
            <select
              aria-label="Analytics date range filter"
              value={range}
              onChange={(e) => {
                setRange(e.target.value)
                loadAll(roleId, e.target.value)
              }}
              className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-1.5"
            >
              {(options.ranges || []).map((rk) => <option key={rk} value={rk}>{rk === 'all' ? 'All time' : `Last ${rk}`}</option>)}
            </select>
          </div>
        </div>

        {notice && <div className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-2 text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-500/10 dark:text-emerald-300">{notice}</div>}
        {error && <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-2 text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">{error}</div>}

        {/* 10 Primary Tabs */}
        <div role="tablist" aria-label="Analytics sections" className="flex flex-wrap gap-1.5 border-b border-[var(--to-border)] pb-2">
          {TABS.map((t) => (
            <button
              key={t.id}
              role="tab"
              type="button"
              aria-selected={tab === t.id}
              onClick={() => changeTab(t.id)}
              className={`rounded-xl px-3 py-1.5 text-[11px] font-semibold transition ${
                tab === t.id ? 'bg-[var(--to-primary)] text-white' : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* 1. OVERVIEW */}
        {tab === 'overview' && ov && (
          <div className="space-y-5">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                <p className="text-[var(--to-text-muted)]">Career Readiness</p>
                <p className="mt-1 font-display text-2xl font-bold text-indigo-600">{kpis.readiness_score != null ? `${kpis.readiness_score}%` : '—'}</p>
              </div>
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                <p className="text-[var(--to-text-muted)]">Demonstrated Skills</p>
                <p className="mt-1 font-display text-2xl font-bold text-teal-600">{kpis.demonstrated_skills}/{kpis.total_skills}</p>
              </div>
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                <p className="text-[var(--to-text-muted)]">Assessments / Interviews</p>
                <p className="mt-1 font-display text-2xl font-bold">{kpis.assessment_avg_score != null ? `${kpis.assessment_avg_score}%` : '—'} / {kpis.interview_avg_score != null ? `${kpis.interview_avg_score}%` : '—'}</p>
              </div>
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                <p className="text-[var(--to-text-muted)]">Roadmap Effort</p>
                <p className="mt-1 font-display text-2xl font-bold text-emerald-600">{kpis.roadmap_effort_pct}%</p>
              </div>
            </div>

            {crossModule?.findings?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-2.5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Cross-Module Intelligence</h2>
                {crossModule.findings.map((f, idx) => (
                  <div key={idx} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                    <div>
                      <p className="font-semibold text-[var(--to-text)]">{f.title}</p>
                      <p className="text-[11px] text-[var(--to-text-muted)]">{f.detail}</p>
                    </div>
                    <Link to={f.route} className="rounded-lg bg-[var(--to-primary)] px-3 py-1 font-semibold text-white">{f.action}</Link>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 2. SKILLS & PROFICIENCY */}
        {tab === 'skills' && ov?.skills && (
          <div className="space-y-5">
            <div className="grid gap-5 lg:grid-cols-2">
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Skill Proficiency Radar (Top 8)</h2>
                <div className="mt-2 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={ov.skills.radar}>
                      <PolarGrid />
                      <PolarAngleAxis dataKey="skill" tick={{ fontSize: 10 }} />
                      <PolarRadiusAxis domain={[0, 100]} />
                      <Radar name="Self-Reported" dataKey="self_reported" stroke="#94a3b8" fill="#94a3b8" fillOpacity={0.2} />
                      <Radar name="Demonstrated" dataKey="demonstrated" stroke="#0d9488" fill="#0d9488" fillOpacity={0.35} />
                      <Radar name="Estimated" dataKey="estimated" stroke="#4f46e5" fill="#4f46e5" fillOpacity={0.2} />
                      <Legend wrapperStyle={{ fontSize: 10 }} />
                      <Tooltip />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Evidence Confidence Matrix</h2>
                <div className="mt-2 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <ScatterChart>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                      <XAxis type="number" dataKey="x" name="Demonstrated %" domain={[0, 100]} />
                      <YAxis type="number" dataKey="y" name="Confidence %" domain={[0, 100]} />
                      <ZAxis type="number" dataKey="z" range={[60, 260]} />
                      <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                      <Scatter name="Skills" data={ov.skills.evidence_matrix} fill="#4f46e5" />
                    </ScatterChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Skill Intelligence Table ({filteredSkills.length})</h2>
                <div className="flex gap-2">
                  <input value={skillQuery} onChange={(e) => setSkillQuery(e.target.value)} placeholder="Search skills…" className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1 text-[11px]" />
                  <Link to={ROUTES.CAREER_TWIN} className="rounded-lg border border-[var(--to-border)] px-2.5 py-1 text-[11px] font-semibold">Open Skill Galaxy →</Link>
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[11px]">
                  <thead className="border-b border-[var(--to-border)] text-[var(--to-text-muted)]">
                    <tr><th className="p-2">Skill</th><th className="p-2">Category</th><th className="p-2">Self</th><th className="p-2">Demo</th><th className="p-2">Est</th><th className="p-2">Conf</th><th className="p-2">Freshness</th></tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--to-border)]">
                    {filteredSkills.map((s) => (
                      <tr key={s.skill_id}>
                        <td className="p-2 font-semibold">{s.skill_name}</td>
                        <td className="p-2 text-[var(--to-text-muted)]">{s.category}</td>
                        <td className="p-2">{s.self_reported != null ? `${Math.round(s.self_reported)}%` : '—'}</td>
                        <td className="p-2 font-semibold">{s.demonstrated != null ? `${Math.round(s.demonstrated)}%` : '—'}</td>
                        <td className="p-2">{s.estimated != null ? `${Math.round(s.estimated)}%` : '—'}</td>
                        <td className="p-2">{Math.round(s.confidence)}%</td>
                        <td className="p-2 capitalize">{s.freshness_status.replaceAll('_', ' ')}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* 3. LEARNING & ROADMAPS */}
        {tab === 'learning' && ov?.learning && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Effort-Weighted Roadmap Progress ({ov.learning.effort_weighted_progress_pct}%)</h2>
            <div className="grid gap-3 sm:grid-cols-4">
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Roadmaps</p><p className="text-xl font-bold">{ov.learning.roadmaps_count}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Tasks Done</p><p className="text-xl font-bold">{ov.learning.completed_tasks}/{ov.learning.total_tasks}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Overdue</p><p className="text-xl font-bold text-amber-600">{ov.learning.overdue_tasks}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Effort Completed</p><p className="text-xl font-bold text-teal-600">{Math.round(ov.learning.completed_effort_minutes / 60)}h</p></div>
            </div>
            {ov.learning.weekly_workload?.length > 0 && (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ov.learning.weekly_workload}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="week" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="planned_hours" name="Planned hrs" fill="#94a3b8" />
                    <Bar dataKey="completed_hours" name="Completed hrs" fill="#0d9488" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}

        {/* 4. ASSESSMENTS */}
        {tab === 'assessments' && ov?.assessments && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Assessment Performance Analytics</h2>
            <div className="grid gap-3 sm:grid-cols-4">
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Completed</p><p className="text-xl font-bold">{ov.assessments.completed_tests}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Average Score</p><p className="text-xl font-bold text-indigo-600">{ov.assessments.average_score != null ? `${ov.assessments.average_score}%` : '—'}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Weighted Q Accuracy</p><p className="text-xl font-bold text-teal-600">{ov.assessments.weighted_question_accuracy_pct != null ? `${ov.assessments.weighted_question_accuracy_pct}%` : '—'}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Unweighted Test Avg</p><p className="text-xl font-bold">{ov.assessments.unweighted_average_test_accuracy_pct != null ? `${ov.assessments.unweighted_average_test_accuracy_pct}%` : '—'}</p></div>
            </div>
            {ov.assessments.score_trend?.length > 0 && (
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={ov.assessments.score_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="date" />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Line type="monotone" dataKey="score" name="Score %" stroke="#4f46e5" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}

        {/* 5. MOCK INTERVIEWS */}
        {tab === 'interviews' && ov?.interviews && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Mock Interview Analytics</h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Evaluated / Completed</p><p className="text-xl font-bold">{ov.interviews.evaluated_interviews} / {ov.interviews.completed_interviews}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Evaluated Avg Score</p><p className="text-xl font-bold text-teal-600">{ov.interviews.average_score != null ? `${ov.interviews.average_score}%` : '—'}</p></div>
              <div className="rounded-xl bg-[var(--to-bg)] p-3"><p className="text-[var(--to-text-muted)]">Evaluation Coverage</p><p className="text-xl font-bold">{ov.interviews.evaluation_coverage_pct}%</p></div>
            </div>
            {ov.interviews.score_trend?.length > 0 && (
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={ov.interviews.score_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="date" />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Line type="monotone" dataKey="score" name="Interview Score %" stroke="#0d9488" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}

        {/* 6. CAREER READINESS */}
        {tab === 'readiness' && ov && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">Career Readiness Trend & Projections</h2>
              <Link to={ROUTES.CAREER_READINESS} className="text-[11px] font-semibold text-[var(--to-primary)]">Open What-If Simulator →</Link>
            </div>
            {ov.readiness_history?.length > 0 && (
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={ov.readiness_history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="created_at" tickFormatter={(v) => String(v || '').slice(0, 10)} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Line type="monotone" dataKey="readiness_score" name="Actual Readiness %" stroke="#4f46e5" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
            {ov.projection?.available && (
              <div className="h-56">
                <p className="mb-1 text-[11px] font-semibold text-[var(--to-text-muted)]">Conservative Projection (Dashed — Heuristic Only)</p>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={ov.projection.points}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="week" tickFormatter={(w) => `W+${w}`} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="conservative" stroke="#94a3b8" strokeDasharray="4 4" />
                    <Line type="monotone" dataKey="expected" stroke="#0d9488" strokeDasharray="5 5" strokeWidth={2} />
                    <Line type="monotone" dataKey="optimistic" stroke="#4f46e5" strokeDasharray="4 4" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}

        {/* 7. ACTIVITY & CONSISTENCY (GITHUB-STYLE HEATMAP) */}
        {tab === 'activity' && heatmap && (
          <div className="space-y-5">
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="flex items-center gap-1.5 text-sm font-semibold text-[var(--to-text)]">
                  <Flame className="h-4 w-4 text-amber-500" /> Learning Activity Heatmap ({heatmapDays} Days)
                </h2>
                <select
                  aria-label="Heatmap window"
                  value={heatmapDays}
                  onChange={async (e) => {
                    const d = Number(e.target.value)
                    setHeatmapDays(d)
                    const hm = await getAnalyticsHeatmap(d)
                    setHeatmap(hm)
                  }}
                  className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1 text-[11px]"
                >
                  {[30, 90, 180, 365].map((d) => <option key={d} value={d}>{d} days</option>)}
                </select>
                <div className="flex gap-3 text-[11px] text-[var(--to-text-muted)]">
                  <span>Current streak: <strong className="text-[var(--to-text)]">{heatmap.current_streak}d</strong></span>
                  <span>Longest: <strong className="text-[var(--to-text)]">{heatmap.longest_streak}d</strong></span>
                  <span>Active days: <strong className="text-[var(--to-text)]">{heatmap.active_days}</strong></span>
                </div>
              </div>
              <div className="grid grid-cols-15 sm:grid-cols-30 gap-1 overflow-x-auto pb-1">
                {heatmap.heatmap.map((cell) => (
                  <button
                    key={cell.date}
                    type="button"
                    onClick={() => setSelectedDay(cell)}
                    title={`${cell.date}: ${cell.count} activity event(s)`}
                    className={`h-3.5 w-3.5 rounded-sm transition hover:ring-2 hover:ring-indigo-500 ${HEAT_COLORS[cell.level] || HEAT_COLORS[0]}`}
                    aria-label={`${cell.date} ${cell.count} activities`}
                  />
                ))}
              </div>
              {selectedDay && (
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-[11px]">
                  <strong>{selectedDay.date}</strong>: {selectedDay.count} event(s) — {selectedDay.tasks} tasks · {selectedDay.assessments} assessments · {selectedDay.interviews} interviews · {selectedDay.readiness} readiness · {selectedDay.resumes} resumes
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
              <h3 className="text-sm font-semibold text-[var(--to-text)]">Unified Activity Timeline</h3>
              <ul className="mt-3 divide-y divide-[var(--to-border)]">
                {timeline.map((ev) => (
                  <li key={ev.id} className="flex items-center justify-between gap-2 py-2">
                    <Link to={ev.route || ROUTES.ANALYTICS} className="font-medium hover:text-[var(--to-primary)]">{ev.title}</Link>
                    <span className="text-[10px] text-[var(--to-text-muted)]">{String(ev.timestamp || '').slice(0, 10)}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {/* 8. GOALS & MILESTONES */}
        {tab === 'goals' && (
          <div className="space-y-5">
            <form onSubmit={handleCreateGoal} className="flex flex-wrap gap-2 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
              <input value={newGoalTitle} onChange={(e) => setNewGoalTitle(e.target.value)} placeholder="New goal title (e.g. Complete 5 practice tests)..." className="flex-1 rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-1.5" />
              <select value={newGoalType} onChange={(e) => setNewGoalType(e.target.value)} aria-label="Goal type" className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5">
                <option value="assessments_completed">Assessments Completed</option>
                <option value="interviews_completed">Interviews Completed</option>
                <option value="verified_skills">Verified Skills</option>
                <option value="career_readiness">Career Readiness %</option>
                <option value="custom">Custom Goal</option>
              </select>
              <select value={newGoalMode} onChange={(e) => setNewGoalMode(e.target.value)} aria-label="Goal target mode" className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5">
                <option value="additional">+ Additional</option>
                <option value="absolute">Absolute Target</option>
              </select>
              <input type="number" min={1} max={1000} value={newGoalTarget} onChange={(e) => setNewGoalTarget(e.target.value)} className="w-20 rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5" />
              <button type="submit" disabled={busy} className="inline-flex items-center gap-1 rounded-lg bg-[var(--to-primary)] px-3.5 py-1.5 font-semibold text-white">
                <Plus className="h-3.5 w-3.5" /> Create Goal
              </button>
            </form>
            <div className="grid gap-3 md:grid-cols-2">
              {goals.map((g) => (
                <div key={g.id} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-semibold text-[var(--to-text)]">{g.title}</p>
                      <p className="text-[10px] capitalize text-[var(--to-text-muted)]">{g.goal_type.replaceAll('_', ' ')} · {g.status.replaceAll('_', ' ')}</p>
                    </div>
                    <button type="button" onClick={() => handleDeleteGoal(g.id)} className="text-red-500" aria-label={`Delete goal ${g.title}`}><Trash2 className="h-3.5 w-3.5" /></button>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-[var(--to-surface-elevated)]">
                    <div className="h-full rounded-full bg-indigo-500" style={{ width: `${Math.min(100, g.progress_pct)}%` }} />
                  </div>
                  <p className="text-[11px] text-[var(--to-text-muted)]">{g.current_value} / {g.target_value} ({g.progress_pct}%)</p>
                </div>
              ))}
              {goals.length === 0 && <p className="text-[var(--to-text-muted)]">No goals yet — create your first tracked goal above.</p>}
            </div>
          </div>
        )}

        {/* 9. AI INSIGHTS */}
        {tab === 'insights' && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">AnalyticsAgent Insights</h2>
              <div className="flex items-center gap-3">
                <label className="inline-flex items-center gap-1.5 text-[11px]">
                  <input type="checkbox" checked={aiConsent} onChange={(e) => setAiConsent(e.target.checked)} />
                  AI consent
                </label>
                <button type="button" disabled={busy} onClick={handleRefreshInsights} className="inline-flex items-center gap-1 rounded-lg bg-[var(--to-primary)] px-3 py-1.5 font-semibold text-white">
                  <Sparkles className="h-3.5 w-3.5" /> Refresh Insights
                </button>
              </div>
            </div>
            {insights && (
              <>
                <p className="text-[var(--to-text-muted)]">{insights.weekly_summary}</p>
                <div className="grid gap-3 md:grid-cols-2">
                  {(insights.insights || []).map((it, idx) => (
                    <div key={idx} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5 space-y-1.5">
                      <div className="flex justify-between font-semibold">
                        <span>{it.title}</span>
                        <span className="text-[10px] capitalize text-[var(--to-primary)]">{it.priority}</span>
                      </div>
                      <p className="text-[11px] text-[var(--to-text-muted)]">{it.explanation}</p>
                      <p className="inline-flex items-center gap-1 text-[10px] text-teal-700 dark:text-teal-300"><CheckCircle2 className="h-3 w-3" /> {it.recommended_action}</p>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        )}

        {/* 10. REPORTS & EXPORTS (CUSTOM REPORT BUILDER) */}
        {tab === 'reports' && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 space-y-4">
            <h2 className="text-base font-semibold text-[var(--to-text)]">Custom Analytics Report Builder</h2>
            <p className="text-[var(--to-text-muted)]">Select sections and title to generate a tailored multi-page vector PDF, spreadsheet-safe CSV, or versioned JSON.</p>
            <input
              value={reportTitle}
              onChange={(e) => setReportTitle(e.target.value)}
              placeholder="Custom report title…"
              className="w-full max-w-md rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-1.5"
            />
            <div className="flex flex-wrap gap-2">
              {['readiness', 'skills', 'learning', 'assessments', 'interviews', 'insights', 'methodology'].map((sec) => {
                const checked = reportSections.includes(sec)
                return (
                  <label key={sec} className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1 capitalize ${checked ? 'border-[var(--to-primary)] bg-indigo-500/10' : 'border-[var(--to-border)]'}`}>
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={(e) =>
                        setReportSections((prev) =>
                          e.target.checked ? [...prev, sec] : prev.filter((x) => x !== sec)
                        )
                      }
                    />
                    {sec}
                  </label>
                )
              })}
            </div>
            <div className="flex flex-wrap gap-2.5">
              <button
                type="button"
                disabled={busy}
                onClick={async () => {
                  setBusy(true)
                  try {
                    await downloadCustomAnalyticsReport({
                      role_id: roleId || null,
                      range_key: range,
                      ai_consent: aiConsent,
                      title: reportTitle,
                      sections: reportSections,
                    })
                    setNotice('Downloaded custom multi-page PDF report.')
                  } catch (err) {
                    setError(err?.response?.data?.detail || 'Could not export custom PDF.')
                  } finally {
                    setBusy(false)
                  }
                }}
                className="inline-flex items-center gap-2 rounded-xl bg-[var(--to-primary)] px-4 py-2 font-semibold text-white"
              >
                <Download className="h-4 w-4" /> Download Multi-Page PDF
              </button>
              <button type="button" disabled={busy} onClick={() => handleExport('csv')} className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] px-4 py-2 font-semibold">
                <Download className="h-4 w-4" /> Download CSV
              </button>
              <button type="button" disabled={busy} onClick={() => handleExport('json')} className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] px-4 py-2 font-semibold">
                <Download className="h-4 w-4" /> Download JSON
              </button>
            </div>
          </div>
        )}

        {/* PREDICTIONS & OUTLOOK */}
        {tab === 'predictions' && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">Predictions &amp; Outlook (Heuristic Projections)</h2>
              <div className="flex items-center gap-2">
                <select value={horizonDays} onChange={(e) => setHorizonDays(Number(e.target.value))} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1">
                  {[7, 14, 30, 60, 90].map((d) => <option key={d} value={d}>{d} days</option>)}
                </select>
                <button
                  type="button"
                  onClick={async () => {
                    const res = await getAnalyticsProjections({ role_id: roleId || undefined, horizon_days: horizonDays })
                    setProjData(res)
                  }}
                  className="rounded-lg bg-[var(--to-primary)] px-3 py-1 font-semibold text-white"
                >
                  Run Forecast
                </button>
              </div>
            </div>
            {projData?.projection?.available ? (
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={projData.projection.points}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="week" tickFormatter={(w) => `W+${w}`} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="conservative" stroke="#94a3b8" strokeDasharray="4 4" />
                    <Line type="monotone" dataKey="expected" stroke="#0d9488" strokeDasharray="5 5" strokeWidth={2} />
                    <Line type="monotone" dataKey="optimistic" stroke="#4f46e5" strokeDasharray="4 4" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-[var(--to-text-muted)]">Click <strong>Run Forecast</strong> to compute conservative / expected / optimistic readiness bands (requires at least 2 historical snapshots).</p>
            )}
          </div>
        )}

        {/* COMPARE PERIODS */}
        {tab === 'compare' && (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <select value={compareA} onChange={(e) => setCompareA(e.target.value)} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1">
                {['7d', '30d', '90d', '180d', 'all'].map((r) => <option key={r} value={r}>Period A: {r}</option>)}
              </select>
              <span>vs</span>
              <select value={compareB} onChange={(e) => setCompareB(e.target.value)} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1">
                {['7d', '30d', '90d', '180d', 'all'].map((r) => <option key={r} value={r}>Period B: {r}</option>)}
              </select>
              <button
                type="button"
                onClick={async () => {
                  const res = await compareAnalyticsPeriods({ range_a: compareA, range_b: compareB, role_id: roleId || null })
                  setCompareRes(res)
                }}
                className="rounded-lg bg-[var(--to-primary)] px-3 py-1 font-semibold text-white"
              >
                Compare
              </button>
            </div>
            {compareRes && (
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                  <p className="font-semibold">Assessments ({compareRes.assessments.sample_a} vs {compareRes.assessments.sample_b})</p>
                  <p className="text-[var(--to-text-muted)]">Change: {compareRes.assessments.delta.absolute_change ?? '—'} pts</p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                  <p className="font-semibold">Interviews ({compareRes.interviews.sample_a} vs {compareRes.interviews.sample_b})</p>
                  <p className="text-[var(--to-text-muted)]">Change: {compareRes.interviews.delta.absolute_change ?? '—'} pts</p>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  )
}
