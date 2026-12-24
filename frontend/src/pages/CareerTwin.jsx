import { Suspense, lazy, useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import TwinMetricsDashboard from '../components/careerTwin/overview/TwinMetricsDashboard.jsx'

const SkillGalaxyMap = lazy(() => import('../components/careerTwin/galaxy/SkillGalaxyMap.jsx'))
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
  Camera,
  Download,
  FileJson,
  Printer,
  RefreshCw,
  Search,
  Sparkles,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  compareTwinSnapshots,
  createTwinSnapshot,
  exportTwinCsv,
  exportTwinJson,
  generateTwinInsights,
  getTwinAnalytics,
  getTwinEvidence,
  getTwinInsights,
  getTwinOverview,
  getTwinSkillDetail,
  getTwinSkills,
  getTwinSnapshots,
  getTwinTimeline,
  refreshCareerTwin,
} from '../services/careerTwinService.js'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'map', label: 'Skill Map' },
  { id: 'skills', label: 'Skill Intelligence' },
  { id: 'evidence', label: 'Evidence Center' },
  { id: 'analytics', label: 'Growth & Analytics' },
  { id: 'history', label: 'History & Snapshots' },
  { id: 'insights', label: 'AI Insights' },
]

const PIE_COLORS = ['#6366f1', '#14b8a6', '#10b981', '#f59e0b', '#94a3b8', '#ec4899']

