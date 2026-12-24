import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ArrowRight,
  FlaskConical,
  RefreshCw,
  RotateCcw,
  Save,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import HistoryAndScenariosPanel from '../components/readiness/history/HistoryAndScenariosPanel.jsx'
import InsightsAndReportPanel from '../components/readiness/insights/InsightsAndReportPanel.jsx'
import TransitionAnalyzer from '../components/readiness/transition/TransitionAnalyzer.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  calculateReadiness,
  compareStrategies,
  getCareerPaths,
  getReadinessHistory,
  getReadinessOptions,
  getReadinessOverview,
  getScenarioOptions,
  listScenarios,
  previewScenario,
  saveScenario,
} from '../services/readinessService.js'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'breakdown', label: 'Breakdown' },
  { id: 'paths', label: 'Career Paths' },
  { id: 'simulator', label: 'What-If Simulator' },
  { id: 'strategies', label: 'Strategies' },
  { id: 'history', label: 'History & Saved' },
  { id: 'insights', label: 'Insights & Report' },
]

const PIE_COLORS = ['#4f46e5', '#0d9488', '#10b981', '#6366f1', '#f59e0b', '#8b5cf6']

function MultiRingReadinessGauge({ readiness, preparation, coverage, band }) {
  const mkCircle = (r, val, color) => {
    const c = 2 * Math.PI * r
    const pct = val != null ? Math.max(0, Math.min(100, Number(val))) : 0
    return (
      <>
        <circle cx="95" cy="95" r={r} fill="none" stroke="var(--to-border)" strokeWidth="9" strokeOpacity="0.65" />
        <circle
          cx="95"
          cy="95"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - pct / 100)}
          transform="rotate(-90 95 95)"
        />
      </>
    )
  }
  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 190 190" className="h-44 w-44" role="img" aria-label={`Readiness ${readiness ?? 'insufficient'} percent`}>
        {mkCircle(76, readiness, '#4f46e5')}
        {mkCircle(62, preparation, '#0d9488')}
        {mkCircle(48, coverage, '#10b981')}
        <text x="95" y="92" textAnchor="middle" className="fill-[var(--to-text)] font-heading text-2xl font-bold">
          {readiness != null ? `${Math.round(readiness)}%` : '—'}
        </text>
        <text x="95" y="110" textAnchor="middle" className="fill-[var(--to-text-muted)] text-[10px]">
          {readiness != null ? 'Readiness' : 'Insufficient'}
        </text>
      </svg>
      <div className="mt-2 flex flex-wrap justify-center gap-2.5 text-[10px] text-[var(--to-text-muted)]">
        <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-indigo-600" /> Readiness</span>
        <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-teal-600" /> Preparation</span>
        <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-emerald-500" /> Coverage</span>
      </div>
      <span className="mt-1.5 rounded-full bg-indigo-500/10 px-2.5 py-0.5 text-[11px] font-semibold capitalize text-indigo-700 dark:text-indigo-300">
        {String(band || 'insufficient_evidence').replaceAll('_', ' ')}
      </span>
    </div>
  )
}

