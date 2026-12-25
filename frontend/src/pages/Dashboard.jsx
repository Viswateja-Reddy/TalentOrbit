import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'
import {
  Activity,
  ArrowRight,
  Award,
  BarChart3,
  BookOpen,
  CheckCircle2,
  Clock,
  Flame,
  Mic,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { useAuth } from '../hooks/useAuth.js'
import {
  getDashboardOverview,
  getDashboardPreferences,
  saveDashboardPreferences,
  updateActionState,
} from '../services/analyticsService.js'
import { formatDisplayFirstName, getGreetingByLocalTime } from '../utils/profileCompletion.js'

function OrbitalReadinessHero({ readiness, preparation, confidence, band }) {
  const ring = (r, val, color) => {
    const c = 2 * Math.PI * r
    const pct = val != null ? Math.max(0, Math.min(100, Number(val))) : 0
    return (
      <>
        <circle cx="90" cy="90" r={r} fill="none" stroke="var(--to-border)" strokeWidth="8.5" strokeOpacity="0.6" />
        <circle
          cx="90"
          cy="90"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="8.5"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - pct / 100)}
          transform="rotate(-90 90 90)"
          className="transition-[stroke-dashoffset] duration-700 ease-out"
        />
      </>
    )
  }
  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 180 180" className="h-44 w-44" role="img" aria-label={`Career readiness ${readiness ?? 'pending'} percent`}>
        {ring(72, readiness, '#4f46e5')}
        {ring(58, preparation, '#0d9488')}
        {ring(44, confidence, '#10b981')}
        <text x="90" y="88" textAnchor="middle" className="fill-[var(--to-text)] font-heading text-2xl font-bold">
          {readiness != null ? `${Math.round(readiness)}%` : '—'}
        </text>
        <text x="90" y="106" textAnchor="middle" className="fill-[var(--to-text-muted)] text-[10px]">
          {readiness != null ? 'Readiness' : 'Needs data'}
        </text>
      </svg>
      <div className="mt-1 flex flex-wrap justify-center gap-2.5 text-[10px] text-[var(--to-text-muted)]">
        <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-indigo-600" /> Readiness</span>
        <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-teal-600" /> Prep</span>
        <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-emerald-500" /> Confidence</span>
      </div>
      <span className="mt-1.5 rounded-full bg-indigo-500/10 px-2.5 py-0.5 text-[10px] font-semibold capitalize text-indigo-700 dark:text-indigo-300">
        {String(band || 'insufficient_evidence').replaceAll('_', ' ')}
      </span>
    </div>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showCustomize, setShowCustomize] = useState(false)
  const [showReadinessDrawer, setShowReadinessDrawer] = useState(false)
  const [prefs, setPrefs] = useState({ density: 'comfortable', widgets: [] })

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [res, prefRes] = await Promise.all([
        getDashboardOverview(),
        getDashboardPreferences().catch(() => ({ density: 'comfortable', widgets: [] })),
      ])
      setData(res)
      if (prefRes) setPrefs(prefRes)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load your dashboard.')
    } finally {
      setLoading(false)
    }
  }, [])

  const isVisible = (widgetId) => {
    const found = (prefs.widgets || []).find((w) => w.id === widgetId)
    return found ? found.visible !== false : true
  }

  async function toggleWidget(widgetId) {
    const nextWidgets = (prefs.widgets || []).map((w) =>
      w.id === widgetId ? { ...w, visible: !w.visible } : w
    )
    const next = { ...prefs, widgets: nextWidgets }
    setPrefs(next)
    await saveDashboardPreferences(next).catch(() => {})
  }

  async function toggleDensity() {
    const next = { ...prefs, density: prefs.density === 'compact' ? 'comfortable' : 'compact' }
    setPrefs(next)
    await saveDashboardPreferences(next).catch(() => {})
  }

  useEffect(() => {
    document.title = 'Dashboard — TalentOrbit'
    load()
  }, [load])

  const firstName = formatDisplayFirstName(user?.full_name || data?.user?.full_name)
  const greeting = getGreetingByLocalTime()
  const todayLabel = new Date().toLocaleDateString(undefined, { weekday: 'long', month: 'short', day: 'numeric' })

  const kpis = data?.kpis || {}
  const rd = data?.readiness || {}
  const delta = data?.readiness_delta || {}
  const today = data?.today_schedule || { tasks: [] }
  const actions = data?.focus_actions || []
  const activity = data?.recent_activity || []
  const milestones = data?.upcoming_milestones || []
  const goals = data?.active_goals || []

  async function handleActionState(action, state) {
    try {
      await updateActionState(action.action_key, {
        state,
        title: action.title,
        source_module: action.source_module,
      })
      await load()
    } catch {
      /* ignore silently and keep UI stable */
    }
  }

  return (
    <AppLayout title="Dashboard">
      <div className="mx-auto max-w-7xl space-y-6">
        {/* Welcome Command Header */}
        <section className="relative overflow-hidden rounded-2xl border border-[var(--to-primary)]/20 bg-gradient-to-br from-[#4F46E5]/[0.10] via-[var(--to-surface)] to-[#0D9488]/[0.07] p-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--to-primary)]">{todayLabel}</p>
              <h1 className="mt-1 font-heading text-2xl font-bold tracking-tight text-[var(--to-text)] sm:text-[2rem]">
                {greeting}, {firstName}
              </h1>
              <p className="mt-1 text-sm text-[var(--to-text-muted)]">
                Target role: <strong className="text-[var(--to-text)]">{data?.role_title || 'General'}</strong>
                {kpis.current_streak > 0 ? ` · ${kpis.current_streak}-day streak active` : ''}
                {today.remaining_minutes > 0 ? ` · ${today.remaining_minutes}m planned today` : ''}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link to={ROUTES.ROADMAP} className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90">
                <BookOpen className="h-3.5 w-3.5" aria-hidden="true" /> Continue Learning
              </Link>
              <Link to={ROUTES.PRACTICE_TESTS_CREATE} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-xs font-semibold text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]">
                <Award className="h-3.5 w-3.5" aria-hidden="true" /> Assessment
              </Link>
              <Link to={ROUTES.MOCK_INTERVIEWS_CREATE} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-xs font-semibold text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]">
                <Mic className="h-3.5 w-3.5" aria-hidden="true" /> Mock Interview
              </Link>
              <Link to={ROUTES.ANALYTICS} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-xs font-semibold text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]">
                <BarChart3 className="h-3.5 w-3.5" aria-hidden="true" /> Analytics
              </Link>
              <button
                type="button"
                onClick={() => setShowCustomize((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs font-semibold text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)]"
              >
                Customize
              </button>
            </div>
          </div>
        </section>

        {/* Dashboard Personalization Panel */}
        {showCustomize && (
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 text-xs space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-semibold text-[var(--to-text)]">Personalize Dashboard Layout</p>
              <button type="button" onClick={toggleDensity} className="rounded-lg border border-[var(--to-border)] px-2.5 py-1 text-[11px]">
                Density: <strong className="capitalize">{prefs.density}</strong>
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {(prefs.widgets || []).map((w) => (
                <label key={w.id} className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[var(--to-border)] px-2.5 py-1 text-[11px]">
                  <input type="checkbox" checked={w.visible !== false} onChange={() => toggleWidget(w.id)} />
                  {w.label}
                </label>
              ))}
            </div>
          </section>
        )}

        {/* Prominent "Your Next Best Move" Panel */}
        {isVisible('next_best_move') && actions.length > 0 && (
          <section className="flex flex-col gap-3 rounded-2xl border border-indigo-500/30 bg-gradient-to-r from-indigo-500/10 via-[var(--to-surface)] to-teal-500/10 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-0.5">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--to-primary)]">Your Next Best Move</p>
              <p className="font-heading text-sm font-bold text-[var(--to-text)]">{actions[0].title}</p>
              <p className="text-xs text-[var(--to-text-muted)]">{actions[0].reason} {actions[0].estimated_minutes ? `· ~${actions[0].estimated_minutes} min` : ''}</p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-2">
              <Link to={actions[0].destination_route} className="rounded-xl bg-[var(--to-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90">
                {actions[0].cta_label || 'Start'}
              </Link>
              <button type="button" onClick={() => handleActionState(actions[0], 'snoozed')} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs text-[var(--to-text-muted)]">
                Snooze
              </button>
            </div>
          </section>
        )}

        {/* Optional Click-to-Expand Readiness Component Breakdown */}
        {showReadinessDrawer && rd.components && (
          <section className="rounded-2xl border border-indigo-500/30 bg-[var(--to-surface)] p-4 text-xs space-y-2">
            <div className="flex items-center justify-between">
              <p className="font-semibold text-[var(--to-text)]">Readiness Component Breakdown ({data?.role_title})</p>
              <button type="button" onClick={() => setShowReadinessDrawer(false)} className="text-[var(--to-text-muted)]">Close</button>
            </div>
            <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-6">
              {rd.components.map((c) => (
                <div key={c.component} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] p-2">
                  <p className="capitalize text-[10px] text-[var(--to-text-muted)]">{c.component}</p>
                  <p className="font-bold text-[var(--to-text)]">{c.score != null ? `${c.score}%` : '—'}</p>
                  <p className="text-[9px] text-[var(--to-text-muted)]">Wt {Math.round(c.effective_weight * 100)}%</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-xs text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        {loading && !data ? (
          <div className="grid gap-4 md:grid-cols-3">
            {[1, 2, 3].map((i) => <div key={i} className="h-44 animate-pulse rounded-2xl bg-[var(--to-surface-elevated)]" />)}
          </div>
        ) : (
          <>
            {/* BENTO ROW 1: Readiness Orbital Hero + Mini Trend + KPI Grid */}
            <div className="grid gap-5 lg:grid-cols-12">
              <Link
                to={ROUTES.CAREER_READINESS}
                className="group flex flex-col justify-between rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 transition hover:border-[var(--to-primary)]/40 lg:col-span-5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">Career Readiness</span>
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--to-primary)]">
                    Open <ArrowRight className="h-3 w-3 transition group-hover:translate-x-0.5" />
                  </span>
                </div>
                <div className="mt-2 flex flex-col items-center gap-4 sm:flex-row">
                  <OrbitalReadinessHero
                    readiness={kpis.readiness_score}
                    preparation={kpis.preparation_progress}
                    confidence={kpis.confidence_score}
                    band={rd.readiness_band}
                  />
                  <div className="flex-1 space-y-2 text-xs">
                    {delta.absolute_change != null && (
                      <p className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${delta.absolute_change >= 0 ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300' : 'bg-amber-500/15 text-amber-700 dark:text-amber-300'}`}>
                        <TrendingUp className="h-3 w-3" /> {delta.absolute_change >= 0 ? '+' : ''}{delta.absolute_change} pts vs previous
                      </p>
                    )}
                    <p className="text-[var(--to-text-muted)]">
                      {rd.disclaimer || 'Weighted preparation indicator — not a hiring guarantee.'}
                    </p>
                    {data?.readiness_history?.length > 1 && (
                      <div className="h-14 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <AreaChart data={data.readiness_history}>
                            <Tooltip />
                            <Area type="monotone" dataKey="readiness_score" stroke="#4f46e5" fill="#4f46e5" fillOpacity={0.18} strokeWidth={2} />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    )}
                  </div>
                </div>
              </Link>

              {/* Varied Bento KPI Cards */}
              <div className="grid gap-4 sm:grid-cols-2 lg:col-span-7 lg:grid-cols-3">
                <Link to={ROUTES.CAREER_TWIN} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 transition hover:border-[var(--to-primary)]/40">
                  <Sparkles className="h-4 w-4 text-indigo-500" aria-hidden="true" />
                  <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">Demonstrated Skills</p>
                  <p className="font-display text-2xl font-bold text-[var(--to-text)]">
                    {kpis.demonstrated_skills ?? 0} <span className="text-xs font-normal text-[var(--to-text-muted)]">/ {kpis.total_skills ?? 0}</span>
                  </p>
                  <p className="mt-1 text-[10px] text-teal-600">Avg {kpis.avg_demonstrated_proficiency != null ? `${kpis.avg_demonstrated_proficiency}%` : '—'}</p>
                </Link>

                <Link to={ROUTES.ROADMAP} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 transition hover:border-[var(--to-primary)]/40">
                  <BookOpen className="h-4 w-4 text-teal-500" aria-hidden="true" />
                  <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">Roadmap Progress</p>
                  <p className="font-display text-2xl font-bold text-[var(--to-text)]">{kpis.roadmap_effort_pct ?? 0}%</p>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[var(--to-surface-elevated)]">
                    <div className="h-full rounded-full bg-teal-500" style={{ width: `${Math.min(100, kpis.roadmap_effort_pct || 0)}%` }} />
                  </div>
                </Link>

                <Link to={ROUTES.PRACTICE_TESTS_ANALYTICS} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 transition hover:border-[var(--to-primary)]/40">
                  <Award className="h-4 w-4 text-indigo-500" aria-hidden="true" />
                  <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">Assessments Avg</p>
                  <p className="font-display text-2xl font-bold text-[var(--to-text)]">{kpis.assessment_avg_score != null ? `${kpis.assessment_avg_score}%` : '—'}</p>
                  <p className="mt-1 text-[10px] text-[var(--to-text-muted)]">Scored tests</p>
                </Link>

                <Link to={ROUTES.MOCK_INTERVIEWS_ANALYTICS} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 transition hover:border-[var(--to-primary)]/40">
                  <Mic className="h-4 w-4 text-emerald-500" aria-hidden="true" />
                  <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">Interviews Avg</p>
                  <p className="font-display text-2xl font-bold text-[var(--to-text)]">{kpis.interview_avg_score != null ? `${kpis.interview_avg_score}%` : '—'}</p>
                  <p className="mt-1 text-[10px] text-[var(--to-text-muted)]">Evaluated sessions</p>
                </Link>

                <Link to={ROUTES.ANALYTICS} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 transition hover:border-[var(--to-primary)]/40">
                  <Flame className="h-4 w-4 text-amber-500" aria-hidden="true" />
                  <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">Learning Streak</p>
                  <p className="font-display text-2xl font-bold text-[var(--to-text)]">{kpis.current_streak ?? 0}d</p>
                  <p className="mt-1 text-[10px] text-[var(--to-text-muted)]">{kpis.active_days_90d ?? 0} active days (90d)</p>
                </Link>

                <Link to={ROUTES.ANALYTICS} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 transition hover:border-[var(--to-primary)]/40">
                  <Clock className="h-4 w-4 text-indigo-500" aria-hidden="true" />
                  <p className="mt-2 text-[11px] text-[var(--to-text-muted)]">Completed Effort</p>
                  <p className="font-display text-2xl font-bold text-[var(--to-text)]">{kpis.completed_learning_hours ?? 0}h</p>
                  <p className="mt-1 text-[10px] text-[var(--to-text-muted)]">Roadmap tasks done</p>
                </Link>
              </div>
            </div>

            {/* BENTO ROW 2: Today's Schedule + Personalized Focus Actions */}
            <div className="grid gap-5 lg:grid-cols-12">
              <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 lg:col-span-6">
                <div className="flex items-center justify-between">
                  <h2 className="font-heading text-sm font-semibold text-[var(--to-text)]">Today&apos;s Learning Schedule</h2>
                  <Link to={ROUTES.ROADMAP} className="text-[11px] font-semibold text-[var(--to-primary)]">View Roadmap →</Link>
                </div>
                {today.tasks.length === 0 ? (
                  <p className="mt-3 text-xs text-[var(--to-text-muted)]">No active roadmap tasks yet. Generate a learning roadmap to populate your daily plan.</p>
                ) : (
                  <ul className="mt-3 divide-y divide-[var(--to-border)] text-xs">
                    {today.tasks.map((t) => (
                      <li key={t.id} className="flex items-center justify-between gap-2 py-2.5">
                        <div className="min-w-0 flex-1">
                          <p className={`truncate font-medium ${t.status === 'completed' ? 'line-through text-[var(--to-text-muted)]' : 'text-[var(--to-text)]'}`}>{t.title}</p>
                          <p className="text-[10px] text-[var(--to-text-muted)]">
                            {t.activity_type} · ~{t.estimated_minutes}m {t.is_overdue ? '· Overdue' : ''}
                          </p>
                        </div>
                        <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${t.status === 'completed' ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300' : 'bg-[var(--to-surface-elevated)] text-[var(--to-text-muted)]'}`}>
                          {t.status}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 lg:col-span-6">
                <div className="flex items-center justify-between">
                  <h2 className="font-heading text-sm font-semibold text-[var(--to-text)]">Personalized Focus Actions</h2>
                  <Link to={ROUTES.ANALYTICS} className="text-[11px] font-semibold text-[var(--to-primary)]">Action Center →</Link>
                </div>
                <ul className="mt-3 space-y-2.5 text-xs">
                  {actions.slice(0, 4).map((a) => (
                    <li key={a.action_key} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="font-semibold text-[var(--to-text)]">{a.title}</p>
                          <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">{a.reason}</p>
                        </div>
                        <span className="rounded-full bg-indigo-500/10 px-2 py-0.5 text-[10px] font-semibold text-indigo-700 dark:text-indigo-300">{a.priority_band}</span>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-2">
                        <Link to={a.destination_route} className="rounded-lg bg-[var(--to-primary)] px-2.5 py-1 text-[10px] font-semibold text-white">{a.cta_label}</Link>
                        <button type="button" onClick={() => handleActionState(a, 'snoozed')} className="rounded-lg border border-[var(--to-border)] px-2 py-1 text-[10px] text-[var(--to-text-muted)]">Snooze</button>
                        <button type="button" onClick={() => handleActionState(a, 'dismissed')} className="rounded-lg border border-[var(--to-border)] px-2 py-1 text-[10px] text-[var(--to-text-muted)]">Dismiss</button>
                      </div>
                    </li>
                  ))}
                  {actions.length === 0 && <li className="text-[var(--to-text-muted)]">You&apos;re all caught up on priority actions.</li>}
                </ul>
              </section>
            </div>

            {/* BENTO ROW 3: Recent Activity + Active Goals & Milestones */}
            <div className="grid gap-5 lg:grid-cols-12">
              <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 lg:col-span-7">
                <div className="flex items-center justify-between">
                  <h2 className="flex items-center gap-1.5 font-heading text-sm font-semibold text-[var(--to-text)]">
                    <Activity className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" /> Recent Activity
                  </h2>
                  <Link to={ROUTES.ANALYTICS} className="text-[11px] font-semibold text-[var(--to-primary)]">Full Timeline →</Link>
                </div>
                {activity.length === 0 ? (
                  <p className="mt-3 text-xs text-[var(--to-text-muted)]">Your learning timeline will populate as you analyze resumes, take assessments, and complete mock interviews.</p>
                ) : (
                  <ul className="mt-3 divide-y divide-[var(--to-border)] text-xs">
                    {activity.slice(0, 6).map((ev) => (
                      <li key={ev.id} className="flex items-center justify-between gap-2 py-2">
                        <Link to={ev.route || ROUTES.ANALYTICS} className="truncate font-medium text-[var(--to-text)] hover:text-[var(--to-primary)]">
                          {ev.title}
                          {ev.is_hypothetical && <span className="ml-1.5 rounded bg-amber-500/15 px-1.5 py-0.5 text-[9px] text-amber-700 dark:text-amber-300">Hypothetical</span>}
                        </Link>
                        <span className="shrink-0 text-[10px] text-[var(--to-text-muted)]">{String(ev.timestamp || '').slice(0, 10)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 lg:col-span-5">
                <div className="flex items-center justify-between">
                  <h2 className="flex items-center gap-1.5 font-heading text-sm font-semibold text-[var(--to-text)]">
                    <Target className="h-4 w-4 text-teal-600" aria-hidden="true" /> Goals & Milestones
                  </h2>
                  <Link to={ROUTES.ANALYTICS} className="text-[11px] font-semibold text-[var(--to-primary)]">Manage Goals →</Link>
                </div>
                <div className="mt-3 space-y-2.5 text-xs">
                  {goals.map((g) => (
                    <div key={g.id} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                      <div className="flex justify-between font-medium">
                        <span>{g.title}</span>
                        <span className="text-[var(--to-primary)]">{g.progress_pct}%</span>
                      </div>
                      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-[var(--to-surface-elevated)]">
                        <div className="h-full rounded-full bg-indigo-500" style={{ width: `${Math.min(100, g.progress_pct)}%` }} />
                      </div>
                    </div>
                  ))}
                  {milestones.map((m) => (
                    <div key={m.id} className="flex items-center justify-between rounded-lg bg-[var(--to-bg)] px-3 py-2 text-[11px]">
                      <span className="inline-flex items-center gap-1.5"><CheckCircle2 className={`h-3.5 w-3.5 ${m.status === 'completed' ? 'text-emerald-500' : 'text-[var(--to-text-muted)]'}`} /> {m.title}</span>
                      <span className="capitalize text-[var(--to-text-muted)]">{m.status}</span>
                    </div>
                  ))}
                  {goals.length === 0 && milestones.length === 0 && (
                    <p className="text-[var(--to-text-muted)]">No active goals yet. Create measurable goals inside Analytics.</p>
                  )}
                </div>
              </section>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  )
}