function ConfidenceBadge({ band, score }) {
  const cls = {
    very_high: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300',
    high: 'bg-teal-100 text-teal-700 dark:bg-teal-500/20 dark:text-teal-300',
    moderate: 'bg-sky-100 text-sky-700 dark:bg-sky-500/20 dark:text-sky-300',
    low: 'bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300',
    very_low: 'bg-gray-100 text-gray-600 dark:bg-white/10 dark:text-gray-300',
  }[band] || 'bg-gray-100 text-gray-600'
  return (
    <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap ${cls}`}>
      {Math.round(score ?? 0)}% · {String(band || 'very_low').replaceAll('_', ' ')}
    </span>
  )
}

function FreshnessBadge({ status }) {
  const cls = {
    recently_practiced: 'text-emerald-600 dark:text-emerald-400',
    active: 'text-teal-600 dark:text-teal-400',
    revision_suggested: 'text-amber-600 dark:text-amber-400',
    revision_recommended: 'text-orange-600 dark:text-orange-400',
    stale_evidence: 'text-red-600 dark:text-red-400',
    never_demonstrated: 'text-[var(--to-text-muted)]',
  }[status] || 'text-[var(--to-text-muted)]'
  return <span className={`text-xs font-medium capitalize ${cls}`}>{String(status || 'never_demonstrated').replaceAll('_', ' ')}</span>
}

export default function CareerTwin() {
  const [tab, setTab] = useState('overview')
  const [overview, setOverview] = useState(null)
  const [skills, setSkills] = useState([])
  const [evidence, setEvidence] = useState([])
  const [analytics, setAnalytics] = useState(null)
  const [timeline, setTimeline] = useState([])
  const [snapshots, setSnapshots] = useState([])
  const [insights, setInsights] = useState(null)
  const [selectedDetail, setSelectedDetail] = useState(null)
  const [comparison, setComparison] = useState(null)
  const [snapA, setSnapA] = useState('')
  const [snapB, setSnapB] = useState('')
  const [search, setSearch] = useState('')
  const [filterMode, setFilterMode] = useState('')
  const [evSource, setEvSource] = useState('')
  const [useAiInsight, setUseAiInsight] = useState(false)
  const [aiConsent, setAiConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  const loadAll = useCallback(async () => {
    setError('')
    try {
      const [ov, sk, ev, an, tl, sn, ins] = await Promise.all([
        getTwinOverview(),
        getTwinSkills({ search: search || undefined, filter_mode: filterMode || undefined }),
        getTwinEvidence({ source: evSource || undefined }),
        getTwinAnalytics(),
        getTwinTimeline(),
        getTwinSnapshots(),
        getTwinInsights(),
      ])
      setOverview(ov)
      setSkills(sk.skills || [])
      setEvidence(ev.evidence || [])
      setAnalytics(an)
      setTimeline(tl.events || [])
      const snapList = sn.snapshots || []
      setSnapshots(snapList)
      if (snapList.length >= 2) {
        setSnapA((prev) => prev || snapList[1].id)
        setSnapB((prev) => prev || snapList[0].id)
      }
      setInsights(ins)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load Career Twin.')
    }
  }, [search, filterMode, evSource])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  async function handleRefresh() {
    setBusy(true)
    setNotice('')
    try {
      const res = await refreshCareerTwin()
      setNotice(`Career Twin synced (${res.skills_processed} skills processed).`)
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Refresh failed.')
    } finally {
      setBusy(false)
    }
  }

  async function handleSnapshot() {
    setBusy(true)
    try {
      await createTwinSnapshot()
      setNotice('Manual Career Twin snapshot saved.')
      await loadAll()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Snapshot failed.')
    } finally {
      setBusy(false)
    }
  }

  async function handleCompare() {
    if (!snapA || !snapB) return
    try {
      const res = await compareTwinSnapshots(snapA, snapB)
      setComparison(res)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Comparison failed.')
    }
  }

  async function handleSelectSkill(skillId) {
    try {
      const d = await getTwinSkillDetail(skillId)
      setSelectedDetail(d)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load skill explanation.')
    }
  }

  async function handleGenerateInsights() {
    setBusy(true)
    try {
      const res = await generateTwinInsights({
        use_ai: useAiInsight,
        ai_consent: aiConsent,
        force_refresh: true,
      })
      setInsights(res)
      setNotice(`Generated ${res.source === 'groq_llm' ? 'AI' : 'deterministic'} insights.`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not generate insights.')
    } finally {
      setBusy(false)
    }
  }

  async function handleDownloadCsv() {
    const csv = await exportTwinCsv()
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'talentorbit-career-twin.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  async function handleDownloadJson() {
    const data = await exportTwinJson()
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'talentorbit-career-twin.json'
    a.click()
    URL.revokeObjectURL(url)
  }

  const ins = insights?.insight || {}

  return (
    <AppLayout title="Career Twin">
      <div className="mx-auto max-w-6xl space-y-6">
        {/* Header */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between print:hidden">
          <div>
            <h1 className="font-display text-2xl font-bold text-[var(--to-text)]">Career Twin Engine</h1>
            <p className="text-sm text-[var(--to-text-muted)]">
              Explainable digital representation of your skills, demonstrated evidence, freshness, and growth.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={busy} onClick={handleRefresh} className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50">
              <RefreshCw className={`h-3.5 w-3.5 ${busy ? 'animate-spin' : ''}`} aria-hidden="true" />
              Refresh Career Twin
            </button>
            <button type="button" disabled={busy} onClick={handleSnapshot} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs font-semibold text-[var(--to-text)]">
              <Camera className="h-3.5 w-3.5" aria-hidden="true" />
              Snapshot
            </button>
            <button type="button" onClick={handleDownloadCsv} className="inline-flex items-center gap-1 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs font-medium text-[var(--to-text)]">
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              CSV
            </button>
            <button type="button" onClick={handleDownloadJson} className="inline-flex items-center gap-1 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs font-medium text-[var(--to-text)]">
              <FileJson className="h-3.5 w-3.5" aria-hidden="true" />
              JSON
            </button>
            <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-1 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-xs font-medium text-[var(--to-text)]">
              <Printer className="h-3.5 w-3.5" aria-hidden="true" />
              Print
            </button>
          </div>
        </div>

        {notice && <div className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-500/10 dark:text-emerald-300">{notice}</div>}
        {error && <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-2.5 text-xs text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">{error}</div>}

        {/* 7 Tabs */}
        <div role="tablist" aria-label="Career Twin sections" className="flex flex-wrap gap-1.5 border-b border-[var(--to-border)] pb-2 print:hidden">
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
            <TwinMetricsDashboard
              overview={overview}
              skills={skills}
              onSelectSkill={handleSelectSkill}
              onOpenSkillsTab={() => setTab('skills')}
              onOpenEvidenceTab={() => setTab('evidence')}
            />

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Link to={ROUTES.SKILL_GAP} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3.5 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]">Analyze Skill Gaps →</Link>
              <Link to={ROUTES.PRACTICE_TESTS_CREATE} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3.5 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]">Start Practice Assessment →</Link>
              <Link to={ROUTES.MOCK_INTERVIEWS_CREATE} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3.5 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]">Start Mock Interview →</Link>
              <Link to={ROUTES.ROADMAP} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3.5 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]">View Learning Roadmap →</Link>
            </div>

            {overview.top_priorities?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Top Priority Skills</h2>
                <ul className="mt-3 divide-y divide-[var(--to-border)]">
                  {overview.top_priorities.map((s) => (
                    <li key={s.skill_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs">
                      <div>
                        <button type="button" onClick={() => handleSelectSkill(s.skill_id)} className="font-semibold text-[var(--to-text)] hover:text-[var(--to-primary)]">
                          {s.canonical_name}
                        </button>
                        <p className="text-[var(--to-text-muted)]">{s.recommended_action}</p>
                      </div>
                      <ConfidenceBadge band={s.confidence_band} score={s.confidence_score} />
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <p className="text-[11px] text-[var(--to-text-muted)]">
              Scoring version: {overview.scoring_version} · Last synced: {overview.last_synced_at ? new Date(overview.last_synced_at).toLocaleString() : 'Never'} · Source weights are configurable engineering heuristics (15% self, 40% assessment, 35% interview, 10% project).
            </p>
          </div>
        )}

        {/* TAB 2: HYBRID SKILL GALAXY + KNOWLEDGE GRAPH */}
        {tab === 'map' && (
          <Suspense
            fallback={
              <div className="flex h-80 items-center justify-center rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] text-sm text-[var(--to-text-muted)]">
                Loading Skill Galaxy...
              </div>
            }
          >
            <SkillGalaxyMap
              skills={skills}
              learner={overview?.learner}
              metrics={overview?.metrics}
              lastSyncedAt={overview?.last_synced_at}
              onSelectSkill={handleSelectSkill}
            />
          </Suspense>
        )}

        {/* TAB 3: SKILL INTELLIGENCE */}
        {tab === 'skills' && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3">
              <div className="relative flex-1 min-w-[180px]">
                <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[var(--to-text-muted)]" aria-hidden="true" />
                <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search skills..." className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] py-1.5 pl-8 pr-3 text-xs text-[var(--to-text)]" />
              </div>
              <select aria-label="Filter skills" value={filterMode} onChange={(e) => setFilterMode(e.target.value)} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]">
                <option value="">All skills</option>
                <option value="demonstrated">Demonstrated only</option>
                <option value="self_reported">Self-reported only</option>
                <option value="weak">Weak (&lt;60%)</option>
                <option value="improving">Improving</option>
                <option value="revision">Revision required</option>
              </select>
            </div>
            <div className="overflow-x-auto rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[var(--to-border)] text-[var(--to-text-muted)]">
                  <tr>
                    <th className="p-3">Skill</th>
                    <th className="p-3">Self-Rated</th>
                    <th className="p-3">Demonstrated</th>
                    <th className="p-3">Twin Estimate</th>
                    <th className="p-3">Confidence</th>
                    <th className="p-3">Freshness</th>
                    <th className="p-3">Priority</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--to-border)]">
                  {skills.map((s) => (
                    <tr key={s.skill_id} className="hover:bg-[var(--to-surface-elevated)]">
                      <td className="p-3 font-semibold text-[var(--to-text)]">
                        <button type="button" onClick={() => handleSelectSkill(s.skill_id)} className="hover:text-[var(--to-primary)]">
                          {s.canonical_name}
                        </button>
                      </td>
                      <td className="p-3">{s.self_reported_score != null ? `${s.self_reported_score}%` : '—'}</td>
                      <td className="p-3">{s.demonstrated_score != null ? `${s.demonstrated_score}%` : 'Not evaluated'}</td>
                      <td className="p-3 font-semibold text-[var(--to-primary)]">{s.estimated_score != null ? `${s.estimated_score}%` : '—'}</td>
                      <td className="p-3"><ConfidenceBadge band={s.confidence_band} score={s.confidence_score} /></td>
                      <td className="p-3"><FreshnessBadge status={s.freshness_status} /></td>
                      <td className="p-3 capitalize">{s.priority_band} ({s.priority_score})</td>
                    </tr>
                  ))}
                  {skills.length === 0 && (
                    <tr><td colSpan={7} className="p-8 text-center text-[var(--to-text-muted)]">No matching skills found.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 4: EVIDENCE CENTER */}
        {tab === 'evidence' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">Evidence Center ({evidence.length})</h2>
              <select aria-label="Filter evidence source" value={evSource} onChange={(e) => setEvSource(e.target.value)} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] px-2.5 py-1.5 text-xs text-[var(--to-text)]">
                <option value="">All sources</option>
                <option value="assessment">Assessment</option>
                <option value="interview">Interview</option>
                <option value="project">Project</option>
              </select>
            </div>
            <div className="overflow-x-auto rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[var(--to-border)] text-[var(--to-text-muted)]">
                  <tr>
                    <th className="p-3">Skill</th>
                    <th className="p-3">Source</th>
                    <th className="p-3">Score</th>
                    <th className="p-3">Weight</th>
                    <th className="p-3">Confidence</th>
                    <th className="p-3">Affects Proficiency?</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--to-border)]">
                  {evidence.map((e) => (
                    <tr key={e.id}>
                      <td className="p-3 font-medium text-[var(--to-text)]">{e.skill_name}</td>
                      <td className="p-3 capitalize">{e.evidence_type}</td>
                      <td className="p-3">{e.score_pct}%</td>
                      <td className="p-3">{e.evidence_weight}</td>
                      <td className="p-3 capitalize">{e.evidence_confidence || '—'}</td>
                      <td className="p-3">{e.affects_proficiency ? 'Yes' : 'Activity only'}</td>
                    </tr>
                  ))}
                  {evidence.length === 0 && (
                    <tr><td colSpan={6} className="p-8 text-center text-[var(--to-text-muted)]">No evidence records yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 5: GROWTH & ANALYTICS */}
        {tab === 'analytics' && analytics && (
          <div className="grid gap-5 lg:grid-cols-2">
            {analytics.comparison_bars?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 lg:col-span-2">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Self-Reported vs Demonstrated vs Twin Estimate (%)</h2>
                <div className="mt-2 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.comparison_bars}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                      <XAxis dataKey="skill" tick={{ fontSize: 10 }} />
                      <YAxis domain={[0, 100]} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Bar dataKey="self_reported" name="Self-Reported" fill="#6366f1" />
                      <Bar dataKey="demonstrated" name="Demonstrated" fill="#10b981" />
                      <Bar dataKey="estimated" name="Twin Estimate" fill="#14b8a6" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
            {analytics.category_stats?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Skill Category Profile (%)</h2>
                <div className="mt-2 h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={analytics.category_stats}>
                      <PolarGrid stroke="var(--to-border)" />
                      <PolarAngleAxis dataKey="category" tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Radar name="Estimate %" dataKey="avg_estimated" stroke="#14b8a6" fill="#14b8a6" fillOpacity={0.3} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
            {analytics.evidence_distribution?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Evidence Source Distribution</h2>
                <div className="mt-2 h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={analytics.evidence_distribution} dataKey="count" nameKey="source" innerRadius={45} outerRadius={78}>
                        {analytics.evidence_distribution.map((entry, idx) => (
                          <Cell key={entry.source} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
            {analytics.scatter_points?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Proficiency vs Confidence</h2>
                <div className="mt-2 h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <ScatterChart>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                      <XAxis type="number" dataKey="proficiency" name="Proficiency %" domain={[0, 100]} />
                      <YAxis type="number" dataKey="confidence" name="Confidence %" domain={[0, 100]} />
                      <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                      <Scatter data={analytics.scatter_points} fill="#6366f1" />
                    </ScatterChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
            {analytics.growth_trend?.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Snapshot Growth Trend (%)</h2>
                <div className="mt-2 h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={analytics.growth_trend}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                      <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                      <YAxis domain={[0, 100]} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Line type="monotone" dataKey="avg_estimated" name="Estimate %" stroke="#14b8a6" strokeWidth={2} />
                      <Line type="monotone" dataKey="avg_confidence" name="Confidence %" stroke="#6366f1" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 6: HISTORY & SNAPSHOTS */}
        {tab === 'history' && (
          <div className="space-y-6">
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">Compare Snapshots ({snapshots.length})</h2>
              {snapshots.length < 2 ? (
                <p className="text-xs text-[var(--to-text-muted)]">Take at least two snapshots to compare skill growth over time.</p>
              ) : (
                <div className="flex flex-wrap items-center gap-2">
                  <select aria-label="Snapshot A" value={snapA} onChange={(e) => setSnapA(e.target.value)} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs">
                    {snapshots.map((s) => <option key={s.id} value={s.id}>{new Date(s.created_at).toLocaleString()} ({s.trigger_reason})</option>)}
                  </select>
                  <select aria-label="Snapshot B" value={snapB} onChange={(e) => setSnapB(e.target.value)} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs">
                    {snapshots.map((s) => <option key={s.id} value={s.id}>{new Date(s.created_at).toLocaleString()} ({s.trigger_reason})</option>)}
                  </select>
                  <button type="button" onClick={handleCompare} className="rounded-lg bg-[var(--to-primary)] px-3 py-1.5 text-xs font-semibold text-white">Compare</button>
                </div>
              )}
              {comparison && (
                <ul className="divide-y divide-[var(--to-border)] text-xs pt-2">
                  {comparison.skill_diffs.slice(0, 12).map((d) => (
                    <li key={d.skill_id} className="flex justify-between py-1.5">
                      <span>{d.canonical_name}</span>
                      <span className={d.delta_percentage_points > 0 ? 'text-emerald-600' : d.delta_percentage_points < 0 ? 'text-red-500' : 'text-[var(--to-text-muted)]'}>
                        {d.delta_percentage_points != null ? `${d.delta_percentage_points >= 0 ? '+' : ''}${d.delta_percentage_points} pts` : d.status}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
              <h2 className="text-sm font-semibold text-[var(--to-text)]">Learning Timeline</h2>
              <ul className="mt-3 divide-y divide-[var(--to-border)] text-xs">
                {timeline.map((e) => (
                  <li key={e.id} className="py-2">
                    <p className="font-medium text-[var(--to-text)]">{e.summary}</p>
                    <p className="text-[var(--to-text-muted)]">{e.source_module} · {new Date(e.occurred_at).toLocaleString()}</p>
                  </li>
                ))}
                {timeline.length === 0 && <p className="py-4 text-[var(--to-text-muted)]">No timeline events recorded yet.</p>}
              </ul>
            </div>
          </div>
        )}

        {/* TAB 7: AI INSIGHTS */}
        {tab === 'insights' && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-indigo-500/30 bg-indigo-500/5 p-4">
              <div className="flex flex-wrap items-center gap-3 text-xs">
                <label className="inline-flex items-center gap-1.5 font-medium text-[var(--to-text)]">
                  <input type="checkbox" checked={useAiInsight} onChange={(e) => { setUseAiInsight(e.target.checked); if (!e.target.checked) setAiConsent(false) }} />
                  Use Groq AI Insights
                </label>
                {useAiInsight && (
                  <label className="inline-flex items-center gap-1.5 text-amber-700 dark:text-amber-300">
                    <input type="checkbox" checked={aiConsent} onChange={(e) => setAiConsent(e.target.checked)} />
                    Consent to minimized metrics (no PII)
                  </label>
                )}
              </div>
              <button type="button" disabled={busy || (useAiInsight && !aiConsent)} onClick={handleGenerateInsights} className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-50">
                <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                Generate Insights
              </button>
            </div>
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Professional Summary</h2>
                <span className="rounded-full bg-[var(--to-surface-elevated)] px-2 py-0.5 text-[11px] capitalize">
                  {insights?.source === 'groq_llm' ? 'AI-generated' : 'Deterministic'}
                  {insights?.is_stale ? ' · Outdated' : ''}
                </span>
              </div>
              <p className="text-[var(--to-text)] leading-relaxed">{ins.professional_summary || 'Click Generate Insights to compute your summary.'}</p>
              {ins.seven_day_action_plan?.length > 0 && (
                <div>
                  <h3 className="font-semibold text-[var(--to-text)] mt-2">7-Day Action Plan</h3>
                  <ul className="mt-1.5 list-disc pl-4 space-y-1 text-[var(--to-text-muted)]">
                    {ins.seven_day_action_plan.map((item, i) => <li key={i}>{item}</li>)}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Skill Explanation Drawer / Modal */}
        {selectedDetail && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" role="dialog" aria-modal="true">
            <div className="max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-[var(--to-text)]">Why is this my score? — {selectedDetail.skill.canonical_name}</h3>
                <button type="button" onClick={() => setSelectedDetail(null)} className="text-[var(--to-text-muted)] hover:text-[var(--to-text)]">Close</button>
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg bg-[var(--to-bg)] p-2">
                  <p className="text-[var(--to-text-muted)]">Self-Rated</p>
                  <p className="font-bold text-[var(--to-text)]">{selectedDetail.skill.self_reported_score != null ? `${selectedDetail.skill.self_reported_score}%` : '—'}</p>
                </div>
                <div className="rounded-lg bg-[var(--to-bg)] p-2">
                  <p className="text-[var(--to-text-muted)]">Demonstrated</p>
                  <p className="font-bold text-emerald-600">{selectedDetail.skill.demonstrated_score != null ? `${selectedDetail.skill.demonstrated_score}%` : '—'}</p>
                </div>
                <div className="rounded-lg bg-[var(--to-bg)] p-2">
                  <p className="text-[var(--to-text-muted)]">Twin Estimate</p>
                  <p className="font-bold text-[var(--to-primary)]">{selectedDetail.skill.estimated_score != null ? `${selectedDetail.skill.estimated_score}%` : '—'}</p>
                </div>
              </div>
              <p className="text-[var(--to-text-muted)]">{selectedDetail.skill.recommended_action}</p>
              <div className="space-y-1">
                <p className="font-semibold text-[var(--to-text)]">Normalized Source Contributions</p>
                {Object.entries(selectedDetail.skill.explanation?.triple?.contributions || {}).map(([src, c]) => (
                  <div key={src} className="flex justify-between rounded bg-[var(--to-bg)] px-2.5 py-1.5">
                    <span className="capitalize">{src.replaceAll('_', ' ')} (cfg {Math.round(c.configured_weight * 100)}%)</span>
                    <span>{c.score != null ? `${c.score}% × ${Math.round(c.normalized_weight * 100)}% = ${c.weighted_contribution}%` : 'Not available'}</span>
                  </div>
                ))}
              </div>
              <div className="flex gap-2 pt-2">
                <Link to={ROUTES.PRACTICE_TESTS_CREATE} className="rounded-lg bg-[var(--to-primary)] px-3 py-1.5 font-semibold text-white">Practice Skill</Link>
                <Link to={ROUTES.MOCK_INTERVIEWS_CREATE} className="rounded-lg border border-[var(--to-border)] px-3 py-1.5 font-semibold text-[var(--to-text)]">Interview Skill</Link>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  )
}