export default function CareerReadiness() {
  const [tab, setTab] = useState('overview')
  const [options, setOptions] = useState({ roles: [], companies: [] })
  const [strategies, setStrategies] = useState([])
  const [roleId, setRoleId] = useState('')
  const [companyId, setCompanyId] = useState('')
  const [overview, setOverview] = useState(null)
  const [paths, setPaths] = useState([])
  const [history, setHistory] = useState([])
  const [savedScenarios, setSavedScenarios] = useState([])
  const [strategyResult, setStrategyResult] = useState(null)
  const [simPreview, setSimPreview] = useState(null)
  const [skillOverrides, setSkillOverrides] = useState({})
  const [durationWeeks, setDurationWeeks] = useState(12)
  const [studyDays, setStudyDays] = useState(5)
  const [dailyMinutes, setDailyMinutes] = useState(90)
  const [strategyId, setStrategyId] = useState('balanced')
  const [scenarioName, setScenarioName] = useState('')
  const [transitionFrom, setTransitionFrom] = useState('')
  const [transitionTo, setTransitionTo] = useState('')
  const [historyRoleScope, setHistoryRoleScope] = useState('all')
  const [historyCompanyScope, setHistoryCompanyScope] = useState('all')
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  const loadHistory = useCallback(async (selectedRole, selectedCompany, rScope, cScope) => {
    const params = {}
    if (rScope === 'selected' && selectedRole) params.role_id = selectedRole
    if (cScope === 'general') params.company_scope = 'general'
    else if (cScope === 'specific' && selectedCompany) {
      params.company_scope = 'specific'
      params.company_id = selectedCompany
    }
    const hist = await getReadinessHistory(params)
    setHistory(hist.history || [])
  }, [])

  const loadCore = useCallback(async (selectedRole, selectedCompany, rScope = 'all', cScope = 'all') => {
    setError('')
    try {
      const params = {}
      if (selectedRole) params.role_id = selectedRole
      if (selectedCompany) params.company_id = selectedCompany
      const histParams = {}
      if (rScope === 'selected' && selectedRole) histParams.role_id = selectedRole
      if (cScope === 'general') histParams.company_scope = 'general'
      else if (cScope === 'specific' && selectedCompany) {
        histParams.company_scope = 'specific'
        histParams.company_id = selectedCompany
      }
      const [ov, cp, hist, sc] = await Promise.all([
        getReadinessOverview(params),
        getCareerPaths(),
        getReadinessHistory(histParams),
        listScenarios(),
      ])
      setOverview(ov)
      setPaths(cp.career_paths || [])
      setHistory(hist.history || [])
      setSavedScenarios(sc.scenarios || [])
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load Career Readiness data.')
    }
  }, [])

  useEffect(() => {
    if (roleId) {
      loadHistory(roleId, companyId, historyRoleScope, historyCompanyScope).catch(() => {})
    }
  }, [historyRoleScope, historyCompanyScope, roleId, companyId, loadHistory])

  useEffect(() => {
    Promise.all([getReadinessOptions(), getScenarioOptions()])
      .then(([ro, so]) => {
        setOptions(ro)
        setStrategies(so.strategies || [])
        const defRole = ro.default_role_id || ro.roles?.[0]?.id || ''
        setRoleId(defRole)
        setTransitionFrom(defRole)
        setTransitionTo(ro.roles?.[1]?.id || defRole)
        return loadCore(defRole, '')
      })
      .catch((err) => setError(err?.response?.data?.detail || 'Could not initialize readiness options.'))
  }, [loadCore])

  const runPreview = useCallback(
    async (overrides = skillOverrides) => {
      if (!roleId) return
      try {
        const res = await previewScenario({
          role_id: roleId,
          skill_overrides: overrides,
          duration_weeks: durationWeeks,
          study_days_per_week: studyDays,
          daily_minutes: dailyMinutes,
          strategy_id: strategyId,
        })
        setSimPreview(res)
      } catch (err) {
        setError(err?.response?.data?.detail || 'Could not preview scenario.')
      }
    },
    [roleId, skillOverrides, durationWeeks, studyDays, dailyMinutes, strategyId]
  )

  useEffect(() => {
    if (tab === 'simulator' && roleId) {
      const t = setTimeout(() => runPreview(), 220)
      return () => clearTimeout(t)
    }
    return undefined
  }, [tab, roleId, skillOverrides, durationWeeks, studyDays, dailyMinutes, strategyId, runPreview])

  useEffect(() => {
    if (tab === 'strategies' && roleId) {
      compareStrategies({
        role_id: roleId,
        duration_weeks: durationWeeks,
        study_days_per_week: studyDays,
        daily_minutes: dailyMinutes,
      })
        .then((res) => setStrategyResult(res))
        .catch((err) => setError(err?.response?.data?.detail || 'Could not compare strategies.'))
    }
  }, [tab, roleId, durationWeeks, studyDays, dailyMinutes])

  async function handleCalculate() {
    setBusy(true)
    setNotice('')
    setError('')
    try {
      const res = await calculateReadiness({
        role_id: roleId || undefined,
        company_id: companyId || undefined,
      })
      setOverview(res)
      await loadHistory(roleId, companyId, historyRoleScope, historyCompanyScope)
      setNotice(
        res.persistence_message ||
          (res.snapshot_created
            ? 'Readiness calculated and a new snapshot was recorded.'
            : 'Readiness calculated.')
      )
    } catch (err) {
      setError(err?.response?.data?.detail || 'Calculation failed.')
    } finally {
      setBusy(false)
    }
  }

  async function handleSaveScenario() {
    if (!roleId) return
    const name = scenarioName.trim() || `${durationWeeks}w ${strategyId} scenario`
    setBusy(true)
    try {
      await saveScenario({
        scenario_name: name,
        role_id: roleId,
        company_id: companyId || null,
        skill_overrides: skillOverrides,
        duration_weeks: durationWeeks,
        study_days_per_week: studyDays,
        daily_minutes: dailyMinutes,
        strategy_id: strategyId,
      })
      setScenarioName('')
      const sc = await listScenarios()
      setSavedScenarios(sc.scenarios || [])
      setNotice(`Saved hypothetical scenario "${name}".`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not save scenario.')
    } finally {
      setBusy(false)
    }
  }

  const reloadScenarios = useCallback(async () => {
    const sc = await listScenarios()
    setSavedScenarios(sc.scenarios || [])
  }, [])

  const activeStrat = strategies.find((s) => s.id === strategyId)
  const allocData = activeStrat
    ? Object.entries(activeStrat.allocation).map(([k, v]) => ({ name: k, value: v }))
    : []

  return (
    <AppLayout title="Career Readiness & Scenario Simulation">
      <div className="mx-auto max-w-6xl space-y-6">
        {/* Header */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between print:hidden">
          <div>
            <h1 className="font-display text-2xl font-bold text-[var(--to-text)]">Career Readiness & Scenario Simulator</h1>
            <p className="text-sm text-[var(--to-text-muted)]">
              Weighted preparation indicators, alternative career paths, and isolated what-if learning simulations.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Target career role"
              value={roleId}
              onChange={(e) => {
                setRoleId(e.target.value)
                setSkillOverrides({})
                loadCore(e.target.value, companyId)
              }}
              className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs text-[var(--to-text)]"
            >
              {options.roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
            <select
              aria-label="Target company"
              value={companyId}
              onChange={(e) => {
                setCompanyId(e.target.value)
                loadCore(roleId, e.target.value)
              }}
              className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs text-[var(--to-text)]"
            >
              <option value="">General (no company)</option>
              {options.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <button type="button" disabled={busy} onClick={handleCalculate} className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50">
              <RefreshCw className={`h-3.5 w-3.5 ${busy ? 'animate-spin' : ''}`} aria-hidden="true" />
              Calculate
            </button>
          </div>
        </div>

        {notice && <div className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-500/10 dark:text-emerald-300">{notice}</div>}
        {error && <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-2.5 text-xs text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">{error}</div>}

        {/* 7 Tabs */}
        <div role="tablist" aria-label="Career Readiness sections" className="flex flex-wrap gap-1.5 border-b border-[var(--to-border)] pb-2 print:hidden">
          {TABS.map((t) => (
            <button
              key={t.id}
              role="tab"
              type="button"
              aria-selected={tab === t.id}
              onClick={() => setTab(t.id)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                tab === t.id ? 'bg-[var(--to-primary)] text-white' : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* TAB 1: OVERVIEW */}
        {tab === 'overview' && overview && (
          <div className="space-y-6">
            <div className="grid gap-5 rounded-2xl border border-[var(--to-border)] bg-gradient-to-br from-indigo-50/60 via-[var(--to-surface)] to-teal-50/50 p-6 lg:grid-cols-3 dark:from-[#111a2f] dark:via-[#101827] dark:to-[#0c1f24]">
              <div className="flex items-center justify-center">
                <MultiRingReadinessGauge
                  readiness={overview.readiness_score}
                  preparation={overview.preparation_progress}
                  coverage={overview.evidence_coverage_pct}
                  band={overview.readiness_band}
                />
              </div>
              <div className="h-52">
                <p className="mb-1 text-xs font-semibold text-[var(--to-text)]">Component Contributions (%)</p>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={overview.components.filter((c) => c.eligible)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="component" tick={{ fontSize: 10 }} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Bar dataKey="score" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="flex flex-col justify-between space-y-3 text-xs">
                <div>
                  <p className="font-semibold text-[var(--to-primary)]">{overview.role_title}</p>
                  {overview.company && (
                    <p className="mt-1 text-[11px] text-[var(--to-text-muted)]">{overview.company.note}</p>
                  )}
                  <p className="mt-2 text-[var(--to-text-muted)]">
                    Confidence: <strong className="text-[var(--to-text)]">{overview.confidence_score}% ({String(overview.confidence_band).replaceAll('_', ' ')})</strong>
                  </p>
                  <p className="text-[var(--to-text-muted)]">
                    Missing required skills: <strong className="text-[var(--to-text)]">{overview.skill_readiness?.missing_skills?.length ?? 0}</strong>
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button type="button" onClick={() => setTab('simulator')} className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-3.5 py-2 font-semibold text-white">
                    <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
                    Simulate Improvements
                  </button>
                  <Link to={ROUTES.CAREER_TWIN} className="inline-flex items-center gap-1 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 font-semibold text-[var(--to-text)]">
                    Career Twin <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                </div>
              </div>
            </div>
            <p className="text-[11px] text-[var(--to-text-muted)]">{overview.disclaimer}</p>
          </div>
        )}

        {/* TAB 2: BREAKDOWN */}
        {tab === 'breakdown' && overview && (
          <div className="space-y-6">
            <div className="overflow-x-auto rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[var(--to-border)] text-[var(--to-text-muted)]">
                  <tr>
                    <th className="p-3">Component</th>
                    <th className="p-3">Score</th>
                    <th className="p-3">Configured Wt</th>
                    <th className="p-3">Effective Wt</th>
                    <th className="p-3">Contribution</th>
                    <th className="p-3">Evidence</th>
                    <th className="p-3">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--to-border)]">
                  {overview.components.map((c) => (
                    <tr key={c.component}>
                      <td className="p-3 font-semibold capitalize">{c.component}</td>
                      <td className="p-3">{c.score != null ? `${c.score}%` : '—'}</td>
                      <td className="p-3">{Math.round(c.configured_weight * 100)}%</td>
                      <td className="p-3">{Math.round(c.effective_weight * 100)}%</td>
                      <td className="p-3 font-semibold text-[var(--to-primary)]">{c.weighted_contribution != null ? `${c.weighted_contribution}%` : 'Excluded'}</td>
                      <td className="p-3">{c.evidence_count}</td>
                      <td className="p-3 text-[var(--to-text-muted)]">{c.exclusion_reason || c.explanation}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {overview.skill_readiness?.skill_details?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Role-Required Skills: Current vs Target (%)</h2>
                <div className="mt-3 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overview.skill_readiness.skill_details}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                      <XAxis dataKey="skill_name" tick={{ fontSize: 10 }} />
                      <YAxis domain={[0, 100]} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Bar dataKey="current_proficiency" name="Current %" fill="#0d9488" />
                      <Bar dataKey="target_proficiency" name="Target %" fill="#6366f1" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: CAREER PATHS */}
        {tab === 'paths' && (
          <div className="space-y-6">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {paths.map((p) => (
                <div key={p.role_id} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 text-xs">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-semibold text-[var(--to-text)]">{p.role_title}</h3>
                    <span className="font-bold text-[var(--to-primary)]">{p.readiness_score != null ? `${p.readiness_score}%` : '—'}</span>
                  </div>
                  <p className="mt-1 text-[var(--to-text-muted)]">
                    Coverage: {p.coverage_pct}% · {p.skills_meeting_target}/{p.total_required_skills} meeting target · ~{p.estimated_remaining_hours}h remaining
                  </p>
                  {p.missing_skills?.length > 0 && (
                    <p className="mt-2 text-[11px] text-amber-700 dark:text-amber-300">Missing: {p.missing_skills.join(', ')}</p>
                  )}
                </div>
              ))}
            </div>
            <TransitionAnalyzer
              roles={options.roles}
              transitionFrom={transitionFrom}
              setTransitionFrom={setTransitionFrom}
              transitionTo={transitionTo}
              setTransitionTo={setTransitionTo}
              onError={setError}
            />
          </div>
        )}

        {/* TAB 4: WHAT-IF SIMULATOR */}
        {tab === 'simulator' && (
          <div className="space-y-4">
            <div className="rounded-xl border border-teal-500/40 bg-teal-500/10 px-4 py-2 text-xs font-semibold text-teal-800 dark:text-teal-200">
              Simulation Mode — Your actual profile and Career Twin remain completely unchanged.
            </div>
            <div className="grid gap-5 lg:grid-cols-3">
              <div className="space-y-3 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 text-xs">
                <div className="grid grid-cols-3 gap-2">
                  <label className="space-y-1">
                    <span className="text-[var(--to-text-muted)]">Weeks</span>
                    <input type="number" min={1} max={52} value={durationWeeks} onChange={(e) => setDurationWeeks(Number(e.target.value))} className="w-full rounded border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1" />
                  </label>
                  <label className="space-y-1">
                    <span className="text-[var(--to-text-muted)]">Days/wk</span>
                    <input type="number" min={1} max={7} value={studyDays} onChange={(e) => setStudyDays(Number(e.target.value))} className="w-full rounded border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1" />
                  </label>
                  <label className="space-y-1">
                    <span className="text-[var(--to-text-muted)]">Min/day</span>
                    <input type="number" min={15} max={480} value={dailyMinutes} onChange={(e) => setDailyMinutes(Number(e.target.value))} className="w-full rounded border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1" />
                  </label>
                </div>
                <select value={strategyId} onChange={(e) => setStrategyId(e.target.value)} aria-label="Learning strategy" className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5">
                  {strategies.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
                <div className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
                  {(overview?.requirements || []).map((req) => {
                    const cur = skillOverrides[req.skill_id] ?? req.current_proficiency ?? 0
                    return (
                      <div key={req.skill_id} className="space-y-1">
                        <div className="flex justify-between">
                          <span className="font-medium text-[var(--to-text)]">{req.skill_name}</span>
                          <span>{Math.round(cur)}% / {Math.round(req.target_proficiency)}%</span>
                        </div>
                        <input
                          type="range"
                          min={0}
                          max={100}
                          value={Math.round(cur)}
                          onChange={(e) => setSkillOverrides((prev) => ({ ...prev, [req.skill_id]: Number(e.target.value) }))}
                          aria-label={`Simulate ${req.skill_name} proficiency`}
                          className="w-full accent-teal-600"
                        />
                      </div>
                    )
                  })}
                </div>
                <button type="button" onClick={() => setSkillOverrides({})} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-1.5 text-[var(--to-text-muted)]">
                  <RotateCcw className="h-3 w-3" aria-hidden="true" />
                  Reset Baseline
                </button>
              </div>

              <div className="space-y-4 lg:col-span-2">
                {simPreview && (
                  <>
                    <div className="grid gap-3 sm:grid-cols-3 text-xs">
                      <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                        <p className="text-[var(--to-text-muted)]">Baseline Readiness</p>
                        <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{simPreview.baseline_readiness}%</p>
                      </div>
                      <div className="rounded-xl border border-teal-500/40 bg-[var(--to-surface)] p-4">
                        <p className="text-[var(--to-text-muted)]">Projected (Hypothetical)</p>
                        <p className="mt-1 font-display text-2xl font-bold text-teal-600">{simPreview.strategy_projection.projected_score}%</p>
                        <p className="text-[11px] text-[var(--to-text-muted)]">Range: {simPreview.strategy_projection.conservative_score}% – {simPreview.strategy_projection.optimistic_score}%</p>
                      </div>
                      <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                        <p className="text-[var(--to-text-muted)]">Usable Study Time</p>
                        <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{simPreview.capacity.usable_hours}h</p>
                        <p className="text-[11px] capitalize text-[var(--to-text-muted)]">Feasibility: {simPreview.strategy_projection.feasibility}</p>
                      </div>
                    </div>

                    {simPreview.skill_impacts?.length > 0 && (
                      <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                        <h3 className="text-sm font-semibold text-[var(--to-text)]">Skill Impact Tornado (Delta Reaching Target)</h3>
                        <div className="mt-2 h-56">
                          <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={simPreview.skill_impacts.slice(0, 8)} layout="vertical">
                              <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                              <XAxis type="number" />
                              <YAxis type="category" dataKey="skill_name" width={120} tick={{ fontSize: 10 }} />
                              <Tooltip />
                              <Bar dataKey="delta_to_target" name="+Readiness pts" fill="#0d9488" radius={[0, 6, 6, 0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                      </div>
                    )}

                    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3 text-xs">
                      <input
                        type="text"
                        value={scenarioName}
                        onChange={(e) => setScenarioName(e.target.value)}
                        placeholder="Scenario name (e.g. 90-day high-impact)..."
                        className="flex-1 rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-1.5"
                      />
                      <button type="button" disabled={busy} onClick={handleSaveScenario} className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-3.5 py-1.5 font-semibold text-white">
                        <Save className="h-3.5 w-3.5" aria-hidden="true" />
                        Save Scenario
                      </button>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 5: STRATEGIES */}
        {tab === 'strategies' && strategyResult && (
          <div className="grid gap-5 lg:grid-cols-3">
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 lg:col-span-2">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">6 Learning Strategies Comparison ({strategyResult.capacity.usable_hours} usable hrs)</h2>
              <div className="mt-3 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={strategyResult.strategies}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="strategy_id" tick={{ fontSize: 10 }} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="conservative_score" name="Conservative %" fill="#94a3b8" />
                    <Bar dataKey="projected_score" name="Expected %" fill="#0d9488" />
                    <Bar dataKey="optimistic_score" name="Optimistic %" fill="#4f46e5" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">Allocation ({activeStrat?.name})</h2>
              <div className="mt-2 h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={allocData} dataKey="value" nameKey="name" innerRadius={40} outerRadius={72}>
                      {allocData.map((entry, idx) => <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />)}
                    </Pie>
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 10 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {/* TAB 6: HISTORY & SAVED SCENARIOS */}
        {tab === 'history' && (
          <HistoryAndScenariosPanel
            history={history}
            historyRoleScope={historyRoleScope}
            setHistoryRoleScope={setHistoryRoleScope}
            historyCompanyScope={historyCompanyScope}
            setHistoryCompanyScope={setHistoryCompanyScope}
            savedScenarios={savedScenarios}
            strategies={strategies}
            onReloadScenarios={reloadScenarios}
            onNotice={setNotice}
            onError={setError}
          />
        )}

        {/* TAB 7: INSIGHTS & REPORT */}
        {tab === 'insights' && (
          <InsightsAndReportPanel
            roleId={roleId}
            companyId={companyId}
            onError={setError}
            onNotice={setNotice}
          />
        )}
      </div>
    </AppLayout>
  )
}
